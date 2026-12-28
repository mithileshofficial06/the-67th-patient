"""Step 2. Clean the rows.

No row is deleted here. A row that cannot be used gets a reason in its "problem" column,
so every row that is left out can be counted and explained.
"""
import json
from pathlib import Path

from .drugs import make_drug_table

UNITS_FILE = Path(__file__).parent.parent / "units.json"

MACROS = """
CREATE OR REPLACE MACRO tidy(t) AS
    CASE WHEN lower(trim(t)) IN ('', 'null', 'na', 'n/a', 'none', 'nan') THEN NULL ELSE trim(t) END;
CREATE OR REPLACE MACRO valid_code(t) AS
    CASE WHEN regexp_full_match(trim(t), '[0-9]{1,18}|[0-9]{1,7}-[0-9]|[A-Z]{3,5}') THEN trim(t) END;
CREATE OR REPLACE MACRO years_between(born, day) AS
    year(day) - year(born) - CASE WHEN (month(day), day(day)) < (month(born), day(born)) THEN 1 ELSE 0 END;
"""

# Each step is one SQL statement. {columns} is every column of the file, used to spot repeated rows.
STEPS = {
    # The first ten characters are the calendar date as written. The time of day is dropped.
    "dates": """
CREATE OR REPLACE MACRO written_day(t) AS try_cast(left(tidy(t), 10) AS DATE)""",

    "real_days": """
CREATE OR REPLACE MACRO real_day(t) AS
    CASE WHEN written_day(t) BETWEEN DATE '1900-01-01' AND current_date THEN written_day(t) END""",

    "people": """
CREATE OR REPLACE TABLE people AS
SELECT line, patient, born, CASE WHEN died >= born OR born IS NULL THEN died END AS died, sex, race,
    CASE WHEN copy > 1        THEN 'repeated row'
         WHEN patient IS NULL THEN 'patient ID is blank'
         WHEN turn > 1        THEN 'patient ID is used twice'
    END AS problem
FROM (SELECT line, tidy(Id) AS patient, real_day(BIRTHDATE) AS born, real_day(DEATHDATE) AS died,
             upper(tidy(GENDER)) AS sex, lower(tidy(RACE)) AS race,
             row_number() OVER (PARTITION BY {columns} ORDER BY line) AS copy,
             row_number() OVER (PARTITION BY tidy(Id) ORDER BY line) AS turn
      FROM raw_patients)""",

    # A diagnosis without a usable date still tells us the patient has the illness, so it is kept.
    "diagnoses": """
CREATE OR REPLACE TABLE diagnoses AS
SELECT c.*, p.born,
    CASE WHEN copy > 1          THEN 'repeated row'
         WHEN p.patient IS NULL THEN 'unknown patient'
         WHEN code IS NULL      THEN 'code is missing or not valid'
    END AS problem
FROM (SELECT line, tidy(PATIENT) AS patient, tidy(ENCOUNTER) AS visit, valid_code(CODE) AS code,
             tidy(DESCRIPTION) AS name, real_day(START) AS day,
             row_number() OVER (PARTITION BY {columns} ORDER BY line) AS copy
      FROM raw_conditions) c
LEFT JOIN people p ON p.patient = c.patient AND p.problem IS NULL""",

    # A stop date before the start date is cleared. The start is still true, so the row is kept.
    "prescriptions": """
CREATE OR REPLACE TABLE prescriptions AS
SELECT m.line, m.patient, visit, drug, day, CASE WHEN stop >= day THEN stop END AS stop, stop < day AS stop_cleared,
    p.born, p.died,
    CASE WHEN copy > 1          THEN 'repeated row'
         WHEN p.patient IS NULL THEN 'unknown patient'
         WHEN day IS NULL       THEN 'date is missing or impossible'
         WHEN day < p.born      THEN 'date is before birth'
         WHEN drug IS NULL      THEN 'drug name is missing'
    END AS problem
FROM (SELECT line, tidy(PATIENT) AS patient, tidy(ENCOUNTER) AS visit, DESCRIPTION AS description,
             real_day(START) AS day, real_day(STOP) AS stop,
             row_number() OVER (PARTITION BY {columns} ORDER BY line) AS copy
      FROM raw_medications) m
LEFT JOIN people p ON p.patient = m.patient AND p.problem IS NULL
LEFT JOIN drug_names n ON n.description = m.description""",

    # Convert each result to one unit per test, using the rules in units.json.
    "units": """
CREATE OR REPLACE TABLE lab_rows AS
SELECT o.*, coalesce(u.to_unit, o.unit_in_file) AS unit,
       coalesce(o.number * u.times + u.plus, o.number) AS value,
       u.to_unit IS NOT NULL AS converted
FROM (SELECT line, tidy(PATIENT) AS patient, tidy(ENCOUNTER) AS visit, valid_code(CODE) AS code,
             tidy(DESCRIPTION) AS name, real_day(DATE) AS day, lower(tidy(TYPE)) = 'text' AS is_text,
             tidy(VALUE) AS written, try_cast(tidy(VALUE) AS DOUBLE) AS number, tidy(UNITS) AS unit_in_file,
             row_number() OVER (PARTITION BY {columns} ORDER BY line) AS copy
      FROM raw_observations) o
LEFT JOIN unit_rules u ON u.code IN (o.code, 'any') AND u.from_unit = o.unit_in_file AND NOT o.is_text
                      AND o.number >= u.at_least AND o.number < u.below""",

    # The right unit is the one in units.json, or else the unit most rows of that test use.
    "standard_units": """
CREATE OR REPLACE TABLE standard_units AS
SELECT code, coalesce(any_value(f.unit), mode(l.unit)) AS unit
FROM lab_rows l LEFT JOIN fixed_units f USING (code)
WHERE NOT is_text GROUP BY code""",

    "results": """
CREATE OR REPLACE TABLE results AS
SELECT l.line, l.patient, visit, l.code, name, day, l.unit, converted, p.born, p.died,
    CASE WHEN NOT is_text THEN value END AS value, CASE WHEN is_text THEN written END AS words,
    CASE WHEN copy > 1          THEN 'repeated row'
         WHEN p.patient IS NULL THEN 'unknown patient'
         WHEN l.code IS NULL    THEN 'code is missing or not valid'
         WHEN day IS NULL       THEN 'date is missing or impossible'
         WHEN day < p.born      THEN 'date is before birth'
         WHEN written IS NULL   THEN 'result is blank'
         WHEN NOT is_text AND (value IS NULL OR NOT isfinite(value)) THEN 'result is not a number'
         WHEN NOT is_text AND l.unit IS DISTINCT FROM s.unit         THEN 'unit is wrong for this test'
         WHEN NOT is_text AND value NOT BETWEEN r.low AND r.high     THEN 'result is impossible'
    END AS problem
FROM lab_rows l
LEFT JOIN people p ON p.patient = l.patient AND p.problem IS NULL
LEFT JOIN standard_units s ON s.code = l.code
LEFT JOIN possible_range r ON r.code = l.code""",
}


def make_unit_tables(db):
    rules = json.loads(UNITS_FILE.read_text(encoding="utf-8"))
    db.execute("""CREATE OR REPLACE TABLE unit_rules (code VARCHAR, from_unit VARCHAR, to_unit VARCHAR,
                  times DOUBLE, plus DOUBLE, at_least DOUBLE, below DOUBLE)""")
    db.execute("CREATE OR REPLACE TABLE fixed_units (code VARCHAR, unit VARCHAR)")
    db.execute("CREATE OR REPLACE TABLE possible_range (code VARCHAR, low DOUBLE, high DOUBLE)")
    rows = [("any", old, new, 1, 0, -1e300, 1e300) for old, new in rules["same_unit_different_spelling"].items()]
    rows += [(r["code"], r["from"], r["to"], r["times"], r["plus"], r.get("at_least", -1e300), r.get("below", 1e300))
             for r in rules["convert"]]
    db.executemany("INSERT INTO unit_rules VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
    db.executemany("INSERT INTO fixed_units VALUES (?, ?)", list(rules["standard_unit"].items()))
    db.executemany("INSERT INTO possible_range VALUES (?, ?, ?)",
                   [(code, low, high) for code, (low, high) in rules["possible_range"].items()])


def all_columns(db, table):
    """Every column of a raw table except our own line number, quoted for SQL."""
    names = [row[0] for row in db.execute(f"DESCRIBE {table}").fetchall()]
    return ", ".join(f'"{name}"' for name in names if name != "line")


def prepare(db):
    """Make the small lookup tables that the cleaning steps join to."""
    db.execute(MACROS)
    make_unit_tables(db)
    make_drug_table(db)


def clean_steps(db):
    """The cleaning steps, ready to run."""
    source = {"people": "raw_patients", "diagnoses": "raw_conditions", "prescriptions": "raw_medications",
              "units": "raw_observations"}
    return {name: sql.replace("{columns}", all_columns(db, source[name])) if name in source else sql
            for name, sql in STEPS.items()}

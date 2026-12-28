"""Step 3. Hide who the patients are.

Real IDs become made-up IDs that stay the same on every run. Names, addresses, birth dates and every other
personal column are left behind. Each patient's dates all move back by the same secret number of days.
"""
import csv
import hashlib
import hmac
import re
import secrets
from pathlib import Path

from .load import sql_text

SMALLEST_GROUP = 10      # nothing about fewer patients than this is ever released

STEPS = {
    # Ages are worked out from the true dates. Moving the dates first could change an age around a birthday.
    # Anyone over 90 is stored as 90, because very old patients are few and easy to recognise.
    "private_patients": """
CREATE OR REPLACE TABLE p_patients AS
SELECT patient_id, sex
FROM people JOIN ids USING (patient) WHERE problem IS NULL""",

    "private_diagnoses": """
CREATE OR REPLACE TABLE p_diagnoses AS
SELECT patient_id, visit_id, code, name, CAST(day - to_days(days_back) AS DATE) AS day, CASE WHEN years_between(born, day) > 90 THEN 90 ELSE years_between(born, day) END AS age
FROM diagnoses JOIN ids USING (patient) LEFT JOIN visits USING (visit) WHERE problem IS NULL""",

    "private_prescriptions": """
CREATE OR REPLACE TABLE p_prescriptions AS
SELECT patient_id, visit_id, drug, CAST(day - to_days(days_back) AS DATE) AS day,
       CAST(stop - to_days(days_back) AS DATE) AS stop, CASE WHEN years_between(born, day) > 90 THEN 90 ELSE years_between(born, day) END AS age
FROM prescriptions JOIN ids USING (patient) LEFT JOIN visits USING (visit) WHERE problem IS NULL""",

    "private_results": """
CREATE OR REPLACE TABLE p_results AS
SELECT patient_id, visit_id, code, name, CAST(day - to_days(days_back) AS DATE) AS day, value, unit, words,
       CASE WHEN years_between(born, day) > 90 THEN 90 ELSE years_between(born, day) END AS age
FROM results JOIN ids USING (patient) LEFT JOIN visits USING (visit) WHERE problem IS NULL""",
}
TABLES = ["patients", "diagnoses", "prescriptions", "results"]


def secret_key(path):
    """The key behind the made-up IDs. It is made once, kept out of the repository and never written to an output."""
    path = Path(path)
    if not path.exists():
        path.write_text(secrets.token_hex(32), encoding="ascii")
        path.chmod(0o600)      # only this user may read it
    return path.read_text(encoding="ascii").strip().encode()


def made_up_id(key, kind, real_id):
    """The same real ID always gives the same made-up ID, and only the key holder can repeat it."""
    return kind + hmac.new(key, f"{kind}:{real_id}".encode(), hashlib.sha256).hexdigest()[:16]


def days_back(key, real_id):
    """Between 1 and 365 days, different for each patient, the same for all of a patient's dates."""
    return 1 + int(hmac.new(key, f"days:{real_id}".encode(), hashlib.sha256).hexdigest(), 16) % 365


def make_id_tables(db, key, temp):
    """One made-up ID for every patient and every visit, worked out here so the key never enters the database."""
    patients = [row[0] for row in db.execute("SELECT DISTINCT trim(Id) FROM raw_patients WHERE trim(Id) <> ''").fetchall()]
    visits = [row[0] for row in db.execute("""SELECT DISTINCT visit FROM (
        SELECT trim(ENCOUNTER) AS visit FROM raw_conditions UNION ALL SELECT trim(ENCOUNTER) FROM raw_medications
        UNION ALL SELECT trim(ENCOUNTER) FROM raw_observations) WHERE visit <> ''""").fetchall()]
    lists = {"ids (patient, patient_id, days_back)": [(p, made_up_id(key, "P", p), days_back(key, p)) for p in patients],
             "visits (visit, visit_id)": [(v, made_up_id(key, "V", v)) for v in visits]}
    for table, rows in lists.items():
        name, columns = table.split(" ", 1)
        path = temp / f"{name}_list.csv"
        with open(path, "w", newline="", encoding="utf-8") as file:
            csv.writer(file, quoting=csv.QUOTE_ALL).writerows(rows)
        types = {c: "INTEGER" if c == "days_back" else "VARCHAR" for c in columns.strip("()").split(", ")}
        db.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM read_csv({sql_text(path.as_posix())}, header = false, auto_detect = false, quote = '\"', columns = {types})")
        path.unlink()


def hide_rare_text(db):
    """Clear any name, note or text result that fewer than ten patients share.

    A sentence that belongs to one person points at that person, even without a name in it.
    """
    cleared = 0
    for table, column in [("p_diagnoses", "name"), ("p_results", "name"), ("p_results", "words"), ("p_prescriptions", "drug")]:
        replacement = "'other'" if column == "drug" else "NULL"
        cleared += db.execute(f"""UPDATE {table} SET {column} = {replacement} WHERE {column} IS NOT NULL AND {column} NOT IN (
            SELECT {column} FROM {table} WHERE {column} IS NOT NULL
            GROUP BY {column} HAVING count(DISTINCT patient_id) >= {SMALLEST_GROUP})""").fetchone()[0]
    return cleared


def write_store(db, path):
    """Write the finished tables to the file researchers query, in an order that says nothing about the original files."""
    db.execute(f"ATTACH {sql_text(path)} AS store")
    for table in TABLES:
        order = "patient_id" if table == "patients" else "patient_id, day"
        db.execute(f"CREATE TABLE store.{table} AS SELECT * FROM p_{table} ORDER BY {order}")
    db.execute("DETACH store")


def personal_details(db):
    """Every name, address and ID number in the original files, in lower case."""
    columns = ["Id", "SSN", "DRIVERS", "PASSPORT", "FIRST", "LAST", "MAIDEN", "ADDRESS"]
    details = set()
    for column in columns:
        details |= {row[0].strip().lower() for row in db.execute(
            f'SELECT DISTINCT "{column}" FROM raw_patients WHERE length(trim("{column}")) >= 4').fetchall()}
    details |= {row[0].lower() for row in db.execute("SELECT visit FROM visits").fetchall()}
    return details


def find_leaks(details, texts):
    """Look for personal details in the text we are about to release. Returns how many were found.

    The texts come as {text: whether at least ten patients share it}. A shared word such as "brown" can be the colour of
    a sample and a surname as well, and does not point at anyone. The same word in only one patient's rows might.
    """
    found = set()
    for text, shared in texts.items():
        text = text.lower()
        if text in details and not shared:
            found.add(text)
        # a word such as "brown" can be a surname and a medical word, so single words count only with a digit in them
        found |= {word for word in re.findall(r"[a-z0-9-]{4,}", text) if any(c.isdigit() for c in word) and word in details}
    return len(found)


def texts_in_store(db, path):
    """Every different piece of text in the finished store: {text: whether at least ten patients share it}."""
    db.execute(f"ATTACH {sql_text(path)} AS check_store (READ_ONLY)")
    columns = db.execute("""SELECT table_name, column_name FROM information_schema.columns
        WHERE table_catalog = 'check_store' AND data_type = 'VARCHAR'""").fetchall()
    texts = {}
    for table, column in columns:
        for text, shared in db.execute(f"""SELECT {column}, count(DISTINCT patient_id) >= {SMALLEST_GROUP}
                FROM check_store.{table} WHERE {column} IS NOT NULL GROUP BY 1""").fetchall():
            texts[text] = shared and texts.get(text, True)
    db.execute("DETACH check_store")
    return texts

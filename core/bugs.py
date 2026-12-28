"""Deliberate bugs. Each one edits the pipeline's own SQL the way a tired programmer might.

We use them to test the twins: a check that never fails proves nothing, so every bug here has to be caught.
"""
from dataclasses import dataclass

from .question import WHEN, threshold


@dataclass(frozen=True)
class Bug:
    key: str
    what: str
    edits: tuple      # (step, old text, new text)


def make_bugs(q, words):
    """The bugs that make sense for this question."""
    bugs = []

    def add(key, what, *edits):
        bugs.append(Bug(key, what, edits))

    repeated = "WHEN copy > 1          THEN 'repeated row'"
    unknown = "WHEN p.patient IS NULL THEN 'unknown patient'"
    clock = "CASE WHEN contains(t, 'T') THEN CAST(try_cast(replace(tidy(t), 'Z', '') AS TIMESTAMP) {} AS DATE) ELSE try_cast(left(tidy(t), 10) AS DATE) END"
    plain_day = "try_cast(left(tidy(t), 10) AS DATE)"

    if "at_least" in q.get("age_on_day_one", {}):
        limit = q["age_on_day_one"]["at_least"]
        rule = f"s.age_on_day_one >= {limit}"
        add("age", "forgets the age rule", ("matches", rule, "true"))
        add("age-year", "works out age from the year only", ("private_prescriptions", "years_between(born, day)", "(year(day) - year(born))"))
        add("age-today", "uses the patient's age today", ("private_prescriptions", "years_between(born, day)", "years_between(born, current_date)"))
        add("age-restart", "uses the first prescription they had as an adult", ("day_one", "WHERE ", f"WHERE age >= {limit} AND "))
        if "lab" in q:
            add("age-at-test", "uses the age at the lab test", ("matches", rule, "true"), ("matches", "AND r.value", f"AND r.age >= {limit} AND r.value"))
    if "diagnosis" in q:
        code = f"d.code = '{q['diagnosis']}'"
        rule = f"EXISTS (SELECT 1 FROM p_diagnoses d WHERE d.patient_id = p.patient_id AND {code})"
        add("diagnosis", "forgets the diagnosis rule", ("matches", rule, "true"))
        stem = words["diagnosis"][1].lower()[:6].replace("'", "")
        add("diagnosis-word", f"searches for the word '{stem}' instead of the code", ("matches", code, f"d.name ILIKE '%{stem}%'"))
    if "first_drug" in q:
        add("last-start", "uses the last prescription, not the first", ("day_one", "min(day)", "max(day)"), ("day_one", "arg_min(age, day)", "arg_max(age, day)"))
        add("no-stop", "skips prescriptions that have no stop date", ("day_one", "WHERE ", "WHERE stop IS NOT NULL AND "))
    if "lab" in q:
        lab, (_, sign, limit) = q["lab"], threshold(q["lab"])
        value = f"r.value {sign} {limit}"
        timing = WHEN[lab["when"]]
        found = f"r.patient_id = p.patient_id AND r.code = '{lab['code']}' AND {value}" + (f" AND {timing}" if timing else "")
        test = f"EXISTS (SELECT 1 FROM p_results r WHERE {found})"
        rest = found.replace(f" AND {value}", "")
        add("limit", "gets the edge of the limit wrong", ("matches", value, f"r.value {sign[0] if len(sign) > 1 else sign + '='} {limit}"))
        add("other-test", "forgets to check which lab test it is", ("matches", f"r.code = '{lab['code']}'", "true"))
        add("average", "uses the average result, not any result", ("matches", test, f"(SELECT avg(r.value) FROM p_results r WHERE {rest}) {sign} {limit}"))
        add("latest", "uses the latest result only", ("matches", test, f"(SELECT arg_max(r.value, r.day) FROM p_results r WHERE {rest}) {sign} {limit}"))
        add("first-result", "uses the first result only", ("matches", test, f"(SELECT arg_min(r.value, r.day) FROM p_results r WHERE {rest}) {sign} {limit}"))
        add("rows", "counts test results, not patients", ("matches", "\nWHERE ", f"\nJOIN p_results r ON {found}\nWHERE "))
        add("units", "ignores units", ("units", "u.from_unit = o.unit_in_file", "false"), ("results", "l.unit IS DISTINCT FROM s.unit", "false"))
        add("repeats", "keeps repeated rows", ("results", repeated, ""))
        add("cut-off", "never loads the last 5% of the lab file", ("units", "FROM raw_observations)", "FROM raw_observations WHERE rowid < (SELECT 0.95 * count(*) FROM raw_observations))"))
        if timing:
            add("same-day", "counts tests taken on day one", ("matches", timing, timing.replace("> ", ">= ").replace("< ", "<= ")))
            add("india", "converts the times to India time", ("dates", plain_day, clock.format("+ INTERVAL 330 MINUTE")))
            add("new-york", "converts the times to New York time", ("dates", plain_day, clock.format("- INTERVAL 5 HOUR")))
    add("impossible-day", "turns 30 February into 1 February", ("dates", plain_day, f"coalesce({plain_day}, try_cast(left(tidy(t), 8) || '01' AS DATE))"))
    add("unknown", "drops unknown patients without recording it", *((step, unknown, "") for step in ("diagnoses", "prescriptions", "results")))
    return {bug.key: bug for bug in bugs}


def plant(steps, bug):
    """Apply a bug to the steps. Fails loudly if the text it wants to change is not there."""
    steps = dict(steps)
    for step, old, new in bug.edits:
        if old not in steps[step]:
            raise ValueError(f"bug {bug.key!r} no longer fits step {step!r}")
        steps[step] = steps[step].replace(old, new)
    return steps

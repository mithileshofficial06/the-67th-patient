"""Step 4. Turn a question into SQL and count the patients who match.

The research question lives in question.json. Changing the question means changing that file, not this code.
The query API builds its counts with the same function.
"""
import json
import math
import re
from pathlib import Path

WHEN = {"after day one": "r.day > s.day_one", "before day one": "r.day < s.day_one", "any day": None}
COMPARE = {"above": ">", "at_least": ">=", "below": "<"}
VALID_CODE = "[0-9]{1,18}|[0-9]{1,7}-[0-9]|[A-Z]{3,5}"      # SNOMED, LOINC, and short names such as QALY


class QuestionError(Exception):
    """The question is not written in a way the pipeline understands."""


def only(rules, allowed, where):
    """Refuse anything we do not know. A rule that is quietly ignored would change the answer."""
    if not isinstance(rules, dict):
        raise QuestionError(f"{where} must be a set of rules")
    unknown = sorted(set(rules) - set(allowed))
    if unknown:
        raise QuestionError(f"{where} has something we do not know: {', '.join(unknown)}. Allowed: {', '.join(allowed)}")


def code(value):
    if isinstance(value, bool) or not re.fullmatch(VALID_CODE, str(value).strip()):
        raise QuestionError(f"{value!r} is not a valid code")
    return str(value).strip()


def drug(value):
    if not re.fullmatch(r"[a-z][a-z0-9 -]{1,60}", str(value).strip().lower()):
        raise QuestionError(f"{value!r} is not a valid drug name")
    return str(value).strip().lower()


def number(value):
    try:
        found = float(value)
    except (TypeError, ValueError, OverflowError):
        found = math.nan
    if isinstance(value, bool) or not abs(found) < 1e12:      # also false for "not a number"
        raise QuestionError(f"{value!r} is not a number we can use")
    return int(found) if found == int(found) else found


def age(value):
    years = number(value)
    if not isinstance(years, int) or not 2 <= years <= 90:      # everyone over 90 is stored as 90
        raise QuestionError(f"an age limit must be a whole number from 2 to 90, not {value!r}")
    return years


def threshold(lab):
    """The comparison written in a lab rule, for example ('above', '>', 5.7)."""
    found = [name for name in COMPARE if name in lab]
    if len(found) != 1:
        raise QuestionError("a lab rule needs exactly one of: above, at_least, below")
    return found[0], COMPARE[found[0]], number(lab[found[0]])


def check(q):
    """Read a question carefully and return a tidy copy of it."""
    only(q, ["text", "first_drug", "age_on_day_one", "diagnosis", "lab", "sex"], "the question")
    tidy = {"text": str(q["text"])} if "text" in q else {}
    if "first_drug" in q:
        tidy["first_drug"] = drug(q["first_drug"])
    if "age_on_day_one" in q:
        only(q["age_on_day_one"], ["at_least", "below"], "age_on_day_one")
        limits = tidy["age_on_day_one"] = {word: age(value) for word, value in q["age_on_day_one"].items()}
        if "first_drug" not in q:
            raise QuestionError("age_on_day_one needs first_drug, because day one is the first day of that drug")
        if not limits or limits.get("at_least", 0) >= limits.get("below", 999):
            raise QuestionError("age_on_day_one needs at_least, below, or both, and at_least must be the smaller one")
    if "diagnosis" in q:
        tidy["diagnosis"] = code(q["diagnosis"])
    if "lab" in q:
        lab = q["lab"]
        only(lab, ["code", "unit", *COMPARE, "when"], "lab")
        name, _, limit = threshold(lab)
        when = lab.get("when", "any day")
        if when not in WHEN:
            raise QuestionError(f"when must be one of: {', '.join(WHEN)}")
        if WHEN[when] and "first_drug" not in q:
            raise QuestionError(f"'{when}' needs first_drug, because day one is the first day of that drug")
        if "unit" not in lab:
            raise QuestionError(f'lab needs a unit, because {limit} means nothing without one. Use "" for a test that has none')
        tidy["lab"] = {"code": code(lab.get("code", "")), "unit": str(lab["unit"]), name: limit, "when": when}
    if "sex" in q:
        if q["sex"] not in ("F", "M"):
            raise QuestionError("sex must be F or M")
        tidy["sex"] = q["sex"]
    if not set(tidy) - {"text"}:
        raise QuestionError("the question has no rules")
    return tidy


def read_question(path):
    """Read a question file. Mistakes in it are found here, before any data is loaded."""
    try:
        q = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise QuestionError(f"{path} cannot be read ({error})") from None
    q = check(q)
    if not q.get("text", "").strip():
        raise QuestionError(f'{path} needs a "text" that says in words what is being asked')
    return q


def question_steps(q):
    """The SQL for one question. Every rule adds one line to the WHERE part."""
    q = check(q)      # only checked values ever reach the SQL
    steps, join, rules = {}, "", []

    if "first_drug" in q:
        # day one is the earliest start date of any prescription for the drug, alone or in a combination
        steps["day_one"] = f"""
CREATE OR REPLACE TEMP TABLE starts AS
SELECT patient_id, min(day) AS day_one, arg_min(age, day) AS age_on_day_one
FROM p_prescriptions WHERE regexp_matches(drug, '(^|\\+ ){q["first_drug"]}($| )')
GROUP BY patient_id"""
        join = "JOIN starts s ON s.patient_id = p.patient_id"

    for word, years in q.get("age_on_day_one", {}).items():
        rules.append(f"s.age_on_day_one {COMPARE[word]} {years}")
    if "sex" in q:
        rules.append(f"p.sex = '{q['sex']}'")
    if "diagnosis" in q:
        rules.append("EXISTS (SELECT 1 FROM p_diagnoses d WHERE d.patient_id = p.patient_id"
                     f" AND d.code = '{q['diagnosis']}')")
    if "lab" in q:
        _, sign, limit = threshold(q["lab"])
        timing = WHEN[q["lab"]["when"]]
        rules.append("EXISTS (SELECT 1 FROM p_results r WHERE r.patient_id = p.patient_id"
                     f" AND r.code = '{q['lab']['code']}' AND r.value {sign} {limit}{f' AND {timing}' if timing else ''})")

    where = "\n  AND ".join(rules) or "true"
    steps["matches"] = f"""
CREATE OR REPLACE TEMP TABLE matches AS
SELECT p.patient_id
FROM p_patients p {join}
WHERE {where}"""
    return steps

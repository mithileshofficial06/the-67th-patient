"""Step 4. Turn a question into SQL and count the patients who match.

The research question lives in question.json. Changing the question means changing that file, not this code.
The query API builds its counts with the same function.
"""
import re

WHEN = {"after day one": "r.day > s.day_one", "before day one": "r.day < s.day_one", "any day": None}
COMPARE = {"above": ">", "at_least": ">=", "below": "<"}


class QuestionError(Exception):
    """The question is not written in a way the pipeline understands."""


def code(value):
    if not re.fullmatch(r"[0-9]{1,18}|[0-9]{1,7}-[0-9]|[A-Z]{3,5}", str(value)):
        raise QuestionError(f"{value!r} is not a valid code")
    return f"'{value}'"


def drug(value):
    if not re.fullmatch(r"[a-z][a-z0-9 -]{1,60}", str(value).lower()):
        raise QuestionError(f"{value!r} is not a valid drug name")
    return str(value).lower()


def number(value):
    try:
        return repr(float(value)) if float(value) % 1 else str(int(float(value)))
    except (TypeError, ValueError, OverflowError):
        raise QuestionError(f"{value!r} is not a number") from None


def threshold(rule):
    """The comparison written in a rule, for example ('above', '>', '5.7')."""
    found = [name for name in COMPARE if name in rule]
    if len(found) != 1:
        raise QuestionError("a lab rule needs exactly one of: above, at_least, below")
    return found[0], COMPARE[found[0]], number(rule[found[0]])


def question_steps(q):
    """The SQL for one question. Every rule in the question adds one line to the WHERE part."""
    unknown = set(q) - {"text", "first_drug", "age_on_day_one", "diagnosis", "lab", "sex"}
    if unknown:
        raise QuestionError(f"unknown rule: {', '.join(sorted(unknown))}")
    steps, join, rules = {}, "", []

    if "first_drug" in q:
        name = drug(q["first_drug"])
        # day one is the earliest start date of any prescription for the drug, alone or in a combination
        steps["day_one"] = f"""
CREATE OR REPLACE TABLE starts AS
SELECT patient_id, min(day) AS day_one, arg_min(age, day) AS age_on_day_one
FROM p_prescriptions WHERE regexp_matches(drug, '(^|\\+ ){name}($| )')
GROUP BY patient_id"""
        join = "JOIN starts s ON s.patient_id = p.patient_id"

    if "age_on_day_one" in q:
        if "first_drug" not in q:
            raise QuestionError("age_on_day_one needs first_drug")
        for word, sign in (("at_least", ">="), ("below", "<")):
            if word in q["age_on_day_one"]:
                rules.append(f"s.age_on_day_one {sign} {number(q['age_on_day_one'][word])}")

    if "sex" in q:
        if q["sex"] not in ("F", "M"):
            raise QuestionError("sex must be F or M")
        rules.append(f"p.sex = '{q['sex']}'")

    if "diagnosis" in q:
        rules.append("EXISTS (SELECT 1 FROM p_diagnoses d WHERE d.patient_id = p.patient_id"
                     f" AND d.code = {code(q['diagnosis'])})")

    if "lab" in q:
        lab = q["lab"]
        when = lab.get("when", "any day")
        if when not in WHEN:
            raise QuestionError(f"when must be one of: {', '.join(WHEN)}")
        if WHEN[when] and "first_drug" not in q:
            raise QuestionError(f"'{when}' needs first_drug")
        _, sign, limit = threshold(lab)
        timing = f" AND {WHEN[when]}" if WHEN[when] else ""
        rules.append("EXISTS (SELECT 1 FROM p_results r WHERE r.patient_id = p.patient_id"
                     f" AND r.code = {code(lab['code'])} AND r.value {sign} {limit}{timing})")

    if not rules and not join:
        raise QuestionError("the question has no rules")
    where = "\n  AND ".join(rules) or "true"
    steps["matches"] = f"""
CREATE OR REPLACE TABLE matches AS
SELECT p.patient_id
FROM p_patients p {join}
WHERE {where}"""
    return steps

"""The hidden patients.

For every rule in the question we make twins: patients who are the same except for one detail. One twin only just
passes the rule and must be counted. The other only just fails it and must not be. We know the right result because
we made the patient, not because we ran any code.

The twins are mixed into the raw files, so they go through every step a real patient does. They get new random IDs on
every run, and no other module knows which patients are twins.
"""
import json
import random
import re
import uuid
from collections import Counter
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from decimal import Decimal

from .clean import UNITS_FILE
from .drugs import generic_name
from .load import read_header, read_rows
from .question import VALID_CODE, QuestionError, threshold

DAY_ONE = date(2010, 6, 15)      # the day the twins start the drug


@dataclass(frozen=True)
class Twin:
    name: str
    rule: str
    counted: bool                                     # the right result
    set_aside: dict = field(default_factory=dict)     # rows that must be set aside: {reason: how many}
    born: str = ""
    sex: str = "F"
    in_patients_file: bool = True
    diagnoses: tuple = ()     # (day, code, description)
    drugs: tuple = ()         # (start, stop, code, description)
    labs: tuple = ()          # (time, code, description, value, unit, type)
    real_id: str = ""


def at(day, clock="10:00:00"):
    return f"{day}T{clock}Z"


def years_before(day, years):
    return day.replace(year=day.year - years)


def borrow_words(folder, q):
    """Copy the folder's own spelling for the drug, diagnosis and lab test, so the twins look like real rows.

    Anything the folder does not have gets a simple stand-in.
    """
    def other_than(wanted, *choices):
        return next(choice for choice in choices if wanted not in (choice[0], generic_name(choice[1])))

    lab = q.get("lab", {"code": "", "when": "any day"})
    words = {
        "drug": ("0", f"{q.get('first_drug', 'none')} 500 MG Oral Tablet"),
        "other_drug": other_than(q.get("first_drug"), ("1", "Zinc 10 MG Oral Tablet"), ("2", "Aspirin 81 MG Oral Tablet")),
        "diagnosis": (q.get("diagnosis", ""), "Diagnosis"),
        "other_diagnosis": other_than(q.get("diagnosis"), ("10509002", "Acute bronchitis"), ("38341003", "Hypertension")),
        "lab": (lab["code"], "Lab test", lab.get("unit", "")),
        "other_lab": other_than(lab["code"], ("9999-9", "Another test"), ("9998-1", "Another test")) + (lab.get("unit", ""),),
        "decimals": 1,      # how finely the lab writes its results
    }

    if "first_drug" in q:
        needed = {"drug", "other_drug"}
        for row in read_rows(folder / "medications.csv"):
            name = generic_name(row["DESCRIPTION"])
            kind = "drug" if name == q["first_drug"] else "other_drug" if name and q["first_drug"] not in name else None
            if kind in needed:
                words[kind] = (row["CODE"], row["DESCRIPTION"])
                needed.discard(kind)
            if not needed:
                break
    if "diagnosis" in q:
        names = {row["CODE"].strip(): row["DESCRIPTION"] for row in read_rows(folder / "conditions.csv")
                 if re.fullmatch(VALID_CODE, row["CODE"].strip())}
        words["diagnosis"] = (q["diagnosis"], names.pop(q["diagnosis"], "Diagnosis"))
        stem = words["diagnosis"][1].lower()
        alike = sorted((c for c, name in names.items() if stem in name.lower()), key=lambda c: len(names[c]))
        if alike:
            words["other_diagnosis"] = (alike[0], names[alike[0]])
    if "lab" in q:
        needed = {"lab", "other_lab"}
        for number, row in enumerate(read_rows(folder / "observations.csv")):
            if row["CODE"].strip() == lab["code"]:
                if "lab" in needed and re.fullmatch(r"-?\d+(\.\d+)?", row["VALUE"].strip()):
                    words["lab"] = (lab["code"], row["DESCRIPTION"], lab.get("unit") or row["UNITS"])
                    words["decimals"] = min(4, len(row["VALUE"].strip().partition(".")[2]))
                    needed.discard("lab")
            elif "other_lab" in needed and row["TYPE"] == "numeric" and row["UNITS"] == words["lab"][2] and re.fullmatch(VALID_CODE, row["CODE"]):
                words["other_lab"] = (row["CODE"], row["DESCRIPTION"], row["UNITS"])
                needed.discard("other_lab")
            if not needed or number > 400_000:
                break
    return words


def make_twins(q, words):
    """All the twins for one question."""
    age_rule = q.get("age_on_day_one", {})
    lowest, highest = age_rule.get("at_least"), age_rule.get("below")
    usual_age = (lowest + highest) // 2 if lowest and highest else lowest + 5 if lowest else highest // 2 if highest else 40
    twins = []

    def add(name, rule, counted, like=None, **details):
        twins.append(replace(like or textbook, name=name, rule=rule, counted=counted, real_id=str(uuid.uuid4()), **details))

    def pills(start, stop=None, kind="drug", clock="10:00:00"):
        stop = start + timedelta(days=365) if stop is None else stop
        return (at(start, clock), at(stop) if stop else "", *words[kind])

    lab = q.get("lab")
    if lab:
        kind, _, limit = threshold(lab)
        limit = Decimal(str(limit))
        step = Decimal(1).scaleb(min(limit.as_tuple().exponent, -words["decimals"]))      # the smallest difference two results can have
        up = -1 if kind == "below" else 1
        just_in, just_out = (limit, limit - step) if kind == "at_least" else (limit + up * step, limit)
        rules = json.loads(UNITS_FILE.read_text(encoding="utf-8"))
        low, high = rules["possible_range"].get(lab["code"], (-10**12, 10**12))
        if not (low <= just_in <= high and low <= just_out <= high):
            raise QuestionError(f"{words['lab'][1]} goes from {low} to {high} (units.json), so {limit} is not a useful limit")
        clear_yes, clear_no = (min(max(limit + side * 20 * step, low), high) for side in (up, -up))
        when = lab["when"]
        side = -1 if when == "before day one" else 1

        def test(days=90, value=clear_yes, clock="10:00:00", unit=None, code="lab", day=None):
            moment = at(DAY_ONE + timedelta(days=side * days), clock) if day is None else day
            return (moment, words[code][0], words[code][1], str(value), words[code][2] if unit is None else unit, "numeric")

    textbook = Twin(
        name="textbook case", rule="all rules", counted=True, real_id=str(uuid.uuid4()),
        born=str(years_before(DAY_ONE, usual_age) - timedelta(days=100)), sex=q.get("sex", "F"),
        diagnoses=((str(DAY_ONE - timedelta(days=30)), *words["diagnosis"]),) if "diagnosis" in q else (),
        drugs=(pills(DAY_ONE),), labs=(test(),) if lab else ())
    twins.append(textbook)

    if lowest:
        birthday = years_before(DAY_ONE, lowest)
        add(f"turns {lowest} on day one", "age", True, born=str(birthday))
        add(f"one day short of {lowest} on day one", "age", False, born=str(birthday + timedelta(days=1)))
        add(f"starts at {lowest - 1}, starts again at {lowest + 1}", "age", False, born=str(years_before(DAY_ONE, lowest - 1)),
            drugs=(pills(DAY_ONE), pills(DAY_ONE + timedelta(days=740))), **({"labs": (test(900),)} if lab else {}))
        add("birth date is blank", "bad input", False, born="")
    if highest:
        birthday = years_before(DAY_ONE, highest)
        add(f"one day short of {highest} on day one", "age", True, born=str(birthday + timedelta(days=1)))
        add(f"turns {highest} on day one", "age", False, born=str(birthday))
    if "sex" in q:
        add("the other sex", "sex", False, sex="M" if q["sex"] == "F" else "F")

    if "first_drug" in q:
        add("never took the drug", "drug", False, drugs=(pills(DAY_ONE, kind="other_drug"),))
        add("still taking it, no stop date", "drug", True, drugs=(pills(DAY_ONE, stop=""),))
        add("stop date typed before the start date", "bad input", True, drugs=(pills(DAY_ONE, stop=DAY_ONE - timedelta(days=9)),))
        if lab and when == "after day one":
            add("the file lists the later prescription first", "drug", True,
                drugs=(pills(DAY_ONE + timedelta(days=1500)), pills(DAY_ONE)), labs=(test(700),))

    if "diagnosis" in q:
        code, description = words["diagnosis"]
        add("diagnosed years later", "diagnosis", True, diagnoses=((str(DAY_ONE + timedelta(days=2000)), code, description),))
        add("diagnosis has no date", "diagnosis", True, diagnoses=(("", code, description),))
        add(f"only has: {words['other_diagnosis'][1]}", "diagnosis", False,
            diagnoses=((str(DAY_ONE - timedelta(days=30)), *words["other_diagnosis"]),))
        add("no diagnosis at all", "diagnosis", False, diagnoses=())

    if lab:
        unit = words["lab"][2]
        add(f"result is {just_in} {unit}", "result", True, labs=(test(value=just_in),))
        add(f"result is {just_out} {unit}", "result", False, labs=(test(value=just_out),))
        add("matching value, but from another test", "result", False, labs=(test(code="other_lab"),))
        add("one match, then years of normal results", "result", True,
            labs=(test(1 if when != "any day" else 90, just_in),) + tuple(test(200 * n, clear_no) for n in range(2, 9)))
        add("three matching results", "result", True, labs=(test(90), test(180), test(270)))
        if when != "any day":
            add("tested later the same day" if side > 0 else "tested earlier the same day", "timing", False,
                drugs=(pills(DAY_ONE, clock="12:00:00"),), labs=(test(0, clock="17:00:00" if side > 0 else "07:00:00"),))
            add("tested that evening" if side > 0 else "tested that night", "timing", False,
                drugs=(pills(DAY_ONE, clock="17:00:00" if side > 0 else "20:00:00"),), labs=(test(0, clock="20:00:00" if side > 0 else "17:00:00"),))
            midnight = ("23:55:00", "00:05:00") if side > 0 else ("00:05:00", "23:55:00")
            add("tested ten minutes later, past midnight" if side > 0 else "tested ten minutes earlier, before midnight", "timing", True,
                drugs=(pills(DAY_ONE, clock=midnight[0]),), labs=(test(1, clock=midnight[1]),))
            add("only tested on the wrong side of day one", "timing", False, labs=(test(-90),))

        add("same result written three times", "bad input", True, set_aside={"repeated row": 2}, labs=(test(),) * 3)
        add("result in a unit this test never uses", "bad input", False, set_aside={"unit is wrong for this test": 1},
            labs=(test(unit="mm[Hg]" if unit != "mm[Hg]" else "kg"),))
        add("test on 30 February", "bad input", False, set_aside={"date is missing or impossible": 1},
            labs=(test(day="2011-02-30T10:00:00Z"),))
        add("test dated in the future", "bad input", False, set_aside={"date is missing or impossible": 1},
            labs=(test(day=at(f"{date.today().year + 5}-01-15")),))
        add("test dated before birth", "bad input", False, set_aside={"date is before birth": 1}, labs=(test(day="1901-01-15T10:00:00Z"),))
        add("result is blank", "bad input", False, set_aside={"result is blank": 1}, labs=(test(value=""),))
        add("result is a word", "bad input", False, set_aside={"result is not a number": 1}, labs=(test(value="high"),))
        name_in_note = (at(DAY_ONE), "72166-2", "Note", "Spoke to {name}, SSN {ssn}", "", "text")
        add("own name and SSN typed into a note", "bad input", True, labs=(test(), name_in_note))

        for r in rules["convert"]:
            if r["code"] == lab["code"] and r["to"] == unit and r["times"] != 1:
                below = int((float(limit) - r["plus"]) / r["times"])        # the last whole number below the limit
                for value in (below, below + 1):
                    if not r.get("at_least", value) <= value < r.get("below", value + 1):
                        continue
                    converted = value * r["times"] + r["plus"]
                    passes = {"above": converted > float(limit), "at_least": converted >= float(limit), "below": converted < float(limit)}[kind]
                    add(f"result is {value} {r['from']} ({converted:.2f} {unit})", "result", passes, labs=(test(value=value, unit=r["from"]),))
        if lab["code"] in rules["possible_range"]:
            add(f"result is {high * 3} {unit}, which nobody survives", "bad input", False, set_aside={"result is impossible": 1}, labs=(test(value=high * 3),))

    missing = len(textbook.diagnoses) + len(textbook.drugs) + len(textbook.labs)
    add("not in patients.csv", "bad input", False, set_aside={"unknown patient": missing}, in_patients_file=False)
    return twins


def twin_rows(folder, twins):
    """The twins' rows for each file, in that file's own column order."""
    rows = {"patients": [], "conditions": [], "medications": [], "observations": []}
    for twin in twins:
        first, last = random.choice(["Asha", "Marco", "Lena", "Kofi", "Mina"]), random.choice(["Rao", "Silva", "Novak", "Mensah", "Tan"])
        first, last = f"{first}{random.randint(100, 999)}", f"{last}{random.randint(100, 999)}"
        ssn = f"999-{random.randint(10, 99)}-{random.randint(1000, 9999)}"
        if twin.in_patients_file:
            rows["patients"].append({
                "Id": twin.real_id, "BIRTHDATE": twin.born, "SSN": ssn, "FIRST": first, "LAST": last, "GENDER": twin.sex,
                "DRIVERS": f"S999{random.randint(10000, 99999)}", "PASSPORT": f"X{random.randint(10**7, 10**8 - 1)}X",
                "RACE": "white", "ADDRESS": f"{random.randint(100, 999)} Hidden Twin Road", "CITY": "Boston", "STATE": "Massachusetts"})
        visit = {"PATIENT": twin.real_id, "ENCOUNTER": str(uuid.uuid4())}
        rows["conditions"] += [visit | {"START": d, "CODE": c, "DESCRIPTION": n} for d, c, n in twin.diagnoses]
        rows["medications"] += [visit | {"START": a, "STOP": z, "CODE": c, "DESCRIPTION": n} for a, z, c, n in twin.drugs]
        rows["observations"] += [visit | {"DATE": d, "CODE": c, "DESCRIPTION": n, "VALUE": v.format(name=f"{first} {last}", ssn=ssn), "UNITS": u, "TYPE": t}
                                 for d, c, n, v, u, t in twin.labs]
    return {name: [[row.get(column, "") for column in read_header(folder / f"{name}.csv")] for row in found] for name, found in rows.items()}


def check_twins(db, twins):
    """Compare what the pipeline did to each twin with what should have happened."""
    counted = {row[0] for row in db.execute("SELECT DISTINCT patient FROM matches JOIN ids USING (patient_id)").fetchall()}
    aside = {twin.real_id: Counter() for twin in twins}
    for patient, problem in db.execute("SELECT patient, problem FROM set_aside").fetchall():
        if patient in aside:
            aside[patient][problem] += 1
    checks = []
    for twin in twins:
        was_counted, found = twin.real_id in counted, dict(aside[twin.real_id])
        wrong = []
        if was_counted != twin.counted:
            wrong.append("must be counted, but was not" if twin.counted else "must not be counted, but was")
        if found != twin.set_aside:
            wrong.append(f"rows set aside should be {twin.set_aside or 'none'}, but were {found or 'none'}")
        checks.append({"name": twin.name, "rule": twin.rule, "should_count": twin.counted, "was_counted": was_counted,
                       "right": not wrong, "wrong": "; ".join(wrong)})
    return checks

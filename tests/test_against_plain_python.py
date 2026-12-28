"""Count the same thing twice, in two very different ways.

The counter below is plain Python: no SQL, no code from the pipeline, no twins. It goes through a large messy hospital
patient by patient. If the pipeline and this counter ever disagree, one of them is wrong.
"""
import random
from datetime import date, timedelta

import pytest

from conftest import KEY
from core import pipeline
from hospital import METFORMIN, Hospital

DRUGS = [METFORMIN, "Metformin hydrochloride 850 MG / sitagliptin 50 MG Oral Tablet", "Aspirin 81 MG Oral Tablet", "Zinc 10 MG Oral Tablet"]
DIAGNOSES = [("44054006", "Diabetes"), ("15777000", "Prediabetes"), ("38341003", "Hypertension")]


def messy_hospital(seed):
    """400 patients with random histories, and mistakes in about one row in ten."""
    chance, hospital = random.Random(seed), Hospital()
    some_day = lambda: date(2009, 1, 1) + timedelta(days=chance.randrange(1500))
    for _ in range(400):
        born = date(2009, 1, 1) - timedelta(days=chance.randrange(365 * chance.choice([40, 40, 100])))
        patient = hospital.patient(born=chance.choice([str(born)] * 20 + ["", "1850-01-01", "2030-01-01"]), sex=chance.choice("FM"),
                                   died=chance.choice(["", "", "2012-06-01"]))
        for code, name in chance.sample(DIAGNOSES, chance.randrange(4)):
            hospital.diagnose(patient, day=chance.choice([str(some_day()), ""]), code=chance.choice([code] * 9 + ["not a code"]), name=name)
        for _ in range(chance.randrange(4)):
            hospital.prescribe(patient, day=chance.choice([str(some_day())] * 9 + ["2010-02-31", "2999-01-01", "1901-01-01"]),
                               drug=chance.choice(DRUGS * 3 + [""]), stop=chance.choice(["", "2009-06-01", "2014-01-01"]))
        starts = [row["START"][:10] for row in hospital.rows["medications"] if row["PATIENT"] == patient] or [str(some_day())]
        for _ in range(chance.randrange(5)):
            day = chance.choice([str(some_day()), chance.choice(starts)])      # often on the very day of a prescription
            value, unit = chance.choice([(f"{chance.uniform(5, 8):.1f}", "%")] * 5 + [(str(chance.randrange(30, 60)), "mmol/mol"), ("6.6", "mg/dL"), ("", "%"), ("60", "%"), ("high", "%")])
            hospital.test(patient, day=chance.choice([day] * 9 + ["2999-01-01", "1901-01-01", ""]), value=value, unit=unit)
        hospital.test(patient, day=str(some_day()), value="9.9", unit=chance.choice(["mg/dL", "mg/dL", ""]), code="2339-0", name="Glucose")
        hospital.test(patient, day=str(some_day()), value="7.2", code=chance.choice(["4548-4", "??"]), unit="", kind="text")
    for rows in hospital.rows.values():
        rows += chance.sample(rows, 20)                                       # repeated rows
    for file in ("conditions", "medications", "observations"):
        hospital.rows[file].append(hospital.rows[file][0] | {"PATIENT": "nobody"})
    for row in chance.sample(hospital.rows["patients"], 10):                  # the same ID with other details
        hospital.rows["patients"].append(row | {"BIRTHDATE": "2008-01-01", "GENDER": "F"})
    for rows in hospital.rows.values():
        chance.shuffle(rows)
    return hospital


def real_date(text):
    try:
        day = date.fromisoformat(text[:10])
    except ValueError:
        return None
    return day if date(1900, 1, 1) <= day <= date.today() else None


def matches(hospital, patient, q):
    """Does one patient match the question? Written the way a person would check it with the files open."""
    own = lambda file: [row for row in hospital.rows[file] if row["PATIENT"] == patient["Id"]]
    born = real_date(patient["BIRTHDATE"])
    alive = lambda day: day is not None and (born is None or day >= born)
    if "sex" in q and patient["GENDER"] != q["sex"]:
        return False
    if "diagnosis" in q and not any(row["CODE"] == q["diagnosis"] for row in own("conditions")):
        return False
    day_one = None
    if "first_drug" in q:
        starts = [real_date(row["START"]) for row in own("medications") if q["first_drug"] in row["DESCRIPTION"].lower()]
        starts = [day for day in starts if alive(day)]
        if not starts:
            return False
        day_one = min(starts)
    if "age_on_day_one" in q:
        if born is None:
            return False
        age = day_one.year - born.year - ((day_one.month, day_one.day) < (born.month, born.day))
        if not q["age_on_day_one"].get("at_least", 0) <= age < q["age_on_day_one"].get("below", 999):
            return False
    if "lab" in q:
        lab, found = q["lab"], False
        for row in own("observations"):
            day = real_date(row["DATE"])
            if row["CODE"] != lab["code"] or not alive(day) or row["VALUE"] in ("", "high") or row["UNITS"] not in ("%", "mmol/mol"):
                continue
            value = float(row["VALUE"]) if row["UNITS"] == "%" else 0.09148 * float(row["VALUE"]) + 2.152
            in_time = {"any day": True, "after day one": day_one and day > day_one, "before day one": day_one and day < day_one}[lab["when"]]
            limits = value > lab.get("above", -1) and value >= lab.get("at_least", -1) and value < lab.get("below", 999)
            found = found or (in_time and limits and 2 <= value <= 25)
        if not found:
            return False
    return True


def random_question(seed):
    chance = random.Random(seed)
    q = {"first_drug": chance.choice(["metformin", "aspirin", "zinc"])}
    if chance.random() < 0.7:
        limit = chance.randrange(10, 35)
        q["age_on_day_one"] = chance.choice([{"at_least": limit}, {"below": limit}, {"at_least": limit - 8, "below": limit + 5}])
    if chance.random() < 0.5:
        q["diagnosis"] = chance.choice(DIAGNOSES)[0]
    if chance.random() < 0.3:
        q["sex"] = chance.choice("FM")
    q["lab"] = {"code": "4548-4", "unit": "%", chance.choice(["above", "at_least", "below"]): chance.choice([5.7, 6, 6.5, 7]),
                "when": chance.choice(["after day one", "before day one", "any day"])}
    return q


@pytest.fixture(scope="module")
def messy(tmp_path_factory):
    hospital = messy_hospital(67)
    return hospital, hospital.write(tmp_path_factory.mktemp("messy") / "data")


@pytest.mark.parametrize("seed", range(20))
def test_both_counters_agree(messy, seed):
    hospital, folder = messy
    q = random_question(seed)
    seen = {}
    for row in hospital.rows["patients"]:
        seen.setdefault(row["Id"], row)
    expected = sum(matches(hospital, row, q) for row in seen.values())
    with pipeline.work_space(folder, q, KEY) as work:
        result = pipeline.judge(work)
    assert result["problems"] == []
    assert result["count"] == expected, q

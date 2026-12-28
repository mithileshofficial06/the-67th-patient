"""Can anybody be recognised from what the pipeline writes?"""
import json
from datetime import date

import duckdb
import pytest

from conftest import KEY
from core import private

SECRET_COLUMNS = ["Id", "BIRTHDATE", "SSN", "DRIVERS", "PASSPORT", "FIRST", "LAST", "MAIDEN", "ADDRESS"]


def table(result, name):
    with duckdb.connect(str(result.out / "store.duckdb"), read_only=True) as store:
        found = store.execute(f"SELECT * FROM {name}")
        columns = [column[0] for column in found.description]
        return [dict(zip(columns, row)) for row in found.fetchall()]


def everything_written(result):
    """All text in all output files, in lower case."""
    text = (result.out / "report.json").read_text() + (result.out / "set_aside.csv").read_text()
    return (text + json.dumps([table(result, name) for name in private.TABLES], default=str)).lower()


def test_no_personal_detail_is_written_anywhere(hospital, run):
    patients = hospital.matching(12)
    hospital.near_misses()
    for patient, row in zip(patients, hospital.rows["patients"]):
        note = f"Saw {row['FIRST']} {row['LAST']}, SSN {row['SSN']}, at {row['ADDRESS']}"
        hospital.test(patient, code="8251-1", name="Note", value=note, unit="", kind="text")
        hospital.diagnose(patient, code="55822004", name=f"High fat levels, told {row['FIRST']} to rest")
    result = run(hospital)
    written = everything_written(result)
    secrets = {row[column].lower() for row in hospital.rows["patients"] for column in SECRET_COLUMNS}
    secrets |= {row["ENCOUNTER"].lower() for name in ("conditions", "medications", "observations") for row in hospital.rows[name]}
    assert result.answer == 12
    assert [secret for secret in secrets if secret in written] == []


def test_a_leak_blocks_the_answer(hospital, run, monkeypatch):
    """If a step ever lets a name through, the last check has to stop it."""
    monkeypatch.setattr(private, "hide_rare_text", lambda db: 0)
    for patient, row in zip(hospital.matching(12), list(hospital.rows["patients"])):
        hospital.test(patient, code="8251-1", name="Note", value=f"SSN {row['SSN']}", unit="", kind="text")
    result = run(hospital)
    assert (result.status, result.answer) == ("withheld", None)
    assert result.problems == ["personal details found in the output: 12"]
    assert [file.name for file in result.out.iterdir()] == ["report.json"]


def test_only_the_expected_columns_are_kept(hospital, run):
    hospital.matching(10)
    result = run(hospital)
    assert {name: list(table(result, name)[0]) for name in private.TABLES} == {
        "patients": ["patient_id", "sex"],
        "diagnoses": ["patient_id", "visit_id", "code", "name", "day", "age"],
        "prescriptions": ["patient_id", "visit_id", "drug", "day", "stop", "age"],
        "results": ["patient_id", "visit_id", "code", "name", "day", "value", "unit", "words", "age"],
    }


def test_the_same_patient_always_gets_the_same_made_up_id(hospital, run):
    hospital.matching(12)
    first, second = run(hospital, out="first"), run(hospital, out="second")
    other = run(hospital, out="other", key=b"another key")
    ids = [{row["patient_id"] for row in table(result, "patients")} for result in (first, second, other)]
    assert ids[0] == ids[1] and not ids[0] & ids[2]
    assert table(first, "results") == table(second, "results")


def test_dates_move_but_the_days_between_them_do_not(hospital, run):
    hospital.matching(12)
    result = run(hospital)
    starts = {row["patient_id"]: row["day"] for row in table(result, "prescriptions")}
    tests = {row["patient_id"]: row["day"] for row in table(result, "results")}
    moved = {(date(2012, 5, 1) - day).days for day in starts.values()}
    assert {(tests[patient] - starts[patient]).days for patient in starts} == {365}
    assert min(moved) >= 1 and max(moved) <= 365 and len(moved) > 6


def test_ages_come_from_the_true_dates(hospital, run):
    """Everyone turns 18 on the day they start. Moving the dates first would make some of them 17."""
    hospital.matching(40, born="1994-05-01")
    result = run(hospital)
    assert result.answer == 40
    assert {row["age"] for row in table(result, "prescriptions")} == {18}


def test_nobody_is_older_than_90(hospital, run):
    hospital.matching(12, born="1911-01-01")
    assert {row["age"] for row in table(run(hospital), "prescriptions")} == {90}


def test_text_shared_by_ten_patients_stays_and_rarer_text_goes(hospital, run):
    for n, patient in enumerate(hospital.matching(19)):
        hospital.test(patient, code="72166-2", name="Smoking", value="Never smoker" if n < 10 else "Used to smoke", unit="", kind="text")
    words = {row["words"] for row in table(run(hospital), "results")}
    assert words == {None, "Never smoker"}


def test_a_surname_that_is_also_an_ordinary_word(hospital, run, monkeypatch):
    """A patient called Brown must not block a hospital where ten people have a brown sample. A note about one person still does."""
    patients = hospital.matching(12)
    hospital.rows["patients"][0]["LAST"] = "Brown"
    for patient in patients:
        hospital.test(patient, code="5778-6", name="Colour", value="Brown", unit="", kind="text")
    assert run(hospital).answer == 12

    monkeypatch.setattr(private, "hide_rare_text", lambda db: 0)
    hospital.rows["patients"][1]["LAST"] = "Silver"
    hospital.test(patients[1], code="8251-1", name="Note", value="Silver", unit="", kind="text")
    assert run(hospital).problems == ["personal details found in the output: 1"]


@pytest.mark.parametrize("text, leaks", [
    ("nothing here", 0), ("999-01-0001", 1), ("ssn is 999-01-0001.", 1), ("testlast1", 1), ("999-01-00011", 0), ("Brown discharge", 0),
])
def test_find_leaks(text, leaks):
    assert private.find_leaks({"999-01-0001", "testlast1", "brown"}, {text: False}) == leaks


def test_the_key_is_made_once(tmp_path):
    first = private.secret_key(tmp_path / "secret.key")
    assert len(first) == 64 and private.secret_key(tmp_path / "secret.key") == first
    assert private.made_up_id(KEY, "P", "x") != private.made_up_id(first, "P", "x")

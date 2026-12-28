"""Do the hidden twins catch what they should, and only that?"""
import duckdb
import pytest

from conftest import KEY
from core import pipeline
from core.bugs import make_bugs
from core.question import check
from core.twins import borrow_words
from hospital import OFFICIAL, Hospital

# a second question that uses the opposite of every rule in the official one
OPPOSITE = {"text": "Boys and men who started metformin before 40 and had a low HbA1c before that", "first_drug": "metformin",
            "age_on_day_one": {"below": 40}, "sex": "M", "diagnosis": "44054006",
            "lab": {"code": "4548-4", "unit": "%", "below": 7.5, "when": "before day one"}}


def busy_hospital():
    hospital = Hospital()
    hospital.matching(12)
    hospital.near_misses()
    return hospital


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    return busy_hospital().write(tmp_path_factory.mktemp("twins") / "data")


def names_of_bugs(q):
    empty = {"diagnosis": ("", "Diagnosis")}
    return list(make_bugs(check(q), empty))


@pytest.mark.parametrize("q", [OFFICIAL, OPPOSITE], ids=["official question", "opposite question"])
def test_every_planted_bug_is_blocked(folder, q):
    results = list(pipeline.try_bugs(folder, q, KEY, "all"))
    assert [bug["key"] for bug in results] == names_of_bugs(q)
    assert [bug["key"] for bug in results if not bug["caught"]] == []


@pytest.mark.parametrize("q", [
    {"diagnosis": "10509002"},
    {"diagnosis": "44054006", "sex": "M"},
    {"first_drug": "zinc"},
    {"first_drug": "insulin", "age_on_day_one": {"below": 3}},
    {"first_drug": "metformin", "age_on_day_one": {"at_least": 90}},
    {"first_drug": "metformin", "age_on_day_one": {"at_least": 17, "below": 18}},
    {"lab": {"code": "4548-4", "unit": "%", "above": 9}},
    {"lab": {"code": "4548-4", "unit": "%", "at_least": 10}},
    {"lab": {"code": "4548-4", "unit": "%", "below": 4}},
    {"lab": {"code": "4548-4", "unit": "%", "above": 24.5}},
    {"lab": {"code": "10834-0", "below": 3.5, "unit": "g/dL"}},
    {"lab": {"code": "9999-9", "unit": "", "above": 0}},
    {"lab": {"code": "2339-0", "above": 126, "unit": "mg/dL"}},
    {"lab": {"code": "2345-7", "unit": "mg/dL", "above": 0.001}},
    {"first_drug": "metformin", "lab": {"code": "4548-4", "unit": "%", "at_least": 6.5, "when": "before day one"}},
], ids=str)
def test_no_false_alarm(folder, q):
    """When nothing is wrong, the twins must stay silent, whatever the question."""
    assert pipeline.test_question(q, KEY)["problems"] == []
    with pipeline.work_space(folder, q, KEY) as work:
        assert pipeline.judge(work)["problems"] == []


@pytest.mark.parametrize("table", ["raw_patients", "raw_medications", "raw_observations"])
def test_a_twin_that_goes_missing_blocks_the_answer(folder, table):
    with pipeline.work_space(folder, OFFICIAL, KEY) as work:
        column = "Id" if table == "raw_patients" else "PATIENT"
        work["db"].execute(f"DELETE FROM {table} WHERE {column} = ?", [work["twins"][0].real_id])
        assert any("textbook case" in problem for problem in pipeline.judge(work)["problems"])


def test_one_lost_real_row_blocks_the_answer(folder):
    """No twin is touched here. The row count alone has to notice."""
    with pipeline.work_space(folder, OFFICIAL, KEY) as work:
        work["db"].execute("DELETE FROM raw_conditions WHERE line = 4")
        assert pipeline.judge(work)["problems"] == ["conditions.csv: 1 rows went missing"]


def test_nothing_is_written_when_the_answer_is_blocked(run, monkeypatch):
    monkeypatch.setitem(pipeline.clean.STEPS, "real_days", pipeline.clean.STEPS["real_days"].replace("current_date", "DATE '3000-01-01'"))
    result = run(busy_hospital())
    assert (result.status, result.answer) == ("withheld", None)
    assert [file.name for file in result.out.iterdir()] == ["report.json"]


def test_the_twins_are_new_in_every_run_and_gone_afterwards(folder, run):
    runs = []
    for _ in range(2):
        with pipeline.work_space(folder, OFFICIAL, KEY) as work:
            runs.append({twin.real_id for twin in work["twins"]})
    assert len(runs[0]) == len(runs[1]) >= 30 and not runs[0] & runs[1]
    hospital = busy_hospital()
    result = run(hospital)
    with duckdb.connect(str(result.out / "store.duckdb"), read_only=True) as store:
        assert store.execute("SELECT count(*) FROM patients").fetchone()[0] == len(hospital.rows["patients"])


def test_the_twins_copy_the_words_of_the_folder(folder):
    words = borrow_words(folder, check(OFFICIAL))
    assert words["drug"][1].startswith("24 HR Metformin")
    assert words["diagnosis"] == ("44054006", "Diabetes")
    assert words["other_diagnosis"] == ("15777000", "Prediabetes")
    assert words["lab"] == ("4548-4", "Hemoglobin A1c", "%")

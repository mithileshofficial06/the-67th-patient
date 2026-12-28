"""Does the query API count correctly, and does it refuse when it should?"""
import pytest
from fastapi.testclient import TestClient

from conftest import KEY
from core import api, pipeline
from hospital import OFFICIAL, Hospital


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    """One finished run: 12 patients who match, 5 near misses, and 9 with a rare illness."""
    hospital = Hospital()
    hospital.matching(12)
    hospital.near_misses()
    for _ in range(9):
        hospital.diagnose(hospital.patient(), code="1234567", name="Rare illness")
    home = tmp_path_factory.mktemp("api")
    pipeline.run(hospital.write(home / "data"), home / "out", OFFICIAL, KEY)
    return home / "out"


@pytest.fixture(scope="module")
def ask(out):
    client = TestClient(api.make_app(out, KEY))
    return lambda path, **values: client.get(path, params=values)


@pytest.mark.parametrize("values, patients", [
    ({"diagnosis": "44054006"}, 16),
    ({"drug": "metformin"}, 16),
    ({"lab": "4548-4", "above": 5.7}, 16),
    ({"lab": "4548-4", "at_least": 5.7}, 17),
    ({"lab": "4548-4", "at_least": 5.7, "unit": "%"}, 17),
    ({"diagnosis": "44054006", "drug": "metformin", "lab": "4548-4", "above": 5.7}, 14),
])
def test_counts(ask, values, patients):
    answer = ask("/api/count", **values).json()
    assert (answer["status"], answer["patients"]) == ("counted", patients)
    assert answer["twins"] >= 5


def test_the_official_question(out):
    answer = TestClient(api.make_app(out, KEY)).post("/api/question", json=OFFICIAL).json()
    assert (answer["status"], answer["patients"]) == ("counted", 12)


@pytest.mark.parametrize("values", [
    {"diagnosis": "1234567"},                # 9 patients
    {"diagnosis": "15777000"},               # 1 patient
    {"diagnosis": "7654321"},                # nobody
    {"lab": "4548-4", "below": 5.8},         # 1 patient
])
def test_a_small_group_gets_the_same_answer_as_nobody(ask, values):
    """Nine, one and zero must look the same, or the refusal itself would give something away."""
    reply = ask("/api/count", **values)
    answer = reply.json()
    assert (reply.status_code, answer["status"], answer["patients"], answer["reason"]) == (200, "refused", None, api.TOO_FEW)


@pytest.mark.parametrize("values, message", [
    ({}, "the question has no rules"),
    ({"above": 5.7}, "needs lab"),
    ({"lab": "4548-4"}, "exactly one of"),
    ({"lab": "4548-4", "above": 5, "below": 9}, "exactly one of"),
    ({"lab": "4548-4", "above": 5.7, "unit": "mg/dL"}, "stored in %"),
    ({"lab": "4548-4", "above": "nan"}, "not a number"),
    ({"lab": "' OR 1=1 --", "above": 5}, "not a valid code"),
    ({"diagnosis": "1; DROP TABLE patients"}, "not a valid code"),
    ({"drug": "x' OR '1'='1"}, "not a valid drug name"),
    ({"drug": ".*"}, "not a valid drug name"),
])
def test_a_bad_request_is_explained(ask, values, message):
    reply = ask("/api/count", **values)
    assert reply.status_code == 400 and message in reply.json()["detail"]


def test_the_lists_leave_out_small_groups(ask):
    choices = ask("/api/choices").json()
    assert [row["code"] for row in choices["diagnoses"]] == ["44054006"]
    assert [(row["drug"], row["patients"]) for row in choices["drugs"]] == [("metformin", 16)]
    assert choices["labs"] == [{"code": "4548-4", "name": "Hemoglobin A1c", "unit": "%", "patients": 17}]


def test_a_wrong_twin_blocks_the_question(out, monkeypatch):
    """Break the shared SQL, and the API has to stop answering too."""
    original = api.question_steps
    broken = lambda q: {name: sql.replace("r.value > 5.7", "r.value >= 5.7") for name, sql in original(q).items()}
    monkeypatch.setattr(pipeline, "question_steps", broken)
    monkeypatch.setattr(api, "question_steps", broken)
    answer = TestClient(api.make_app(out, KEY)).get("/api/count", params={"lab": "4548-4", "above": 5.7}).json()
    assert (answer["status"], answer["patients"]) == ("withheld", None)
    assert "result is 5.7 %" in answer["reason"]


def test_without_a_finished_run_there_is_nothing_to_ask(tmp_path):
    client = TestClient(api.make_app(tmp_path, KEY))
    assert client.get("/api/count", params={"drug": "metformin"}).status_code == 503
    assert client.get("/api/report").status_code == 404


def test_the_api_can_only_read(out):
    client = TestClient(api.make_app(out, KEY))
    before = (out / "store.duckdb").read_bytes()
    assert client.get("/api/count", params={"drug": "metformin"}).status_code == 200
    assert client.delete("/api/count").status_code == 405
    assert (out / "store.duckdb").read_bytes() == before

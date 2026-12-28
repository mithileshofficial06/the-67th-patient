"""Saves what the page shows when no server is running. All of it is written down while the real pipeline runs.

    python run.py path/to/folder && python run.py path/to/folder --break all
    python web/data/save.py path/to/folder
"""
import csv
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from fastapi.testclient import TestClient

from core import pipeline
from core.api import make_app
from core.question import read_question
from hospital import Hospital, sample

KEY = b"a key that is only used for the pictures on the page"
Q = read_question(ROOT / "question.json")
LENA = "turns 18 on day one"
EXAMPLES = ["diagnosis=44054006", "drug=metformin", "lab=4548-4&above=9"]      # the buttons above the form on the page
STEPS = {
    "raw": {
        "person": "SELECT Id, FIRST, LAST, BIRTHDATE, SSN, ADDRESS FROM raw_patients WHERE Id = ?",
        "diagnosis": "SELECT START, CODE, DESCRIPTION FROM raw_conditions WHERE PATIENT = ?",
        "drug": "SELECT START, DESCRIPTION FROM raw_medications WHERE PATIENT = ?",
        "result": "SELECT DATE, DESCRIPTION, VALUE, UNITS FROM raw_observations WHERE PATIENT = ?"},
    "clean": {
        "drug": "SELECT CAST(day AS VARCHAR) AS day, drug FROM prescriptions WHERE patient = ?",
        "result": "SELECT CAST(day AS VARCHAR) AS day, value, unit FROM results WHERE patient = ?"},
    "hidden": {
        "person": "SELECT patient_id, days_back FROM p_patients JOIN ids USING (patient_id) WHERE patient = ?",
        "diagnosis": "SELECT CAST(day AS VARCHAR) AS day, code FROM p_diagnoses JOIN ids USING (patient_id) WHERE patient = ?",
        "drug": "SELECT CAST(day AS VARCHAR) AS day, age FROM p_prescriptions JOIN ids USING (patient_id) WHERE patient = ?",
        "result": "SELECT CAST(day AS VARCHAR) AS day FROM p_results JOIN ids USING (patient_id) WHERE patient = ?"},
}


def write(name, content):
    (HERE / name).write_text(json.dumps(content, indent=2), encoding="utf-8")


def follow_lena(folder):
    """What every step did to the rows of one twin."""
    with pipeline.work_space(folder, Q, KEY) as work:
        assert pipeline.judge(work)["problems"] == []
        lena = next(twin.real_id for twin in work["twins"] if twin.name == LENA)

        def row(sql):
            found = work["db"].execute(sql, [lena])
            return dict(zip([column[0] for column in found.description], found.fetchone()))
        return {step: {part: row(sql) for part, sql in parts.items()} for step, parts in STEPS.items()}


def bad_rows():
    """The bad rows of the sample hospital, as they stand in the files, with the reason the pipeline gave."""
    hospital, broken = sample()
    clean = Hospital()      # the same patients without the bad rows
    clean.matching(40), clean.near_misses()
    with tempfile.TemporaryDirectory() as temp:
        folder = hospital.write(Path(temp) / "data", extra=broken)
        report = pipeline.run(folder, Path(temp) / "out", Q, KEY)
        without = pipeline.run(clean.write(Path(temp) / "clean"), Path(temp) / "clean-out", Q, KEY)
        assert report["answer"] == without["answer"] and not any(file["set_aside"] for file in without["files"])
        lines = {name: (folder / f"{name}.csv").read_text(encoding="utf-8").split("\n") for name in pipeline.FILES}
        with open(Path(temp) / "out" / "set_aside.csv", encoding="utf-8") as file:
            rows = [row | {"line": int(row["line"]), "text": lines[row["file"].removesuffix(".csv")][int(row["line"]) - 1]} for row in csv.DictReader(file)]
    return {"answer": report["answer"], "rows": rows}



def answers():
    """What the query API says about each illness, each drug and the examples. Like everywhere, nothing under 10 patients."""
    api = TestClient(make_app(ROOT / "out", KEY))
    return {"choices": api.get("/api/choices").json(), "examples": {ask: api.get(f"/api/count?{ask}").json() for ask in EXAMPLES}}


if __name__ == "__main__":
    for name in ("report.json", "bugs.json"):
        shutil.copy(ROOT / "out" / name, HERE / name)
    write("lena.json", follow_lena(Path(sys.argv[1])))
    write("bad-rows.json", bad_rows())
    write("answers.json", answers())

"""Run the whole pipeline: load, clean, hide, count, check, and only then publish."""
import csv
import json
import shutil
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import duckdb

from . import clean, private
from .bugs import make_bugs, plant
from .load import NEEDED, check_folder, insert, load
from .question import QuestionError, check, question_steps
from .twins import borrow_words, check_twins, make_twins, twin_rows

FILES = {"patients": "people", "conditions": "diagnoses", "medications": "prescriptions", "observations": "results"}


@contextmanager
def work_space(folder, q, key):
    """Load the folder with the twins mixed in. Everything here is private and is deleted afterwards."""
    q = check(q)
    check_folder(folder)
    temp = Path(tempfile.mkdtemp(prefix="patient67-"))
    db = duckdb.connect(config={"temp_directory": str(temp / "spill")})      # in memory, so raw data never reaches a database file
    try:
        words = borrow_words(folder, q)
        twins = make_twins(q, words)
        extra = twin_rows(folder, twins)
        rows = load(db, folder, temp, extra)
        clean.prepare(db)
        private.make_id_tables(db, key, temp)
        db.execute("CREATE TABLE twin_ids (patient VARCHAR)")
        insert(db, "twin_ids", [(twin.real_id,) for twin in twins])
        yield {"db": db, "q": q, "folder": folder, "words": words, "twins": twins, "rows": rows,
               "twin_rows": {name: len(found) for name, found in extra.items()}, "bugs": make_bugs(q, words), "redo_from": 0}
    finally:
        db.close()
        shutil.rmtree(temp, ignore_errors=True)


def run_steps(work, bug=None):
    """Clean the rows, hide the patients and work out who matches the question."""
    db = work["db"]
    steps = clean.clean_steps(db) | private.STEPS | question_steps(work["q"])
    first = 0
    if bug:
        steps = plant(steps, bug)
        first = min(list(steps).index(step) for step, _, _ in bug.edits)
    # when several bugs are tried in a row, only redo the steps that this bug or the last one changed
    for sql in list(steps.values())[min(first, work["redo_from"]) if bug else 0:]:
        db.execute(sql)
    work["redo_from"] = first if bug else len(steps)
    # every row that was left out, with its reason. The patient column is only used to check the twins.
    parts = [f"SELECT '{name}.csv' AS file, line, patient, problem FROM {table} WHERE problem IS NOT NULL" for name, table in FILES.items()]
    parts.append("SELECT file, line, NULL, 'row cannot be read' FROM unreadable")
    db.execute("CREATE OR REPLACE TABLE set_aside AS " + " UNION ALL ".join(parts))


def check_books(work):
    """Every row that went in must come out, either kept or set aside with a reason."""
    db, books = work["db"], []
    for name, table in FILES.items():
        kept = db.execute(f"SELECT count(*) FROM p_{table.replace('people', 'patients')}").fetchone()[0]
        aside = db.execute("SELECT count(*) FROM set_aside WHERE file = ?", [f"{name}.csv"]).fetchone()[0]
        rows_in = work["rows"][name] + work["twin_rows"][name]
        books.append({"file": f"{name}.csv", "lost": rows_in - kept - aside})
    return books


def check_unit(work):
    """The limit in the question must be in the unit that the real results are in."""
    lab = work["q"].get("lab")
    if lab:
        unit = work["db"].execute("SELECT mode(coalesce(unit, '')) FROM lab_rows WHERE code = ? AND patient NOT IN (SELECT patient FROM twin_ids)",
                                  [lab["code"]]).fetchone()[0]
        if unit not in (None, lab["unit"]):
            raise QuestionError(f"the question uses {lab['unit'] or 'no unit'}, but this folder gives {lab['code']} in {unit or 'no unit'}")


def judge(work, bug=None):
    """Run the pipeline and test it with the twins. Returns the count of real patients and everything that went wrong."""
    db = work["db"]
    run_steps(work, bug)
    if not bug:
        check_unit(work)
    twins = check_twins(db, work["twins"])
    problems = [f"{t['name']}: {t['wrong']}" for t in twins if not t["right"]]

    everyone = db.execute("SELECT count(*) FROM matches").fetchone()[0]
    real = db.execute("SELECT count(*) FROM matches JOIN ids USING (patient_id) WHERE patient NOT IN (SELECT patient FROM twin_ids)").fetchone()[0]
    should_add = sum(t["should_count"] for t in twins)
    if everyone - real != should_add:
        problems.append(f"{should_add} twins should raise the count by {should_add}, but it rose by {everyone - real}")
    problems += [f"{b['file']}: {b['lost']:,} rows went missing" for b in check_books(work) if b["lost"]]
    problems.sort(key=lambda text: ("must not be counted" not in text, "must be counted" not in text))      # wrong counts first
    return {"count": real, "twins": twins, "problems": problems}


def test_question(q, key):
    """Ask a question in an empty hospital where only the twins live. Returns the checks and everything that went wrong."""
    with tempfile.TemporaryDirectory(prefix="patient67-") as folder:
        for name, columns in NEEDED.items():
            (Path(folder) / f"{name}.csv").write_text(",".join(columns) + "\n", encoding="utf-8")
        with work_space(Path(folder), q, key) as work:
            return judge(work)


def take_twins_out(work):
    """Remove the twins from every table, so nothing after this point can include them. Returns the final count."""
    db = work["db"]
    hidden = "SELECT patient_id FROM ids JOIN twin_ids USING (patient)"
    for table in [f"p_{name}" for name in private.TABLES] + ["matches"]:
        db.execute(f"DELETE FROM {table} WHERE patient_id IN ({hidden})")
    for table in [*FILES.values(), "set_aside"]:
        db.execute(f"DELETE FROM {table} WHERE patient IN (SELECT patient FROM twin_ids)")
    return db.execute("SELECT count(*) FROM matches").fetchone()[0]


def summary(work):
    """What happened to the real rows. The twins are already gone."""
    db = work["db"]
    one = lambda sql: db.execute(sql).fetchone()[0]
    files = []
    for name, table in FILES.items():
        reasons = dict(db.execute("SELECT problem, count(*) FROM set_aside WHERE file = ? GROUP BY 1 ORDER BY 2 DESC, 1", [f"{name}.csv"]).fetchall())
        kept = one(f"SELECT count(*) FROM {table} WHERE problem IS NULL")
        files.append({"file": f"{name}.csv", "rows": work["rows"][name], "kept": kept, "set_aside": reasons})
    changed = {
        "times shortened to the calendar day": one("SELECT (SELECT count(*) FROM prescriptions WHERE problem IS NULL) + (SELECT count(*) FROM results WHERE problem IS NULL)"),
        "drug descriptions turned into generic names": one("SELECT count(*) FROM prescriptions WHERE problem IS NULL"),
        "lab results converted to the test's unit, or relabelled": one("SELECT count(*) FROM results WHERE converted AND problem IS NULL"),
        "stop dates cleared, because they are impossible or before the start": one(
            "SELECT count(*) FROM prescriptions p JOIN raw_medications r USING (line) WHERE problem IS NULL AND p.stop IS NULL AND tidy(r.STOP) IS NOT NULL"),
        "death dates cleared, because they are impossible or before birth": one(
            "SELECT count(*) FROM people JOIN raw_patients USING (line) WHERE problem IS NULL AND died IS NULL AND tidy(DEATHDATE) IS NOT NULL"),
        "diagnoses kept without a usable date": one("SELECT count(*) FROM diagnoses WHERE day IS NULL AND problem IS NULL"),
    }
    without_visit = " UNION ALL ".join(f"SELECT 1 FROM {table} WHERE visit IS NULL AND problem IS NULL" for table in ("diagnoses", "prescriptions", "results"))
    noted = {
        "patients without a usable birth date, who never match an age rule": one("SELECT count(*) FROM people WHERE born IS NULL AND problem IS NULL"),
        "prescriptions with a blank stop date, read as still taking it": one(
            "SELECT count(*) FROM prescriptions JOIN raw_medications r USING (line) WHERE problem IS NULL AND tidy(r.STOP) IS NULL"),
        "text results with a blank unit, because words need none": one("SELECT count(*) FROM results WHERE unit IS NULL AND words IS NOT NULL AND problem IS NULL"),
        "number results with a blank unit, from tests that have none": one("SELECT count(*) FROM results WHERE unit IS NULL AND words IS NULL AND problem IS NULL"),
        "rows with a blank visit, kept without one": one(f"SELECT count(*) FROM ({without_visit})"),
        "prescriptions and results dated after death, kept as written": one(
            "SELECT (SELECT count(*) FROM prescriptions WHERE day > died AND problem IS NULL) + (SELECT count(*) FROM results WHERE day > died AND problem IS NULL)"),
    }
    return {"files": files, "changed": changed, "noted": noted}


def clear_old_results(out):
    """A failed run must never leave an older answer behind."""
    out.mkdir(parents=True, exist_ok=True)
    for name in ("store.duckdb", "report.json", "set_aside.csv", "bugs.json"):
        (out / name).unlink(missing_ok=True)


def run(folder, out, q, key, show_small=False):
    """One full run. The answer is written only if every check passes."""
    started = time.time()
    clear_old_results(out)
    report = {"question": q["text"], "status": "withheld", "answer": None}
    with work_space(folder, q, key) as work:
        result = judge(work)
        if not result["problems"] and take_twins_out(work) != result["count"]:
            result["problems"].append("the count changed when the twins were taken out")
        report |= {"twins": result["twins"], "problems": result["problems"]}
        if not result["problems"]:
            report |= summary(work)
            report["changed"]["rare text removed, because fewer than 10 patients share it"] = private.hide_rare_text(work["db"])
            private.write_store(work["db"], out / "store.duckdb")
            rows = work["db"].execute("SELECT file, line, problem FROM set_aside ORDER BY file, line").fetchall()
            with open(out / "set_aside.csv", "w", newline="", encoding="utf-8") as file:
                csv.writer(file).writerows([("file", "line", "reason"), *rows])
            released = private.texts_in_store(work["db"], out / "store.duckdb") | {text: False for text in [json.dumps(report), *(row[2] for row in rows)]}
            report["leaks"] = private.find_leaks(private.personal_details(work["db"]), released)
            if report["leaks"]:
                report["problems"] = [f"personal details found in the output: {report['leaks']}"]
                clear_old_results(out)
            elif result["count"] < private.SMALLEST_GROUP:
                report["status"] = "refused"
            else:
                report |= {"status": "released", "answer": result["count"]}
    report |= {"seconds": round(time.time() - started, 1), "finished": datetime.now().isoformat(timespec="seconds")}
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    if show_small and report["status"] == "refused":
        report["answer"] = result["count"]      # for the screen of the person who has the files. No file ever holds it
    return report


def try_bugs(folder, q, key, wanted=None):
    """Plant each bug on its own and see whether the twins catch it. Nothing here is published."""
    with work_space(folder, q, key) as work:
        correct = judge(work)
        if correct["problems"]:
            raise RuntimeError("the pipeline fails without a bug: " + "; ".join(correct["problems"]))
        for name, bug in work["bugs"].items():
            if wanted in (None, "all", name):
                broken = judge(work, bug)
                # the other number is never shown: subtracting it from the answer could reveal a small group
                yield {"key": name, "what": bug.what, "same_number": broken["count"] == correct["count"], "caught": bool(broken["problems"]),
                       "problems": broken["problems"], "number_in_public": correct["count"] if broken["count"] == correct["count"] >= private.SMALLEST_GROUP else None}

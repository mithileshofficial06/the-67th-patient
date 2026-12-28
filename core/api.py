"""The query API. It gives back counts of patients: never a row, never an ID, never a number under 10.

Before a question is answered, it is asked in an empty hospital where only the twins live. If one of them comes out
wrong, the question is not answered.
"""
import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import duckdb
import uvicorn
from fastapi import Body, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .load import sql_text
from .pipeline import test_question
from .private import SMALLEST_GROUP, TABLES
from .question import QuestionError, check, question_steps

PAGE = Path(__file__).parent.parent / "page"      # built from web/, so nobody needs Node to see it
TOO_FEW = f"Fewer than {SMALLEST_GROUP} patients match, so the number is not shown."
NOTHING_TO_ASK = "There is no finished run to ask. Either nothing has run yet, or the last run failed its own test."


def make_app(out, key):
    """The API for the results in one output folder."""
    app = FastAPI(title="The 67th Patient", description=__doc__)

    def open_store():
        """A fresh private workspace that can read the finished store but not change it."""
        store = out / "store.duckdb"
        if not store.exists():
            raise HTTPException(503, NOTHING_TO_ASK)
        db = duckdb.connect()
        db.execute(f"ATTACH {sql_text(store)} AS store (READ_ONLY)")
        for table in TABLES:
            db.execute(f"CREATE VIEW p_{table} AS SELECT * FROM store.{table}")
        return db

    @lru_cache(maxsize=1000)
    def twins_say(question):
        """What went wrong when the twins were asked this question, and how many of them there were."""
        result = test_question(json.loads(question), key)
        return result["problems"], len(result["twins"])

    def ask(q):
        with open_store() as db:
            if isinstance(q.get("lab"), dict):
                # a missing unit is filled in here, and the answer shows which one was used
                unit = db.execute("SELECT any_value(unit) FROM p_results WHERE code = ?", [str(q["lab"].get("code"))]).fetchone()[0] or ""
                q = q | {"lab": {"unit": unit} | q["lab"]}
                if q["lab"]["unit"] != unit:
                    raise QuestionError(f"results of this test are stored in {unit or 'no unit'}, not {q['lab']['unit']}")
            q = check(q)
            problems, twins = twins_say(json.dumps(q, sort_keys=True))
            answer = {"question": q, "twins": twins, "patients": None}
            if problems:
                return answer | {"status": "withheld", "reason": f"The pipeline failed its own test: {problems[0]}"}
            for sql in question_steps(q).values():
                db.execute(sql)
            patients = db.execute("SELECT count(*) FROM matches").fetchone()[0]
        if patients < SMALLEST_GROUP:
            return answer | {"status": "refused", "reason": TOO_FEW}
        return answer | {"status": "counted", "patients": patients}

    @app.exception_handler(QuestionError)
    def bad_question(_, error):
        return JSONResponse({"detail": str(error)}, status_code=400)

    @app.get("/api/count")
    def count(diagnosis: str | None = None, drug: str | None = None, lab: str | None = None, unit: str | None = None,
              above: float | None = None, at_least: float | None = None, below: float | None = None):
        """Count patients by diagnosis code, by generic drug name, by lab result, or by any mix of the three."""
        limits = {"unit": unit, "above": above, "at_least": at_least, "below": below}
        limits = {name: value for name, value in limits.items() if value is not None}
        if limits and lab is None:
            raise QuestionError(f"{', '.join(limits)} needs lab, the code of the test")
        q = {"diagnosis": diagnosis, "first_drug": drug, "lab": {"code": lab} | limits if lab is not None else None}
        return ask({name: value for name, value in q.items() if value is not None})

    @app.post("/api/question")
    def question(q: dict[str, Any] = Body(...)):
        """Answer a full research question, written the same way as question.json."""
        return ask(q)

    @app.get("/api/choices")
    def choices():
        """Everything that can be asked about. Anything with fewer than 10 patients is left out."""
        def common(table, columns, needed):
            found = db.execute(f"""SELECT {columns}, count(DISTINCT patient_id) AS patients FROM p_{table}
                WHERE {needed} IS NOT NULL GROUP BY 1 HAVING patients >= {SMALLEST_GROUP} ORDER BY patients DESC, 1""")
            names = [column[0] for column in found.description]
            return [dict(zip(names, row)) for row in found.fetchall()]

        with open_store() as db:
            return {"diagnoses": common("diagnoses", "code, mode(name) AS name", "code"),
                    "drugs": common("prescriptions", "drug", "drug"),
                    "labs": common("results", "code, mode(name) AS name, any_value(unit) AS unit", "value")}

    @app.get("/api/report")
    def report():
        """What happened in the last run: rows kept, rows set aside and why, and how every twin came out."""
        return read_result("report.json")

    @app.get("/api/bugs")
    def bugs():
        """What happened when bugs were planted on purpose (python run.py folder --break all)."""
        return read_result("bugs.json")

    def read_result(name):
        path = out / name
        if not path.exists():
            raise HTTPException(404, f"{name} has not been written yet")
        return json.loads(path.read_text(encoding="utf-8"))

    if PAGE.is_dir():
        app.mount("/", StaticFiles(directory=PAGE, html=True))
    return app


def serve(out, key, port=8067):
    """Open the API and the page on this computer only."""
    print(f"  Open http://localhost:{port} (the list of queries is at /docs). Press Ctrl+C to stop.\n", flush=True)
    uvicorn.run(make_app(out, key), host="127.0.0.1", port=port, log_level="warning")

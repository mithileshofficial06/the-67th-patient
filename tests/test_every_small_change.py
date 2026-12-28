"""Change the pipeline's SQL in every small way we can think of, one change at a time.

The bugs in core/bugs.py were picked by hand, so on their own they prove little. Here a script does the picking. It swaps
every operator, condition and function in the SQL, takes out every cleaning rule, and runs the pipeline on a messy hospital
after each change. Whatever changes the answer must be blocked by the twins.

See the full list with: python -m pytest tests/test_every_small_change.py -s
"""
import re
from collections import Counter

import duckdb

from conftest import KEY
from core import clean, pipeline, private
from core.bugs import Bug
from core.question import question_steps
from hospital import OFFICIAL
from test_against_plain_python import messy_hospital

SWAPS = [
    (r">=", ">"), (r"<=", "<"), (r"(?<![<>=-])>(?!=)", ">="), (r"(?<![<>=])<(?![=>])", "<="), (r"(?<![<>=!])=(?!=)", "<>"),
    (r"\bAND\b", "OR"), (r"\bOR\b", "AND"), (r"\bNOT\b", ""), (r"\bEXISTS\b", "NOT EXISTS"),
    (r"\bIS NULL\b", "IS NOT NULL"), (r"\bIS NOT NULL\b", "IS NULL"), (r"\bIS DISTINCT FROM\b", "="),
    (r"\bmin\(", "max("), (r"\barg_min\(", "arg_max("), (r"\bmode\(", "min("), (r"\bcoalesce\(", "greatest("),
    (r"\btidy\(", "("), (r"\bupper\(", "("), (r"\blower\(", "("), (r"\breal_day\(", "written_day("),
    (r"\+ u\.plus", "- u.plus"), (r"\* u\.times", "/ u.times"), (r"- to_days", "+ to_days"),
    (r"\b90\b", "80"), (r"\b10\)", "7)"), (r"1900", "2011"), (r"\bTHEN 1 ELSE 0\b", "THEN 0 ELSE 1"),
    (r"\bLEFT JOIN\b", "JOIN"), (r"ORDER BY line", "ORDER BY line DESC"),
    (r" WHERE problem IS NULL", ""), (r" AND p\.problem IS NULL", ""),
    (r"WHEN [^\n]*?THEN '[^']+'", "WHEN false THEN ''"),      # take out one cleaning rule
]


def small_changes(steps):
    """Every changed version of the SQL: (step, new SQL, what was changed)."""
    for step, sql in steps.items():
        for pattern, new in SWAPS:
            for found in re.finditer(pattern, sql):
                yield step, sql[:found.start()] + new + sql[found.end():], f"{step}: {found.group()} -> {new or 'nothing'}"


def published(db):
    """Everything about the real patients that a run would write down."""
    twins = "SELECT patient_id FROM ids JOIN twin_ids USING (patient)"
    tables = [db.execute(f"SELECT * FROM p_{table} WHERE patient_id NOT IN ({twins}) ORDER BY ALL").fetchall() for table in private.TABLES]
    aside = db.execute("""SELECT file, line, problem FROM set_aside
        WHERE patient IS NULL OR patient NOT IN (SELECT patient FROM twin_ids) ORDER BY ALL""").fetchall()
    return tables, aside


def test_every_change_to_the_answer_is_blocked(tmp_path, monkeypatch):
    hospital = messy_hospital(67)
    hospital.matching(12)
    hospital.near_misses()
    results, unnoticed = Counter(), []
    with pipeline.work_space(hospital.write(tmp_path / "data"), OFFICIAL, KEY) as work:
        db = work["db"]
        correct, before = pipeline.judge(work), published(db)
        assert correct["problems"] == []
        for step, sql, what in small_changes(clean.clean_steps(db) | private.STEPS | question_steps(OFFICIAL)):
            monkeypatch.setattr(pipeline, "plant", lambda steps, bug: steps | {step: sql})
            try:
                broken = pipeline.judge(work, Bug("change", what, ((step, "", ""),)))
            except duckdb.Error:
                results["not valid SQL"] += 1
                work["redo_from"] = 0
                continue
            if broken["problems"]:
                results["blocked"] += 1
            elif broken["count"] != correct["count"]:
                results["CHANGED THE ANSWER AND WAS NOT BLOCKED"] += 1
                unnoticed.append(what)
            elif published(db) == before:
                results["made no difference"] += 1
            else:
                results["missed, but the answer is the same"] += 1
                print("missed:", what)
    print(sum(results.values()), "changes:", dict(results))
    assert unnoticed == []
    assert results["blocked"] > 100

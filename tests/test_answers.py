"""Is the number right?"""
import json
import random

import pytest

from hospital import OFFICIAL


def test_counts_only_the_patients_who_match(hospital, run):
    hospital.matching(12)
    hospital.near_misses()
    result = run(hospital)
    assert (result.status, result.answer) == ("released", 12)
    assert all(twin["right"] for twin in result.twins)


def test_ten_patients_are_enough(hospital, run):
    hospital.matching(10)
    assert run(hospital).answer == 10


def test_nine_patients_are_refused_and_the_twins_do_not_change_that(hospital, run):
    hospital.matching(9)
    hospital.near_misses()
    nine = run(hospital, out="nine")
    assert sum(twin["was_counted"] for twin in nine.twins) >= 1
    assert (nine.status, nine.answer) == ("refused", None)

    # one patient fewer, and nothing in the report may tell the two hospitals apart
    hospital.rows["observations"][0]["VALUE"] = "5.0"
    eight = run(hospital, out="eight")
    without_clock = lambda result: {name: value for name, value in result.report.items() if name not in ("seconds", "finished")}
    assert without_clock(nine) == without_clock(eight)


def test_a_small_number_can_be_shown_on_the_screen_but_is_never_written(hospital, run):
    hospital.matching(3)
    hospital.near_misses()
    result = run(hospital, show_small=True)
    assert (result.status, result.answer) == ("refused", 3)
    assert json.loads((result.out / "report.json").read_text())["answer"] is None


def test_the_order_of_the_rows_does_not_matter(hospital, run):
    hospital.matching(11)
    hospital.near_misses()
    for rows in hospital.rows.values():
        random.Random(67).shuffle(rows)
    assert run(hospital).answer == 11


@pytest.mark.parametrize("change, answer", [
    ({"sex": "M"}, 11),
    ({"age_on_day_one": {"below": 30}}, 11),
    ({"age_on_day_one": {"at_least": 30, "below": 90}}, 13),
    ({"lab": {"code": "4548-4", "unit": "%", "above": 9, "when": "after day one"}}, 11),
    ({"lab": {"code": "4548-4", "unit": "%", "at_least": 7.1, "when": "after day one"}}, 24),
    ({"lab": {"code": "4548-4", "unit": "%", "below": 10, "when": "after day one"}}, 13),
])
def test_other_questions(hospital, run, change, answer):
    """13 older women with a result of 7.1, and 11 young men with a result of 10."""
    hospital.matching(13)
    for patient in hospital.matching(11, born="1990-01-01", sex="M"):
        next(row for row in hospital.rows["observations"] if row["PATIENT"] == patient)["VALUE"] = "10.0"
    result = run(hospital, OFFICIAL | change)
    assert result.problems == []
    assert result.answer == answer


def test_a_question_without_a_drug_or_a_lab(hospital, run):
    hospital.matching(12)
    hospital.near_misses()
    assert run(hospital, {"text": "How many have diabetes?", "diagnosis": "44054006"}).answer == 16

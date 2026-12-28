"""Is the number right?"""
import json
import random

import pytest

from hospital import OFFICIAL


def every_number(thing):
    """Every number anywhere inside a report."""
    if isinstance(thing, dict):
        return [n for value in thing.values() for n in every_number(value)]
    if isinstance(thing, list):
        return [n for value in thing for n in every_number(value)]
    return [thing] if isinstance(thing, (int, float)) and not isinstance(thing, bool) else []


def test_counts_only_the_patients_who_match(hospital, run):
    hospital.matching(12)
    hospital.near_misses()
    result = run(hospital)
    assert (result.status, result.answer) == ("released", 12)
    assert all(twin["right"] for twin in result.twins)


def test_ten_patients_are_enough(hospital, run):
    hospital.matching(10)
    assert run(hospital).answer == 10


def test_nine_patients_are_refused_even_though_the_twins_make_it_more(hospital, run):
    hospital.matching(9)
    hospital.near_misses()
    result = run(hospital)
    counted_twins = sum(twin["was_counted"] for twin in result.twins)
    assert counted_twins >= 1
    assert (result.status, result.answer) == ("refused", None)
    written = json.loads((result.out / "report.json").read_text())
    del written["seconds"]
    assert not {9, 9 + counted_twins} & set(every_number(written)), "the hidden number is somewhere in the report"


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
    ({"lab": {"code": "4548-4", "above": 9, "when": "after day one"}}, 11),
    ({"lab": {"code": "4548-4", "at_least": 7.1, "when": "after day one"}}, 24),
    ({"lab": {"code": "4548-4", "below": 10, "when": "after day one"}}, 13),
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

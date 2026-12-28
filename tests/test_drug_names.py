import pytest

from core.drugs import generic_name


@pytest.mark.parametrize("description, generic", [
    ("24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet", "metformin"),
    ("Metformin hydrochloride 500 MG / sitagliptin 50 MG Oral Tablet", "metformin + sitagliptin"),
    ("Acetaminophen 325 MG / oxyCODONE Hydrochloride 5 MG Oral Tablet", "acetaminophen + oxycodone"),
    ("Yaz 28 Day Pack", "drospirenone + ethinyl estradiol"),
    ("Vitamin B 12 5 MG/ML Injectable Solution", "cyanocobalamin"),
    ("sodium chloride 9 MG/ML Injection", "sodium chloride"),
    ("   ", None),
    (None, None),
])
def test_generic_name(description, generic):
    assert generic_name(description) == generic

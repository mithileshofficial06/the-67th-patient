"""What happens when the files are broken? Every bad row must be named, and no good row may be lost."""
import subprocess
import sys

import pytest

from hospital import OFFICIAL, ROOT, Hospital, sample


def check_books(result):
    """Every row that went in was either kept or set aside with a reason."""
    for file in result.files:
        aside = [row for row in result.rows if row["file"] == file["file"]]
        assert file["rows"] == file["kept"] + len(aside), file["file"]
        assert sum(file["set_aside"].values()) == len(aside), file["file"]


# one bad row at a time: the file, what is different about the row, and the reason that must be given
BAD_ROWS = [
    ("patients", {"Id": ""}, "patient ID is blank"),
    ("conditions", {"PATIENT": "nobody"}, "unknown patient"),
    ("conditions", {"PATIENT": ""}, "unknown patient"),
    ("conditions", {"CODE": "diabetes!"}, "code is missing or not valid"),
    ("medications", {"PATIENT": "nobody"}, "unknown patient"),
    ("medications", {"START": ""}, "date is missing or impossible"),
    ("medications", {"START": "2012-13-45T00:00:00Z"}, "date is missing or impossible"),
    ("medications", {"START": "05/06/2012"}, "date is missing or impossible"),
    ("medications", {"START": "1901-01-01T00:00:00Z"}, "date is before birth"),
    ("medications", {"DESCRIPTION": ""}, "drug name is missing"),
    ("observations", {"DATE": "2013-02-30T00:00:00Z"}, "date is missing or impossible"),
    ("observations", {"DATE": "2999-01-01T00:00:00Z"}, "date is missing or impossible"),
    ("observations", {"VALUE": ""}, "result is blank"),
    ("observations", {"VALUE": "high"}, "result is not a number"),
    ("observations", {"VALUE": "NaN"}, "result is blank"),
    ("observations", {"VALUE": "inf"}, "result is not a number"),
    ("observations", {"VALUE": "-7"}, "result is impossible"),
    ("observations", {"VALUE": "700"}, "result is impossible"),
    ("observations", {"UNITS": "mg/dL"}, "unit is wrong for this test"),
    ("observations", {"UNITS": ""}, "unit is wrong for this test"),
    ("observations", {"CODE": ""}, "code is missing or not valid"),
]


@pytest.mark.parametrize("file, change, reason", BAD_ROWS)
def test_a_bad_row_is_set_aside_with_its_reason(hospital, run, file, change, reason):
    hospital.matching(12)
    hospital.rows[file].insert(5, hospital.rows[file][5] | change)      # line 7: the header is line 1
    result = run(hospital)
    assert result.rows == [{"file": f"{file}.csv", "line": "7", "reason": reason}]
    assert result.answer == 12
    check_books(result)


@pytest.mark.parametrize("line", [
    "too,few,values",
    ",".join(["too many values"] * 40),
    '2013-05-01T11:00:00Z,x,x,4548-4,"a quote that never closes,7.1,%,numeric',
    '2013-05-01T11:00:00Z,x,x,4548-4,"text" after the quote,7.1,%,numeric',
    '2013-05-01T11:00:00Z,x,x,4548-4,Caf\udce9 in the wrong alphabet,7.1,%,numeric',      # one byte that is not UTF-8
    "2013-05-01T11:00:00Z,x,x,4548-4,a hidden\0character,7.1,%,numeric",
])
def test_a_row_that_cannot_be_read_does_not_harm_its_neighbours(hospital, run, line):
    hospital.matching(12)
    good = hospital.lines("observations")[1:]
    hospital.rows["observations"] = []
    result = run(hospital, extra={"observations": [*good[:6], line, *good[6:]]})
    assert result.rows == [{"file": "observations.csv", "line": "8", "reason": "row cannot be read"}]
    assert result.answer == 12
    check_books(result)


def test_two_stray_quotes_do_not_join_the_rows_between_them(hospital, run):
    hospital.matching(12)
    broken = hospital.lines("conditions")[1:]
    broken[2] = broken[2].replace("Diabetes", '"Diabetes')
    broken[6] = broken[6].replace("Diabetes", '"Diabetes')
    hospital.rows["conditions"] = []
    result = run(hospital, extra={"conditions": broken})
    assert [row["line"] for row in result.rows] == ["4", "8"]
    assert result.answer == 10


def test_a_value_may_run_over_several_lines(hospital, run):
    hospital.matching(11)
    hospital.test(hospital.patient(), code="8251-1", name="Note", value='First line,\nsecond "line"\n\nlast line', unit="", kind="text")
    hospital.matching(1)
    result = run(hospital)
    assert (result.answer, result.rows) == (12, [])
    check_books(result)


@pytest.mark.parametrize("writing", [
    {"line_end": "\r\n"},
    {"start": b"\xef\xbb\xbf"},
    {"extra": {"observations": ["", "", ""], "patients": [""]}},
], ids=["Windows line endings", "byte order mark", "blank lines at the end"])
def test_ways_that_other_programs_save_a_csv(hospital, run, writing):
    hospital.matching(12)
    hospital.near_misses()
    result = run(hospital, **writing)
    assert (result.answer, result.rows) == (12, [])


def test_repeated_rows_are_counted_once(hospital, run):
    hospital.matching(12)
    for rows in hospital.rows.values():
        rows.append(rows[3])
    result = run(hospital)
    assert {row["reason"] for row in result.rows} == {"repeated row"} and len(result.rows) == 4
    assert result.answer == 12


def test_two_patients_with_the_same_id(hospital, run):
    hospital.matching(12)
    hospital.rows["patients"].append(hospital.rows["patients"][0] | {"FIRST": "Somebody", "LAST": "Else"})
    result = run(hospital)
    assert result.rows == [{"file": "patients.csv", "line": "14", "reason": "patient ID is used twice"}]
    assert result.answer == 12


def test_hba1c_in_the_other_unit_is_converted(hospital, run):
    """39 mmol/mol is 5.72 percent and counts. 38 mmol/mol is 5.63 percent and does not."""
    for value in ["39"] * 10 + ["38"] * 10:
        patient = hospital.patient()
        hospital.diagnose(patient), hospital.prescribe(patient), hospital.test(patient, value=value, unit="mmol/mol")
    result = run(hospital)
    assert result.answer == 10
    assert result.changed["lab results converted to the test's unit, or relabelled"] == 20


def test_blank_and_useless_values_are_counted(hospital, run):
    """These rows are kept. The report says how many there were, and what we took them to mean."""
    hospital.matching(12)                                                          # no stop date: 12 prescriptions
    kept = hospital.patient(born="", died="2011-02-30")                            # no birth date, and an impossible death date
    hospital.prescribe(kept, stop="2012-04-30")                                    # stops the day before it starts
    hospital.prescribe(kept, day="2012-06-01", stop="2012-06-31")                  # stops on 31 June
    hospital.diagnose(kept, day="2009-02-30")
    hospital.test(kept, code="72166-2", name="Smoking", value="Never", unit="", kind="text")
    hospital.test(kept, code="QOLS", name="QOLS", value="1.0", unit="")
    hospital.rows["observations"][-1]["ENCOUNTER"] = ""
    result = run(hospital)
    assert (result.answer, result.rows) == (12, [])
    assert {rule: rows for rule, rows in result.changed.items() if rows} == {
        "times shortened to the calendar day": 28,
        "drug descriptions turned into generic names": 14,
        "stop dates cleared, because they are impossible or before the start": 2,
        "death dates cleared, because they are impossible or before birth": 1,
        "diagnoses kept without a usable date": 1,
        "rare text removed, because fewer than 10 patients share it": 3,
    }
    assert {rule: rows for rule, rows in result.noted.items() if rows} == {
        "patients without a usable birth date, who never match an age rule": 1,
        "prescriptions with a blank stop date, read as still taking it": 12,
        "text results with a blank unit, because words need none": 1,
        "number results with a blank unit, from tests that have none": 1,
        "rows with a blank visit, kept without one": 1,
    }


def test_the_command_prints_the_reasons_the_rules_and_the_answer(tmp_path):
    hospital, broken = sample()
    done = command(hospital.write(tmp_path / "data", extra=broken), "--out", str(tmp_path / "out"))
    assert done.returncode == 0
    for text in ("1 unit is wrong for this test", "2 date is missing or impossible", "45  drug descriptions turned into generic names",
                 "46 of 46", "ANSWER: 40 patients"):
        assert text in done.stdout


def test_the_sample_with_all_mistakes_at_once(run):
    hospital, broken = sample()
    result = run(hospital, extra=broken)
    assert result.answer == 40
    assert len(result.rows) == 12 and len({row["reason"] for row in result.rows}) == 10
    check_books(result)


def test_an_empty_hospital_has_nothing_to_show(run):
    result = run(Hospital())
    assert (result.status, result.answer, result.problems) == ("refused", None, [])


def test_a_new_run_never_leaves_an_old_answer_behind(hospital, run):
    hospital.matching(12)
    folder = run(hospital).folder
    (folder / "patients.csv").unlink()
    out = folder.parent / "out"
    assert (out / "store.duckdb").exists()
    done = command(folder, "--out", str(out))
    assert done.returncode != 0
    assert list(out.iterdir()) == []


def command(folder, *more):
    return subprocess.run([sys.executable, str(ROOT / "run.py"), str(folder), *more], capture_output=True, text=True, encoding="utf-8")


def remove_file(folder):
    (folder / "medications.csv").unlink()


def rename_column(folder):
    path = folder / "observations.csv"
    path.write_text(path.read_text().replace("UNITS", "UNIT_NAME", 1))


def repeat_column(folder):
    path = folder / "conditions.csv"
    path.write_text(path.read_text().replace("STOP", "start", 1))


@pytest.mark.parametrize("damage, message", [
    (remove_file, "medications.csv is not in"),
    (rename_column, "observations.csv has no column called UNITS"),
    (repeat_column, "conditions.csv has two columns with the same name"),
])
def test_a_broken_folder_gets_a_clear_message(hospital, tmp_path, damage, message):
    hospital.matching(3)
    folder = hospital.write(tmp_path / "data")
    damage(folder)
    done = command(folder, "--out", str(tmp_path / "out"))
    assert done.returncode != 0 and message in done.stderr and "Traceback" not in done.stderr


@pytest.mark.parametrize("text, message", [
    ("not json", "cannot be read"),
    ('{"diagnosis": "44054006"}', 'needs a "text"'),
    ('{"text": "x"}', "the question has no rules"),
    ('{"text": "x", "diagnoses": "44054006"}', "something we do not know: diagnoses"),
    ('{"text": "x", "first_drug": "metformin", "age_on_day_one": {"atleast": 18}}', "something we do not know: atleast"),
    ('{"text": "x", "age_on_day_one": {"at_least": 18}}', "needs first_drug"),
    ('{"text": "x", "first_drug": "metformin", "age_on_day_one": {"at_least": 18.5}}', "whole number from 2 to 90"),
    ('{"text": "x", "diagnosis": "1; DROP TABLE people"}', "is not a valid code"),
    ('{"text": "x", "first_drug": "x\' OR 1=1"}', "is not a valid drug name"),
    ('{"text": "x", "lab": {"code": "4548-4", "above": "NaN"}}', "is not a number we can use"),
    ('{"text": "x", "lab": {"code": "4548-4", "above": 5, "below": 9}}', "exactly one of"),
    ('{"text": "x", "lab": {"code": "4548-4", "above": 5, "when": "after day one"}}', "needs first_drug"),
    ('{"text": "x", "lab": {"code": "4548-4", "above": 5}}', "lab needs a unit"),
    ('{"text": "x", "lab": {"code": "4548-4", "unit": "%", "above": 80}}', "goes from 2 to 25"),
    ('{"text": "x", "lab": {"code": "4548-4", "unit": "mg/dL", "above": 5}}', "but this folder gives 4548-4 in %"),
])
def test_an_unclear_question_gets_a_clear_message(hospital, tmp_path, text, message):
    hospital.matching(3)
    folder = hospital.write(tmp_path / "data")
    (tmp_path / "question.json").write_text(text)
    done = command(folder, "--question", str(tmp_path / "question.json"), "--out", str(tmp_path / "out"))
    assert done.returncode != 0 and message in done.stderr and "Traceback" not in done.stderr

"""Try the pipeline on other folders with the same layout and different patients.

Picks patients from a folder at random, gives them new IDs and writes them to a folder of their own. The last folder has all
of them. Each time the official question is answered twice: by the pipeline, and by plain Python that shares no code with it.

    python tests/other_folders.py path/to/folder
"""
import csv
import random
import sys
import tempfile
import uuid
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from core import pipeline
from core.question import read_question

SIZES = [30, 60, 120, 300, 500, 800, 1200, 1700, 2300, 3000]


def read(folder):
    files = {}
    for name in pipeline.FILES:
        with open(folder / f"{name}.csv", newline="", encoding="utf-8-sig") as file:
            files[name] = list(csv.DictReader(file))
    return files


def pick(files, how_many, chance):
    """Some of the patients with all of their rows, under new IDs."""
    everyone = [row["Id"] for row in files["patients"]]
    new = {old: str(uuid.UUID(int=chance.getrandbits(128))) for old in chance.sample(everyone, how_many)}
    column = {name: "Id" if name == "patients" else "PATIENT" for name in files}
    return {name: [row | {column[name]: new[row[column[name]]]} for row in rows if row[column[name]] in new] for name, rows in files.items()}


def write(files, folder):
    for name, rows in files.items():
        with open(folder / f"{name}.csv", "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


def count(files):
    """The official question, word by word. Dates are compared as they are written: 2013-05-01 comes after 2012-12-31."""
    born = {row["Id"]: row["BIRTHDATE"] for row in files["patients"]}
    diabetes = {row["PATIENT"] for row in files["conditions"] if row["CODE"] == "44054006"}
    day_one = {}
    for row in files["medications"]:
        if "metformin" in row["DESCRIPTION"].lower():
            day_one[row["PATIENT"]] = min(row["START"][:10], day_one.get(row["PATIENT"], "9999"))
    high = {row["PATIENT"] for row in files["observations"] if row["CODE"] == "4548-4" and row["PATIENT"] in day_one
            and row["DATE"][:10] > day_one[row["PATIENT"]] and float(row["VALUE"]) > 5.7}
    turned_18 = lambda patient: f"{int(born[patient][:4]) + 18}{born[patient][4:]}"
    return sum(day_one[patient] >= turned_18(patient) for patient in high & diabetes)


def main(folder):
    files, question, chance = read(folder), read_question(ROOT / "question.json"), random.Random(67)
    everyone, agree = len(files["patients"]), 0
    sizes = [size for size in SIZES if size < everyone] + [everyone]
    for size in sizes:
        with tempfile.TemporaryDirectory(prefix="patient67-") as temp:
            part = pick(files, size, chance)
            write(part, Path(temp))
            report = pipeline.run(Path(temp), Path(temp) / "out", question, b"only for this test", show_small=True)
        expected = count(part)
        agree += report["answer"] == expected
        twins = f"{sum(twin['right'] for twin in report['twins'])} of {len(report['twins'])} twins right"
        print(f"{len(part['patients']):>6,} patients: the pipeline counts {report['answer']}, plain Python counts {expected}, {twins}", flush=True)
    print(f"\n{agree} of {len(sizes)} folders agree")
    return agree == len(sizes)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Which folder? For example: python tests/other_folders.py path/to/folder")
    sys.exit(0 if main(Path(sys.argv[1])) else 1)

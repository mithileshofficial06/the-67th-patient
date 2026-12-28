"""A small made-up hospital, so every test knows the right answer before it runs. Nobody in it is real."""
import csv
import io
import json
import uuid
from pathlib import Path

ROOT = Path(__file__).parent.parent
OFFICIAL = json.loads((ROOT / "question.json").read_text(encoding="utf-8"))
METFORMIN = "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet"
HEADERS = {
    "patients": "Id,BIRTHDATE,DEATHDATE,SSN,DRIVERS,PASSPORT,PREFIX,FIRST,LAST,SUFFIX,MAIDEN,MARITAL,RACE,ETHNICITY,GENDER,"
                "BIRTHPLACE,ADDRESS,CITY,STATE,COUNTY,ZIP,LAT,LON,HEALTHCARE_EXPENSES,HEALTHCARE_COVERAGE",
    "conditions": "START,STOP,PATIENT,ENCOUNTER,CODE,DESCRIPTION",
    "medications": "START,STOP,PATIENT,PAYER,ENCOUNTER,CODE,DESCRIPTION,BASE_COST,PAYER_COVERAGE,DISPENSES,TOTALCOST,"
                   "REASONCODE,REASONDESCRIPTION",
    "observations": "DATE,PATIENT,ENCOUNTER,CODE,DESCRIPTION,VALUE,UNITS,TYPE",
}


class Hospital:
    def __init__(self):
        self.rows = {name: [] for name in HEADERS}

    def add(self, file, **values):
        """Add one row. Columns that are not given stay blank."""
        self.rows[file].append(values)

    def patient(self, born="1960-03-02", sex="F", died=""):
        """Add a patient with nothing wrong with them, and return their ID."""
        n = len(self.rows["patients"]) + 1
        patient = str(uuid.UUID(int=0xAB << 120 | n))
        self.add("patients", Id=patient, BIRTHDATE=born, DEATHDATE=died, SSN=f"999-01-{n:04}", DRIVERS=f"S7700{n:04}",
                 PASSPORT=f"X7700{n:04}X", FIRST=f"Testfirst{n}", LAST=f"Testlast{n}", MAIDEN=f"Testmaiden{n}", GENDER=sex,
                 ADDRESS=f"{n} Test Street Unit {n}")
        return patient

    def diagnose(self, patient, day="2009-01-01", code="44054006", name="Diabetes"):
        self.add("conditions", START=day, PATIENT=patient, ENCOUNTER=self.visit(patient, day), CODE=code, DESCRIPTION=name)

    def prescribe(self, patient, day="2012-05-01", drug=METFORMIN, stop=""):
        self.add("medications", START=f"{day}T09:30:00Z", STOP=stop and f"{stop}T09:30:00Z", PATIENT=patient,
                 ENCOUNTER=self.visit(patient, day), CODE="860975", DESCRIPTION=drug)

    def test(self, patient, day="2013-05-01", value="7.1", unit="%", code="4548-4", name="Hemoglobin A1c", kind="numeric"):
        self.add("observations", DATE=f"{day}T11:00:00Z", PATIENT=patient, ENCOUNTER=self.visit(patient, day), CODE=code,
                 DESCRIPTION=name, VALUE=value, UNITS=unit, TYPE=kind)

    def visit(self, patient, day):
        return str(uuid.uuid5(uuid.NAMESPACE_OID, patient + day))

    def matching(self, how_many, **details):
        """Add patients who match the official question."""
        found = []
        for _ in range(how_many):
            patient = self.patient(**details)
            self.diagnose(patient)
            self.prescribe(patient)
            self.test(patient)
            found.append(patient)
        return found

    def near_misses(self):
        """Add five patients who each fail one rule of the official question, by as little as possible."""
        young = self.patient(born="1994-05-02")         # 17 on the first day of metformin, 18 the day after
        self.diagnose(young), self.prescribe(young), self.test(young)
        healthy = self.patient()                        # prediabetes, not diabetes
        self.diagnose(healthy, code="15777000", name="Prediabetes"), self.prescribe(healthy), self.test(healthy)
        edge = self.patient()                           # exactly 5.7
        self.diagnose(edge), self.prescribe(edge), self.test(edge, value="5.7")
        same_day = self.patient()                       # tested on the day of the first tablet
        self.diagnose(same_day), self.prescribe(same_day), self.test(same_day, day="2012-05-01")
        other_drug = self.patient()                     # never took metformin
        self.diagnose(other_drug), self.prescribe(other_drug, drug="Aspirin 81 MG Oral Tablet"), self.test(other_drug)

    def lines(self, file):
        """The file as CSV lines, header first."""
        columns, text = HEADERS[file].split(","), io.StringIO()
        writer = csv.DictWriter(text, columns, restval="", lineterminator="\n")
        writer.writeheader()
        writer.writerows(self.rows[file])
        return text.getvalue().splitlines()

    def write(self, folder, extra=None, line_end="\n", start=b""):
        """Write the four files. "extra" adds raw lines to the end of a file, however broken they are."""
        folder.mkdir(parents=True, exist_ok=True)
        for file in HEADERS:
            lines = self.lines(file) + (extra or {}).get(file, [])
            text = "".join(line + line_end for line in lines)
            (folder / f"{file}.csv").write_bytes(start + text.encode("utf-8", "surrogateescape"))
        return folder

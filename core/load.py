"""Step 1. Read the four CSV files into a private work database.

Each file is copied to a temporary folder first. The copy gives every row its line number
and slips the hidden twins in between the real rows. The original folder is never changed.
"""
import csv
import os

NEEDED = {
    "patients": ["Id", "BIRTHDATE", "DEATHDATE", "SSN", "DRIVERS", "PASSPORT", "FIRST", "LAST",
                 "MAIDEN", "RACE", "GENDER", "ADDRESS"],
    "conditions": ["START", "PATIENT", "ENCOUNTER", "CODE", "DESCRIPTION"],
    "medications": ["START", "STOP", "PATIENT", "ENCOUNTER", "CODE", "DESCRIPTION"],
    "observations": ["DATE", "PATIENT", "ENCOUNTER", "CODE", "DESCRIPTION", "VALUE", "UNITS", "TYPE"],
}


class FolderError(Exception):
    """The data folder is missing something the pipeline needs."""


def read_header(path):
    with open(path, encoding="utf-8-sig", newline="") as file:
        return next(csv.reader(file), [])


def check_folder(folder):
    """Stop early, with a clear message, if a file or a column is missing."""
    headers = {}
    for name, needed in NEEDED.items():
        path = folder / f"{name}.csv"
        if not path.is_file():
            raise FolderError(f"{name}.csv is not in {folder}")
        headers[name] = read_header(path)
        missing = [column for column in needed if column not in headers[name]]
        if missing:
            raise FolderError(f"{name}.csv has no column called {', '.join(missing)}")
    return headers


def as_csv_line(values):
    return ",".join('"' + str(v).replace('"', '""') + '"' if v != "" else "" for v in values).encode() + b"\n"


def copy_with_twins(source_path, target_path, twin_rows):
    """Copy one CSV, numbering its rows and spreading the twins' rows through it. Returns the number of real rows."""
    twin_lines = [b"0," + as_csv_line(row) for row in twin_rows]
    rows = 0
    inside_quotes = False
    with open(source_path, "rb") as source, open(target_path, "wb") as target:
        header = source.readline().removeprefix(b"\xef\xbb\xbf")
        target.write(b"line," + header)
        average = max(1, len(header))
        gap = max(1, os.path.getsize(source_path) // average // (len(twin_lines) + 1))
        for number, line in enumerate(source, start=2):
            if inside_quotes:                      # a quoted value can run over several lines
                target.write(line)
            else:
                target.write(b"%d,%b" % (number, line))
                rows += 1
            if line.count(b'"') % 2:
                inside_quotes = not inside_quotes
            if not line.endswith(b"\n"):
                target.write(b"\n")
            # always keep the last twin back, so the end of the file is tested too
            if len(twin_lines) > 1 and number % gap == 0 and not inside_quotes:
                target.write(twin_lines.pop(0))
        for line in twin_lines:
            target.write(line)
    return rows


def load(db, folder, temp, twin_rows):
    """Load the four files as plain text. Returns the number of real rows in each file."""
    headers = check_folder(folder)
    rows = {}
    for name, header in headers.items():
        copy = temp / f"{name}.csv"
        rows[name] = copy_with_twins(folder / f"{name}.csv", copy, twin_rows[name])
        columns = ", ".join(f"'{c}': 'VARCHAR'" for c in header)
        db.execute(f"""
            CREATE OR REPLACE TABLE raw_{name} AS
            SELECT * FROM read_csv('{copy.as_posix()}', auto_detect = false, header = true,
                delim = ',', quote = '"', escape = '"', columns = {{'line': 'BIGINT', {columns}}},
                ignore_errors = true, store_rejects = true,
                rejects_table = 'broken_{name}', rejects_scan = 'scan_{name}')""")
        copy.unlink()
    return rows

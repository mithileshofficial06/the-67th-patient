"""Step 1. Read the four CSV files into a private work database.

Each file is copied to a temporary folder first. The copy gives every row its line number, leaves out rows that
cannot be read, and slips the hidden twins in between the real rows. The original folder is never changed.
"""
import csv
import io
import os
from collections import deque

NEEDED = {
    "patients": ["Id", "BIRTHDATE", "DEATHDATE", "SSN", "DRIVERS", "PASSPORT", "FIRST", "LAST",
                 "MAIDEN", "GENDER", "ADDRESS"],
    "conditions": ["START", "PATIENT", "ENCOUNTER", "CODE", "DESCRIPTION"],
    "medications": ["START", "STOP", "PATIENT", "ENCOUNTER", "CODE", "DESCRIPTION"],
    "observations": ["DATE", "PATIENT", "ENCOUNTER", "CODE", "DESCRIPTION", "VALUE", "UNITS", "TYPE"],
}
BYTE_ORDER_MARK = b"\xef\xbb\xbf"      # some programs put this in front of a text file
MOST_LINES = 200                       # a quoted value may run over this many lines
MOST_BYTES = 1_000_000                 # a longer row is not a real row


class FolderError(Exception):
    """The data folder is missing something the pipeline needs."""


def sql_text(value):
    """Quote a value so it is safe inside SQL."""
    return "'" + str(value).replace("'", "''") + "'"


def insert(db, table, rows):
    """Fill a small table. The values are written into the SQL, which is far quicker than passing them one by one."""
    if rows:
        db.execute(f"INSERT INTO {table} VALUES " + ", ".join(
            "(" + ", ".join(sql_text(v) if isinstance(v, str) else "NULL" if v is None else repr(v) for v in row) + ")" for row in rows))


def read_header(path):
    with open(path, "rb") as file:
        first = file.readline().removeprefix(BYTE_ORDER_MARK).decode("utf-8", "replace")
    return next(csv.reader([first]), [])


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
        if len({column.lower() for column in ["line", *headers[name]]}) <= len(headers[name]):      # we add "line" ourselves
            raise FolderError(f"{name}.csv has two columns with the same name, or one called 'line'")
    return headers


def as_csv_line(values):
    return ",".join('"' + str(v).replace('"', '""') + '"' if v != "" else "" for v in values).encode() + b"\n"


def is_text(line):
    try:
        return b"\0" not in line and (line.isascii() or bool(line.decode()))
    except UnicodeDecodeError:
        return False


def split_row(text, columns):
    """The values in one row, or None if a quote is not closed or the number of values is wrong."""
    if not is_text(text):
        return None
    try:
        rows = list(csv.reader(io.StringIO(text.decode(), newline=""), strict=True))
    except csv.Error:
        return None
    return rows[0] if len(rows) == 1 and len(rows[0]) == columns else None


def rows_in(source, columns):
    """Yield (line number, row) for every row after the header. The row is None if it cannot be read.

    A quoted value may run over several lines. A quote that is never closed spoils only the line it is on.
    An ordinary CSV reader would swallow every row after it.
    """
    given_back, number = deque(), 1

    def next_line():
        return given_back.popleft() if given_back else next(source, None)

    while (line := next_line()) is not None:
        number += 1
        line = line.rstrip(b"\r\n")
        if not line:                    # a blank line is not a row
            continue
        if b'"' not in line:            # nearly every row, so this check has to be quick
            good = line.count(b",") == columns - 1 and is_text(line) and len(line) < MOST_BYTES
            yield number, line + b"\n" if good else None
            continue
        values, taken = split_row(line, columns), []
        if values is None:
            quotes = line.count(b'"')
            while quotes % 2 and len(taken) < MOST_LINES and (more := next_line()) is not None:
                taken.append(more)
                quotes += more.count(b'"')
            values = split_row(b"\n".join([line, *(more.rstrip(b"\r\n") for more in taken)]), columns)
            if values is None:
                given_back.extendleft(reversed(taken))
                taken = []
        yield number, None if values is None or len(line) >= MOST_BYTES else as_csv_line(values)
        number += len(taken)


def read_rows(path):
    """Every row that can be read, as a dictionary."""
    header = read_header(path)
    with open(path, "rb") as source:
        source.readline()
        yield from csv.DictReader((row.decode() for _, row in rows_in(source, len(header)) if row), fieldnames=header)


def copy_with_twins(source_path, target_path, header, twin_rows):
    """Copy one CSV and spread the twins' rows through it. Returns the number of real rows and the unreadable lines."""
    # real rows have their line number in the file. The twins are not in the file, so theirs are below zero.
    twin_lines = [b"%d,%b" % (n - len(twin_rows), as_csv_line(row)) for n, row in enumerate(twin_rows)]
    rows, unreadable = 0, []
    with open(source_path, "rb") as source, open(target_path, "wb") as target:
        average = max(1, len(source.readline()))
        gap = max(1, os.path.getsize(source_path) // average // (len(twin_lines) + 1))
        target.write(as_csv_line(["line", *header]))
        for number, row in rows_in(source, len(header)):
            rows += 1
            if row is None:
                unreadable.append(number)
            else:
                target.write(b"%d,%b" % (number, row))
            # always keep the last twin back, so the end of the file is tested too
            if len(twin_lines) > 1 and rows % gap == 0:
                target.write(twin_lines.pop(0))
        target.writelines(twin_lines)
    return rows, unreadable


def load(db, folder, temp, twin_rows):
    """Load the four files as plain text. Returns the number of real rows in each file."""
    headers = check_folder(folder)
    db.execute("CREATE TABLE unreadable (file VARCHAR, line BIGINT)")
    rows = {}
    for name, header in headers.items():
        copy = temp / f"{name}.csv"
        rows[name], unreadable = copy_with_twins(folder / f"{name}.csv", copy, header, twin_rows[name])
        insert(db, "unreadable", [(f"{name}.csv", line) for line in unreadable])
        columns = ", ".join(f"{sql_text(column)}: 'VARCHAR'" for column in header)
        db.execute(f"""
            CREATE TABLE raw_{name} AS
            SELECT * FROM read_csv({sql_text(copy.as_posix())}, auto_detect = false, header = true,
                delim = ',', quote = '"', escape = '"', columns = {{'line': 'BIGINT', {columns}}})""")
        copy.unlink()
    return rows

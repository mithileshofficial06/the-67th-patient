import csv
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))

from core import pipeline
from hospital import OFFICIAL, Hospital

KEY = b"a key that is only used in tests"


@pytest.fixture
def hospital():
    return Hospital()


@pytest.fixture
def run(tmp_path):
    """Write a hospital to a folder and run the whole pipeline on it."""
    def run(hospital, q=OFFICIAL, key=KEY, out="out", show_small=False, **writing):
        folder = hospital.write(tmp_path / "data", **writing)
        report = pipeline.run(folder, tmp_path / out, q, key, show_small)
        aside = tmp_path / out / "set_aside.csv"
        rows = list(csv.DictReader(open(aside, encoding="utf-8"))) if aside.exists() else []
        return SimpleNamespace(**report, report=report, rows=rows, folder=folder, out=tmp_path / out)
    return run

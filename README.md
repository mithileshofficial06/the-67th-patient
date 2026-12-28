# The 67th Patient

A clinical data pipeline that tests itself on every run.

66 patients match the official question. If a 67th shows up, the answer is blocked.

Before it cleans anything, the program hides made-up patients in the data. It knows the right answer for each one. If even one of them comes out wrong at the end, no answer is shown.

The name comes from the official data, where 66 patients match. Nothing in the code depends on that number.

## Run it

You need Python 3.10 or newer.

```
pip install -r requirements.txt
python run.py path/to/folder
```

The folder holds `patients.csv`, `conditions.csv`, `medications.csv` and `observations.csv`. The data is not part of this repo.

This README is a first version. The project is still being built.

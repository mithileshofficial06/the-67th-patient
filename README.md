# The 67th Patient

A clinical data pipeline that hides made-up patients in every run, and shows no answer if one of them comes out wrong.

On the official data, 66 patients match the research question. We broke the pipeline on purpose in 23 ways, and **14 of the broken versions still printed 66**. A right number does not prove that the code is right.

So before anything is cleaned, the program slips its own patients in between the real ones. We call them twins. Two twins are the same except for one detail: one turns 18 on the day she starts metformin, the other is one day younger. We know who must be counted because we made them. They go through every step a real patient goes through. If a single twin comes out wrong or goes missing, the answer is blocked.

The name comes from the official data: 66 patients match, and the 67th is whoever should not be there. Nothing in the code depends on either number.

## Run it

Python 3.10 or newer. Nothing else.

```
pip install -r requirements.txt
python run.py path/to/folder
```

The folder needs `patients.csv`, `conditions.csv`, `medications.csv` and `observations.csv`, laid out like the official files. The data is not in this repository. To try it without the data, `python tests/hospital.py sample` writes a small made-up hospital with a mistake of every common kind, and `python run.py sample` runs it.

| Command | What it does |
|---|---|
| `python run.py folder` | cleans, hides, tests itself and answers `question.json` |
| `python run.py folder --serve` | the same, then opens the page and the query API on this computer |
| `python run.py folder --break age` | plants one bug and shows who catches it |
| `python run.py folder --break all` | plants all 23, one at a time |
| `python run.py folder --question my.json` | answers another question |
| `python -m pytest` | runs the tests |

A run on the official data takes about half a minute on a laptop and writes four things to `out/`: `store.duckdb` (the clean private tables), `report.json` (what happened), `set_aside.csv` (every row that was not used, with its line number and the reason) and, after `--break all`, `bugs.json`.

## How it works

1. **Load** (`core/load.py`). Copies each file, gives every row its line number and slips in the twins. A row that cannot be read is reported. It never takes the rows after it down with it.
2. **Clean** (`core/clean.py`). One SQL statement per step. No row is deleted: a row that cannot be used gets a reason.
3. **Hide** (`core/private.py`). Made-up IDs, moved dates, no personal columns.
4. **Count** (`core/question.py`). Turns `question.json` into SQL.
5. **Check** (`core/pipeline.py`). Every twin must come out right. Every row that went in must come out, kept or set aside. No personal detail may be in the output. Only then is anything written.

`core/twins.py` makes the twins, `core/bugs.py` holds the planted bugs and `core/api.py` is the query API.

## The rules, and how many rows they touched

Counts are for the official data.

| Rule | Why | Rows |
|---|---|---|
| A date is the calendar day as written | Moving the times to a local time zone pushes evening tests into the next day, and that changes who counts | 1,850,370 |
| Every drug gets its generic name | 164 descriptions become 131 names. Brand names have their own list in `core/drugs.py` | 371,210 |
| Every lab test gets one unit | The rules are in `units.json`, each with its reason. Globulin labelled g/L held values of 2 to 4, which are g/dL | 27,443 |
| The second copy of a repeated row is set aside | Every column has to be the same | 1,249 |
| A stop date before the start date is cleared | The start is still true, so the row stays | 70 |
| A blank stop date means the patient is still taking the drug | Leaving these rows out would lose people who never stopped | 11,819 |
| A blank unit is right for a test that has none | "No unit" counts as a unit, so a stray one stands out | 0 |
| Rows dated after death are kept | They change no count here, so we report them and leave them | 2,222 |

Rows are also set aside for an unknown patient, an impossible or missing date, a date before birth, a missing drug name, a code that is not a code, a result that is blank, not a number, in the wrong unit or not possible, and a patient ID that is used twice. The official files have none of these. The tests have all of them.

How we read the question, as the brief asks: day one is the earliest start of any metformin prescription, alone or combined with another drug. The age is the age on that day. "After" means a later calendar day, so a test on day one does not count. Type 2 diabetes is SNOMED code 44054006, at any time.

## Privacy

- **One made-up ID** stands in for the name, the address and every ID number of a patient. Visits get their own. The IDs come from HMAC-SHA256 with a secret key that never leaves the computer and is not in this repository. The same patient gets the same ID in every run. Without the key nobody can work out the ID, not even with the real one in hand.
- **Dates** of one patient all move back by the same secret number of days, 1 to 365. The days between them stay right, so the answer is counted on the moved dates and does not change. Ages are worked out before the move, because moving first can turn an 18-year-old into a 17-year-old.
- **Personal columns are left behind**: names, addresses, ID numbers, birth dates, and also race, city and money. In the official file, `HEALTHCARE_EXPENSES` alone is different for every single patient.
- **Text shared by fewer than 10 patients is removed**, because anything can be typed into a note. Everyone over 90 is stored as 90.
- **The last check** searches the finished files for every name, address and ID number in the original data. One hit blocks the run.

## The query API

`python run.py folder --serve`, then open <http://localhost:8067>.

```
GET /api/count?diagnosis=44054006
GET /api/count?drug=metformin
GET /api/count?lab=4548-4&above=5.7
POST /api/question        a full question, written like question.json
```

It gives back a count and nothing else. Under 10 patients it refuses, and nine patients get the same words as none. Before a question is answered, it is asked in an empty hospital where only the twins live.

### How several questions together can still reveal one person

Every single answer covers at least 10 people. Two answers can still be subtracted.

1. How many patients with diabetes had an HbA1c above 8.9? Say the answer is 41.
2. How many had one above 9.0? Say 40.

Both answers are allowed, and together they say that exactly one patient's highest result is 9.0. Moving the limit step by step reads out that patient's value. Adding a rule, such as a second diagnosis, and watching whether the count drops by one shows whether that person has the illness. Somebody who already knows one fact about a neighbour can use this to learn the next one.

We tried this on our own API with the official data, and two allowed questions were enough to single out one patient. **The limit of 10 protects single answers. It does not protect a series of them.** In a real hospital we would remember what each researcher has asked and refuse a question whose group differs from an earlier one by fewer than 10 people, round the counts, and let only known researchers ask. This version does none of that.

## Bad input

| Try this | What happens |
|---|---|
| a file or column is missing | stops before loading and names it |
| a stray quote, a missing value, a wrong alphabet | that line is reported, the lines around it are safe |
| a test on 30 February, or in 2999 | set aside with the reason |
| a typo in the question, such as `"atleast": 18` | stops and names the word it does not know |
| `drug=x' OR '1'='1` | refused: not a valid drug name |

`tests/test_bad_files.py` has 21 kinds of bad rows and 6 kinds of rows that cannot be read. An old answer is always deleted before a new run starts.

## How we know the twins work

- **23 planted bugs**: all blocked, on the official data and for a second question that turns every rule around.
- **186 changes made by a script**: it swaps every operator, condition and function in the SQL and takes out every cleaning rule, one at a time. Every change that altered the answer was blocked. Four changes were missed. None of them altered the answer.
- **A second counter in plain Python**, with no SQL and none of our code: it agrees with the pipeline on 20 random questions about 400 messy patients.
- **No false alarms**: 15 other questions, from "HbA1c above 9" to "started insulin before 3", keep the twins quiet.

## Limits

- The twins test what their question uses. A mistake in a lab test nobody asks about can go unnoticed.
- They show that the code follows the rules we wrote down. They cannot show that the rules are the right ones.
- The clean tables are safer than the originals, not anonymous. Someone who knows several facts about a patient may still recognise the pattern. They should stay inside the hospital.
- The brand names and the unit rules cover the official data. A new brand or unit is reported, not guessed.

## What we left out

A chatbot, charts and logins, because none of them makes the count more right. Guarding against overlapping questions, because doing it halfway gives false comfort. Race and other personal columns, because no question here needs them.

## The idea

Health researchers send "mystery patients" into clinics to see what care is really like. Nobody there knows which patient is the test, so everybody gets the normal treatment. We do the same to our own code.

The AI log is in [AI_LOG.md](AI_LOG.md).

Data: Coherent Data Set, MITRE, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). It is synthetic, so nobody in it is real.

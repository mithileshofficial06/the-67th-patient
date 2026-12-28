# The 67th Patient

[![tests](https://github.com/mithileshofficial06/the-67th-patient/actions/workflows/tests.yml/badge.svg)](https://github.com/mithileshofficial06/the-67th-patient/actions/workflows/tests.yml)

A clinical data pipeline that hides made-up patients in every run, and shows no answer if one of them comes out wrong.

On the official data, 66 patients match the research question. We broke the pipeline on purpose in 23 ways, and **14 of the broken versions still printed 66**. A right number does not prove that the code is right.

So before anything is cleaned, the program slips its own patients in between the real ones. We call them twins. Two twins are the same except for one detail: one turns 18 on the day she starts metformin, the other is one day younger. We know who must be counted because we made them. They go through every step a real patient goes through. If a single twin comes out wrong or goes missing, the answer is blocked.

[![The page of the project: the question on top, the number 66 sewn into a green surgical drape, and a pink wristband with the number 67 coming in from the side](docs/page.jpg)](https://the-67th-patient.vercel.app)

**[Watch the film](https://youtu.be/PSTfiE5rlhY)** (2 minutes) or **[open the page](https://the-67th-patient.vercel.app)**, with nothing to install. The page shows a saved run on the official data. The data itself is not there, so its form knows saved answers only: one illness or one drug at a time.

The name comes from the official data: 66 patients match, and the 67th is whoever should not be there. Nothing in the code depends on either number.

## What the brief asks for, and where it is

| Asked for | Here |
|---|---|
| The research question | **66 patients.** A second count in plain Python, which shares no code with the pipeline, says the same |
| One command for any folder | `python run.py folder`. The question is in `question.json`. There is no patient ID and no answer in the pipeline |
| Every row that is not used, with the reason | `out/set_aside.csv`, and a summary on the screen |
| Cleaning rules, why, and how many rows | [The rules](#the-rules-and-how-many-rows-they-touched) |
| Made-up IDs, nothing personal in any output | [Privacy](#privacy) |
| Counts by diagnosis, lab value or drug, refused under 10 | [The query API](#the-query-api) |
| Several questions that together reveal one person | [What can happen, and what we would do](#how-several-questions-together-can-still-reveal-one-person) |
| Three bad inputs of our own | [More than 30](#bad-input), and 23 mistakes in our own code |
| Bonus: moving the dates | Done. The answer is counted on the moved dates and stays the same |
| Bonus: a feature of our own | The hidden twins, and [where the idea came from](#the-idea) |
| Demo | [The film](https://youtu.be/PSTfiE5rlhY), 2 minutes, and [the page](https://the-67th-patient.vercel.app) |
| Design, limits, what we left out, AI log | [One page](docs/one-page.pdf). More in [Limits](#limits), [What we left out](#what-we-left-out) and [AI_LOG.md](AI_LOG.md) |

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
| `python run.py folder --show-small` | for a small test folder: also shows a number under 10, on your screen and in no file |
| `python -m pytest` | runs the tests |

A run on the official data takes 20 to 60 seconds on a laptop, needs about 2 GB of memory and writes four things to `out/`: `store.duckdb` (the clean private tables), `report.json` (what happened), `set_aside.csv` (every row that was not used, with its line number and the reason) and, after `--break all`, `bugs.json`.

## The page

`--serve` opens it. It follows one made-up patient through all five steps, lets you plant any of the 23 mistakes and see who gives it away, shows 12 bad rows with the reason for each, and asks the query API your own question. The finished page is in `page/`, so you need no Node to see it.

The source is in `web/` (Next.js and TypeScript). Headings and answers are sewn stitch by stitch in the browser (`web/lib/thread.ts`). The wristbands, the needle, the press studs, the steel dish and the cloth are our own pictures, made by the scripts in `web/art/`. What the page shows when no server is running was saved from real runs by `web/data/save.py`.

## How it works

1. **Load** (`core/load.py`). Copies each file, gives every row its line number and slips in the twins. A row that cannot be read is reported. It never takes the rows after it down with it.
2. **Clean** (`core/clean.py`). One SQL statement per step. No row is deleted: a row that cannot be used gets a reason.
3. **Hide** (`core/private.py`). Made-up IDs, moved dates, no personal columns.
4. **Count** (`core/question.py`). Turns `question.json` into SQL.
5. **Check** (`core/pipeline.py`). Every twin must come out right. Every row that went in must come out, kept or set aside. No personal detail may be in the output. If one check fails, nothing stays in `out/` but a report that says why.

`core/twins.py` makes the twins, `core/bugs.py` holds the planted bugs and `core/api.py` is the query API.

## The rules, and how many rows they touched

Every run prints these counts. The ones here are for the official data.

| Rule | Why | Rows |
|---|---|---|
| A date is the calendar day as written | Moving the times to a local time zone pushes evening tests into the next day, and that can change who counts | 1,850,370 |
| Every drug gets its generic name | 164 descriptions become 131 names. Brand names have their own list in `core/drugs.py` | 371,210 |
| Every lab test gets one unit | The rules are in `units.json`, each with its reason. Globulin labelled g/L held values of 2 to 3.5, which are g/dL | 27,443 |
| The second copy of a repeated row is set aside | Every column has to be the same | 1,249 |
| A stop date before the start date is cleared | The start is still true, so the row stays | 70 |
| A blank stop date means the patient is still taking the drug | Leaving these rows out would lose people who never stopped | 11,819 |
| A text result needs no unit | "Never smoker" has none. A number without a unit is set aside, unless most results of that test have none | 53,370 |
| A blank visit stays blank | These are yearly quality-of-life scores, which belong to no visit | 69,531 |
| Text that fewer than 10 patients share is removed | See Privacy | 2,998 |
| Rows dated after death are kept | They change no count here, so we report them and leave them | 2,222 |

Some blanks need no rule. A patient without a death date is alive (2,000 patients). The stop date of a diagnosis and the reason for a prescription are not copied, because no question here uses them.

Rows are also set aside for an unknown patient, an impossible or missing date, a date before birth, a missing drug name, a code that is not a code, a result that is blank, not a number, in the wrong unit or not possible, and a patient ID that is used twice. The official files have none of these. The tests have all of them.

How we read the question, as the brief asks: day one is the earliest start of any metformin prescription, alone or combined with another drug. The age is the age on that day. "After" means a later calendar day, so a test on day one does not count. Type 2 diabetes is SNOMED code 44054006, at any time.

## Privacy

- **One made-up ID** stands in for the name, the address and every ID number of a patient. Visits get their own. The IDs come from HMAC-SHA256 with a secret key that never leaves the computer and is not in this repository. The same patient gets the same ID in every run. Without the key nobody can work out the ID, not even with the real one in hand.
- **Dates** of one patient all move back by the same secret number of days, 1 to 365. The days between them stay right, so the answer is counted on the moved dates and does not change. Ages are worked out before the move, because moving first can turn an 18-year-old into a 17-year-old.
- **Personal columns are left behind**: names, addresses, ID numbers, birth dates, and also race, city and money. In the official file, `HEALTHCARE_EXPENSES` alone is different for every single patient.
- **Text shared by fewer than 10 patients is removed**, because anything can be typed into a note. Everyone over 90 is stored as 90.
- **The last check** searches the finished files for the ID numbers, names and addresses in the original data. One hit blocks the run. It does not look for a name in the middle of a sentence. The rule above removes such sentences.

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

1. How many patients with diabetes had an HbA1c above 6.9? Say the answer is 41.
2. How many had one above 7.0? Say 40.

Both answers are allowed, and together they say that exactly one patient's highest result is 7.0. Moving the limit step by step reads out that patient's value. Adding a rule, such as a second diagnosis, and watching whether the count drops by one shows whether that person has the illness. Somebody who already knows one fact about a neighbour can use this to learn the next one.

We tried this on our own API with the official data, and two allowed questions were enough to single out one patient. **The limit of 10 protects single answers. It does not protect a series of them.** In a real hospital we would remember what each researcher has asked and refuse a question whose group differs from an earlier one by fewer than 10 people, round the counts, and let only known researchers ask. This version does none of that.

## Bad input

We broke our own pipeline with more than 30 kinds of bad input. These are the main ones.

| Try this | What happens |
|---|---|
| an HbA1c in mg/dL | set aside: unit is wrong for this test |
| a test on 30 February, or in 2999 | set aside: date is missing or impossible |
| a test for somebody who is not in `patients.csv` | set aside: unknown patient |
| a question that singles out a few people, such as `/api/count?lab=4548-4&above=9` | refused. Nine patients look the same as none |
| a stray quote, a missing value, a wrong alphabet | that line is set aside, the lines around it are safe |
| a file or column is missing | stops before loading and names it |
| a typo in the question, such as `"atleast": 18` | stops and names the word it does not know |
| `drug=x' OR '1'='1` | refused: not a valid drug name |

To see most of them at once, run the sample hospital (`python tests/hospital.py sample`, then `python run.py sample`). It has 40 patients who match and 12 rows with something wrong:

```
  patients.csv               46 rows          45 kept        1 set aside
                                                             1 patient ID is blank
  conditions.csv             46 rows          45 kept        1 set aside
                                                             1 code is missing or not valid
  medications.csv            46 rows          45 kept        1 set aside
                                                             1 date is before birth
  observations.csv           54 rows          45 kept        9 set aside
                                                             2 date is missing or impossible
                                                             2 row cannot be read
                                                             1 repeated row
                                                             1 result is impossible
                                                             1 result is not a number
                                                             1 unit is wrong for this test
                                                             1 unknown patient

  ...

  Hidden twins right   46 of 46
  Personal details     0 found in the output
  Time                 0.9 seconds

  ANSWER: 40 patients
```

`tests/test_bad_files.py` has 21 kinds of bad rows and 6 kinds of rows that cannot be read. An old answer is always deleted before a new run starts.

## How we know it works

- **Other folders**: `python tests/other_folders.py folder` picks 30 to 3,000 patients at random, gives them new IDs and counts them twice, with the pipeline and with plain Python. The two agree on ten such folders, and on all 3,539 patients under new IDs.
- **23 planted bugs**: all blocked on the official data. On a small test hospital they are all blocked too, also for a second question that turns every rule around.
- **185 changes made by a script**: it swaps every operator, condition and function in the SQL and takes out every cleaning rule, one at a time. 130 were blocked, 34 made no difference to any output, 17 were not valid SQL and 4 were missed. None of those 4 altered the answer.
- **20 random questions about 400 messy patients**: a second counter in plain Python, with no SQL and none of our code, gets the same numbers.
- **No false alarms**: 15 other questions, from "HbA1c above 9" to "started insulin before 3", keep the twins quiet.

## Limits

- The twins test what their question uses. A mistake in a lab test nobody asks about can go unnoticed.
- They show that the code follows the rules we wrote down. They cannot show that the rules are the right ones.
- The clean tables are safer than the originals, not anonymous. Someone who knows several facts about a patient may still recognise the pattern. They should stay inside the hospital.
- The brand names and the unit rules cover the official data. A result in a new unit is set aside and reported. A new brand name stays as it is, so a question about the drug inside misses it until the name is added to `core/drugs.py`.

## What we left out

A chatbot, charts and logins, because none of them makes the count more right. Guarding against overlapping questions, because doing it halfway gives false comfort. Race and other personal columns, because no question here needs them.

## The idea

Health researchers send "mystery patients" into clinics to see what care is really like. Nobody there knows which patient is the test, so everybody gets the normal treatment. We do the same to our own code.

The AI log is in [AI_LOG.md](AI_LOG.md).

Data: Coherent Data Set, MITRE, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). It is synthetic, so nobody in it is real.

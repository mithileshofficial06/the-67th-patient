# AI log

I used Claude (Opus) as a coding partner. It wrote most of the code, the tests, the page, the scripts that draw the pictures on it, and the texts. It also made the demo film: the table in it is animated, the page and the program runs are real, and the voice is a computer voice (Kokoro). The idea came out of our discussion: I asked for something no other team would have, Claude suggested hidden patients with known answers, a second AI (GPT) criticised it, and I decided to build it. The name is mine.

This is what the AI got wrong, and how it came out. All times are 28 December 2026, India time.

| Time | What the AI did | How it was found | What changed |
|---|---|---|---|
| morning | Its first two ideas, a guard against overlapping questions and an attack on our own output, sounded new | A look through public repositories showed that many teams already had them | Both dropped |
| morning | It said the clinical problem had the fewest teams | Counting public repositories: it had the most | The idea had to be different, not just well made |
| 11:44 | It wrote `least(age, 90)` to cap ages. In DuckDB that gives 90 for a blank age, so a patient without a birth date became an adult | The twin "birth date is blank", on the first full run. The number for the real patients was right, so nothing else would have shown it | A blank age stays blank |
| 12:12 | Its file reader let one stray quote swallow every row up to the next quote, and stopped at files with Windows line endings | Reading the code again as a hostile judge, then trying it | A new reader that checks every row on its own |
| 12:15 | It ignored rules it did not know, so the typo `"atleast": 18` quietly removed the age rule | The same review | Unknown words stop the run |
| 12:23 | A missing file ended in a crash instead of a message | A test | The folder is checked first |
| 12:26 | For a lab test without units, a single stray row decided the unit for everybody | A test with other questions | The unit of most rows wins, and "no unit" counts as one |
| 12:27 | The twins fitted the official question too well. When every rule was turned around, two planted bugs got past them | A test with the opposite question | Twins for "before" and "younger than" |
| 12:31 | It had picked the planted bugs itself, so catching them all proved little | A script changed the SQL in 186 small ways. The twins missed 11 | New twins, and a check of every twin's dates and ages. Today it is 185 changes, and four are still missed. None of them alters the answer |
| 13:06 | Its report said that no result had a blank unit. It had only looked at results that are numbers. The official file has 51,831 blank units, all on text results | Counting every blank in the raw files, after reading the brief once more | Every kind of blank is counted, and each run prints what every rule did |
| 13:08 | Its leak check would have blocked a hospital where one patient is called Brown and ten samples are brown | The same review | A word that ten patients share is not personal |
| 13:51 | Its rule that keeps the hospital data out of the repository, `data/`, also kept out the folder with the page's saved runs. Nobody else could have built the page | Checking the list of ignored files before a commit | The rule names the hospital folder only |
| 14:13 | Its first page talked to programmers: "An ordinary pipeline", "Asking the twins" | I asked whether an ordinary person would understand it, and had the weak points fixed | The question comes first, in plain words, and one made-up patient leads through every step |
| 17:05 | On a small test folder the program only said "refused", so nobody could have checked its number | Going through the brief point by point before the end | `--show-small` shows a number under 10 on the screen. No file ever holds it |

The pattern: the AI was fast, and when it was wrong, the result still looked right. That is the reason for this project.

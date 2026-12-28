# AI log

I used Claude (Opus) as a coding partner for most of the code, the tests, the page and the texts. I chose the problem, the idea and the name, decided what to leave out, and stopped it when it went ahead too early. A second AI was asked to criticise the idea before the build began.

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
| 12:31 | It had picked the planted bugs itself, so catching them all proved little | A script changed the SQL in 186 small ways. The twins missed 11 | New twins, and a check of every twin's dates and ages. Four small changes are still missed. None of them alters the answer |

What I take from it: the AI was fast and usually right, and when it was wrong the result still looked right. That is the reason for this project.

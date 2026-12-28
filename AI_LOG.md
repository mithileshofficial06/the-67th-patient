# AI log (raw notes, newest last)

- 28 Dec, morning. AI's first two ideas (guard against two overlapping queries, attack our own output) were rejected. A check of public repos showed many teams already had them.
- 28 Dec, morning. AI assumed the clinical problem had the fewest teams. Wrong: by public repos it had the most.
- 28 Dec, 11:44. First full run. AI wrote `least(age, 90)` to cap ages. In DuckDB, `least(blank, 90)` is 90, so a patient with no birth date became a 90-year-old adult and was counted. The hidden twin "birth date is blank" caught it and the answer was withheld. The count of real patients was not affected, so nothing else would have shown it. Fixed with a CASE that keeps a blank age blank.

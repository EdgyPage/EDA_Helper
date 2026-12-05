# Games-Howell's critical values and the odds ratio's interval

Type: task
Status: open
Blocked by: 13

## What to build

- **Games-Howell** (D09 Q3): each pair's p-value from `studentized_range.sf` evaluated once
  for all pairs as an array, its degrees of freedom rounded to a whole number and computed once
  per distinct value; past 1,000 degrees of freedom the infinite-df value (under 0.1% apart).
  Today `studentized_range.ppf` runs once per pair of levels, about 1,770 s at size (research
  08).
- **The odds ratio's interval** (D09 Q4): exact only when the table is small (any cell under
  10), else Woolf's log interval. The Report says which interval each claim uses; the guide
  entry says why.

## Files

- `eda_helper/suite_tests.py`, `eda_helper/effect_sizes.py`, `eda_helper/report_explore.py`
- `docs/guide/games-howell.md`, `docs/guide/odds-ratio.md`
- `tests/toolbox/test_suite_tests.py`, `test_effect_sizes.py`, `test_report_explore.py`

## Implements

D09 Q3, Q4, Q7.

## Done when

- Every Games-Howell p-value matches today's code to the third decimal, held by a test against
  a frozen copy of today's values.
- Woolf's interval is used only with every cell at 10 or more, and matches a worked value.
- Scaling tests (D09 Q7): Games-Howell doubling the rows and doubling the levels; the odds
  ratio doubling the rows; each at most 2.5 times as long.
- The Report's interval sentence and the two guide entries changed: the beginner reader reads
  them.
- The Definition of done; nothing that ships names a planning record.

## Comments

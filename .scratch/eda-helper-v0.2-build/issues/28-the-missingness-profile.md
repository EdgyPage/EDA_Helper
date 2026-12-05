# The missingness profile

Type: task
Status: open
Blocked by: 21, 24, 25

## What to build

D28 Q16:

- **In prepare:** beside the column table's missing counts, the 10 most common patterns of
  columns missing together, with row counts.
- **In explore, for each Predictor with 1% missing or more:** the Target's difference between
  rows where it is missing and rows where it isn't, with a Unit-resampled interval at the run's
  level: a mean difference for a number Target, a difference in rate for a yes/no Target. It
  goes in the Test ledger and counts in the run's multiple-testing family.
- **The sentence:** "Rows missing price are late 4.1 points more often (2.8 to 5.3)", worded as
  a finding about the data, never as cause.
- Little's MCAR test is out (none of the five libraries has it, and at a million rows it rejects
  every time); the guide entry says so.
- `missing_data.py` holds the profile's functions so `describe` (ticket 31) reuses them.

## Files

- `eda_helper/missing_data.py`, `eda_helper/steps_prepare.py`, `eda_helper/report_prepare.py`,
  `eda_helper/steps_explore.py`, `eda_helper/report_explore.py`
- `docs/guide/missingness-and-the-target.md` (new)
- `tests/toolbox/test_missing_data.py` (new), `test_steps_prepare.py`, `test_report_prepare.py`,
  `test_steps_explore.py`, `test_report_explore.py`

## Implements

D28 Q16; D46 Q2 (the profile `describe` shows).

## Done when

- On the example with planted missing values, prepare shows the patterns and explore the
  finding, in the ledger and the family; both Reports pass `report_checks`.
- Scaling: the patterns doubling the rows; the finding doubling the rows and doubling the
  Predictors; each at most 2.5 times as long; memory flat as Predictors double (one Predictor
  held at a time).
- The sentences and guide entry: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

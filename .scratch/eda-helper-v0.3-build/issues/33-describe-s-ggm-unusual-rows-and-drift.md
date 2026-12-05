# describe's GGM, unusual rows and drift

Type: task
Status: open
Blocked by: 03, 10, 12, 19, 20, G13

Blocked by 19 for `steps_describe.py`.

## What to build

D46 Q2 ("outliers and drift join with 0.3") and D21 Q8 ("explore's number columns, and
describe's"), in describe's step G13 adds and its Report.

- **The Gaussian graphical model** over describe's number columns (12), drawn with 10's graph;
  an edge claims only "related once every other number column is adjusted for".
- **Unusual rows** (19): the top 1% shown and described by how they differ, with their row
  numbers in a Data packet table; never deleted.
- **Drift** (20): PSI between parts and between years, and adversarial validation; its
  Predictors only.
- Every finding exploratory, worded as association (D46 Q3).

## Files

- `eda_helper/steps_describe.py`, `eda_helper/report_describe.py`
- `tests/toolbox/test_steps_describe.py`, `tests/toolbox/test_report_describe.py`

## Implements

D46 Q2, Q3; D21 Q8; D31 Q9 to Q12 (in describe); G13.

## Done when

- On the example, each section shows and the Report passes `report_checks`.
- `--full` (a whole Workflow's run and Report size). The sentences: the beginner reader reads
  them.
- The Definition of done; nothing that ships names a planning record.

## Comments

# prepare's checks once per distinct value

Type: task
Status: open
Blocked by: 10, 13

## What to build

D09 Q5: prepare's string checks run on each column's distinct values, and the results map
back by the codes, so a column of a million rows and 3,000 levels does 3,000 checks (today about
40 million Python calls per string method, `column_types.py`, 412 s at size, research 08).
Where a column has nearly as many levels as rows (an id), the checks run on a 200,000-row
sample, as types are proposed from one already, and the Types form says so.

## Files

- `eda_helper/column_types.py`, `eda_helper/steps_prepare.py`, `eda_helper/report_prepare.py`
  (the Types form's sentence)
- `tests/toolbox/test_column_types.py`, `test_steps_prepare.py`, `test_report_prepare.py`

## Implements

D09 Q5, Q7; D02's row loops (`column_types.py:328-414`).

## Done when

- Every type Proposal on the example, and on a synthetic id column, is unchanged.
- Scaling tests (D09 Q7): profiling doubling the rows (250,000 to 500,000), and doubling the
  distinct values, each at most 2.5 times as long.
- The Types form's sentence is what a user sees: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

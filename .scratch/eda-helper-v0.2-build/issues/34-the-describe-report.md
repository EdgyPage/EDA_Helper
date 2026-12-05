# The `describe` Report

Type: task
Status: open
Blocked by: 14, 31

## What to build

D46 Q2 to Q4: `describe`'s Report, in the Report shell, from its steps' results.

- Each part ticket 31 finds, in order: distributions, missingness, the top 30 pairs by effect
  size with intervals, collinear clusters, row groups, weekly charts; every finding
  exploratory, worded as association; the top pairs' Confirmation measures marked "Checked on
  Confirmation".
- **"Questions worth asking"** (D46 Q4): the Report ends with each strong pair or group worded
  as a declared hypothesis or a suggested Target, ready to copy into an explore Run file;
  nothing runs from it on its own.
- The shell's parts (the Run summary, Lineage, Methods, and later Graph requests and notes)
  come with the shell.

## Files

- `eda_helper/report_describe.py`
- `tests/toolbox/test_report_describe.py` (new)

## Implements

D46 Q2, Q3, Q4.

## Done when

- `describe`'s Report on the example passes `report_checks`, stays under 5 MB, and its
  "Questions worth asking" copy into an explore Run file that the check accepts.
- The Report is what a user sees: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

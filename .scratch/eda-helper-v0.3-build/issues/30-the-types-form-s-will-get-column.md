# The Types form's "will get" column and the Run plan's count

Type: task
Status: open
Blocked by: 07, 08, 09, G1

## What to build

D27 Q8: a person sees what each column type will get before a run.

- **The Types form** gains a "will get" column listing each column's features from 07's
  catalog, marked on, proposed by a check, or when named.
- **The Run plan** counts each Target's features before anything runs.

## Files

- `eda_helper/steps_prepare.py`, `eda_helper/report_prepare.py`, `eda_helper/run_plan.py`
- `tests/toolbox/test_steps_prepare.py`, `test_report_prepare.py`, `test_run_plan.py`

## Implements

D27 Q8.

## Done when

- On the example, each column's "will get" matches the catalog for its confirmed type, and the
  Run plan's count matches what 15 makes.
- The Types form still pastes into Copilot as one row per column.
- The column and the count are what a user reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

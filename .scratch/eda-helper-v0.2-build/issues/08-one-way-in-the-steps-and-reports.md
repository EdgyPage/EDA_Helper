# One way in the steps and Workflow Reports

Type: task
Status: open
Blocked by: 01, 02

## What to build

Every one-way row of ticket 02's table, as ticket 05 lists them, applied to the four steps
modules and the four Workflow Reports, and:

- the two `iterrows` in `steps_effects.py` and `steps_periods.py` made whole-table operations
  (D04 Q3);
- `steps_periods`' hand-built Artifact ids (`f"table:grid-..."` and four more) through
  `artifacts.artifact_id_of`;
- these files' dicts: a dict that holds a Run file section, Artifact data or a Checkpoint is
  JSON and stays a dict; one built as a record and never written as JSON becomes a record in
  the one spelling (research 02 counts 124 `dict[str, object]` hints here, most of them JSON).

## Files

- `eda_helper/steps_prepare.py`, `steps_explore.py`, `steps_periods.py`, `steps_effects.py`,
  `report_prepare.py`, `report_explore.py`, `report_periods.py`, `report_effects.py`
- each file's `tests/toolbox/test_<file>.py`

## Implements

D03 Q9, Q10 and the rows it left to the most common spelling; D04 Q3 (the fixes); D02's
findings for these files.

## Done when

- As ticket 05: Reports unchanged but for number formatting, each change listed; the beginner
  reader reads a sample of changed sentences; the Definition of done; nothing that ships names
  a planning record.

## Comments

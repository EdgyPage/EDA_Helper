# One way in the suite tables

Type: task
Status: open
Blocked by: 01, 02

## What to build

Every one-way row of ticket 02's table, applied to the five suite tables, with no change to
any result:

- records in the one spelling (G1), and a dict that is never written to or read from JSON
  made a record; a record that was filled after it was built is built once;
- `raise ValueError` only for a bug, `refuse` for anything a person can fix;
- every number in text a person reads (refusals, Proposals, captions, sentences) through
  `text.number_text` (research 02 counts about 80 format specs in these files);
- Unit codes only through `intervals.unit_codes_of` (`suite_models._codes_of` goes);
- Artifact ids only through `artifacts.artifact_id_of` (`suite_tests.py:1131` builds one by
  hand);
- the most common spelling for JSON, randomness and the rest, as the table says.

## Files

- `eda_helper/suite_tests.py`, `suite_models.py`, `suite_transforms.py`,
  `suite_distributions.py`, `suite_control_charts.py`
- `tests/toolbox/test_suite_tests.py`, `test_suite_models.py`, `test_suite_models_more.py`,
  `test_suite_transforms.py`, `test_suite_distributions.py`, `test_suite_control_charts.py`

## Implements

D03 Q9, Q10 and the rows it left to the most common spelling; D02's findings for these files.

## Done when

- Every Workflow's Report on the example is unchanged but for number formatting that
  `text.number_text` writes differently, each such change listed in the Comments.
- Wording a user reads changed (numbers in refusals and sentences): the beginner reader reads
  a sample of the changed messages.
- The Definition of done; nothing that ships names a planning record.

## Comments

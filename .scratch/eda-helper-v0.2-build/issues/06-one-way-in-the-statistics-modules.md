# One way in the statistics modules

Type: task
Status: open
Blocked by: 01, 02

## What to build

Every one-way row of ticket 02's table, as ticket 05 lists them, applied to the statistics
modules, with no change to any result. Here also: the private number formatters
`segments._number_text` and `effects_models._rounded_text` go to `text.number_text` where
they write text a person reads; `split._unit_codes_of` goes to `intervals.unit_codes_of`; the
`period_search` and `period_tests` dataclasses take the one spelling.

## Files

- `eda_helper/associations.py`, `collinearity.py`, `effect_sizes.py`, `effects_models.py`,
  `graph_data.py`, `intervals.py`, `leads.py`, `period_search.py`, `period_tests.py`,
  `segments.py`, `split.py`, `streamed_fits.py`, `units.py`
- each file's `tests/toolbox/test_<file>.py`

## Implements

D03 Q9, Q10 and the rows it left to the most common spelling; D02's findings for these files.

## Done when

- As ticket 05: Reports unchanged but for number formatting, each change listed; the beginner
  reader reads a sample of changed messages; the Definition of done; nothing that ships names
  a planning record.

## Comments

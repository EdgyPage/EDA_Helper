# One way in storage, charts, the Report shell and the Study

Type: task
Status: open
Blocked by: 01, 02

## What to build

Every one-way row of ticket 02's table, as ticket 05 lists them, applied to these files, and:

- **one table builder** (D03 Q10): the Test ledger (`report.py`) and the Study overview
  (`study.py`) are built by `page.data_table`, not by hand. If `data_table` lacks something
  they need, this ticket writes it in its Comments and ticket 10 (blocked by it) adds it, since
  04 owns `page.py` in this stage;
- **the row loops D04 Q3 fixes**: `read.py:299`'s `values.map(str.isspace)` and the two
  `iterrows` in `charts_findings.py`, each made a whole-column operation;
- `checkpoints.py`'s three `TypeError`s, `artifacts.py`'s eight and `lineage.py`'s three
  `ValueError`s read as refusals or bugs, as the table says; JSON written and read one way (the
  two private `_write_json`, `json.dump(handle)`);
- `charts_distributions`' private `px` and `_tick_text` and `column_types._percent` go to
  `text.number_text` where they write text a person reads.

`cleaning_template.py` is code a user copies and keeps "No abstraction to study first"; it is
left as it is.

## Files

- `eda_helper/artifacts.py`, `cache.py`, `checkpoints.py`, `clean_dataset.py`, `cleaning.py`,
  `column_types.py`, `lineage.py`, `read.py`, `charts_distributions.py`, `charts_findings.py`,
  `report.py`, `study.py`, `notebooks.py`, `example.py`, `guide.py`, `wording.py`,
  `workflows.py`
- each file's `tests/toolbox/test_<file>.py` (with `test_example_study.py`,
  `test_workflow_notebooks.py`)

## Implements

D03 Q9, Q10 and the rows it left to the most common spelling; D04 Q3 (the fixes); D02's
findings for these files.

## Done when

- `read.raw_chunks` keeps its scaling: a test doubles the rows (250,000 to 500,000) and holds
  the time to 2.5 times (`tests/toolbox/scaling.py`).
- As ticket 05: Reports unchanged but for number formatting, each change listed; the beginner
  reader reads a sample; the Definition of done; nothing that ships names a planning record.

## Comments

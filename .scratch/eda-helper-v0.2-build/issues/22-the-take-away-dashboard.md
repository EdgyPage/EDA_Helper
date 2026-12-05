# The take-away Dashboard

Type: task
Status: open
Blocked by: 11, 14, G10

## What to build

D42 and D18 Q12: the run's Dashboard with its inputs inside, to carry to a computer whose
browser runs scripts (the user: assume the browser can't run scripts in place).

- **Its form** (D42 Q23): one self-contained `dashboard-<run>.html` in the run folder, the
  run's inputs embedded as JSON; the pickers stay for anything not embedded. Written by
  `new_run`, `apply_edit` and `go()` each time it stops at a Decision or finishes, replacing the
  last one (D18 Q12), so it always matches the Run file. No new public name.
- **What it carries** (D42 Q24): the Run file; column names and confirmed types; the Run plan's
  counts; each Proposal's sentence and numbers; the Causal graphs; the Data packet tables the
  Dashboard reads, leaving out any table that holds row values. Never a data row, the Types
  form's example values, or a level name not already in the Run file.
- **Coming back** (D42 Q25): the page saves one `run.edit.json` holding every edit, the Causal
  graphs included; `run.apply_edit(path)` prints what will change section by section, refuses
  an edit made from a Run file whose hash has since changed (naming the run and saying to make
  a new one), and writes each Causal graph as the Study's next version.

## Files

- `eda_helper/dashboard.py`, `eda_helper/dashboard.html` (regenerated)
- `eda_helper/run.py`, `eda_helper/study.py`, `eda_helper/run_file.py` (the edit holding
  Causal graphs)
- `tests/toolbox/test_dashboard.py`, `test_run.py`, `test_study.py`, `test_run_file.py`

## Implements

D42 Q23, Q24, Q25 and its Comments; D18 Q12.

## Done when

- A test builds the page from the example Study and refuses one that holds any Raw value not in
  its Run file (D42 Q24).
- An edit made in the page, Causal graph included, applies; one made from a changed Run file is
  refused with the run's name.
- The page passes the page checks and loads nothing from outside its file.
- `apply_edit`'s printout, the refusal and the page's words: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

**From 11** (2026-12-05): a digits-only key (a column named `2024` in `columns.fills`, a model
named by digits in `suite.settings`) is moved first by JavaScript's object key order, so the
Dashboard's hash of such a Run file differs from the Toolbox's and its edit is refused as
changed. Keep the keys' order in the Dashboard's script (pairs, or a `Map`), with a test that
a Run file holding such a key hashes the same in both.

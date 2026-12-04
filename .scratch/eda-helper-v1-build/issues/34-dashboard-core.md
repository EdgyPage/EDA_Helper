# The Dashboard: Run file editing

Type: task
Status: open
Blocked by: 05, 08

## What to build

`eda_helper/dashboard.py` builds `eda_helper/dashboard.html` from `page.py` and its own script
and CSS pieces (R1): one offline page for every Workflow, in plain JavaScript with no library.

- Open `run.json` with a file picker (`<input type="file">`), offline; show the panels the Run
  file's Workflow uses.
- Edit everything in a Run file but code: the Objective, Targets and Predictor lists, Grouping
  columns, the `split` and `suite` sections, and the answers to Proposals (accept, change or
  reject, with a reason), each shown with its evidence summary and a link to its Artifact (the
  packet's SVG files open as images).
- Keep the fixed key order and `notes` fields; check the edited Run file with the same rules
  ticket 05's check uses, where the page can.
- Download `run.edit.json`: the whole proposed Run file plus the hash of the version it started
  from, computed as ticket 05 computes it.
- A test holds the committed `dashboard.html` equal to what `dashboard.py` builds.

## Files

- `eda_helper/dashboard.py`, `eda_helper/dashboard.html` (generated)
- `tests/toolbox/test_dashboard.py`

## Implements

v1-19 Q57 (JSON both read and write), Q58 (the edit file with the base hash), Q59 (everything
but code; answers to Proposals with evidence and Artifact links), and "one Dashboard page serves
every Workflow"; v1-14 Q99 (Proposals answered in the Dashboard or the notebook); the standards'
"HTML pages".

## Done when

- Tests hold: the page passes `page.py`'s checks; an edit it would write (driven by its script
  logic, tested as plain functions the page also runs, or by reading the built page) round-trips
  through ticket 05's reader with the right base hash; the Proposal answers it writes are valid
  Decisions.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The page's text is what a
  user sees: the beginner reader reads it.

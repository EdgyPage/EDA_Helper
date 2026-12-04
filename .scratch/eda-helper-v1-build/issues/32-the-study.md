# The Study

Type: task
Status: open
Blocked by: 04, 05, 07, 08, 22

## What to build

`eda_helper/study.py`: `eh.new_study(folder)`, `eh.open_study(folder)`, `study.new_run(workflow,
name)` and `study.open_run(name)`, which prints how far the run got (ticket 07).

- The Study's folder, flat, every item carrying its version in its name and never changed once
  written: `raw/` (never written to), `cleaning/`, `clean-<dataset>-<n>/`,
  `causal-graph-<n>.json`, Derived sets `<kind>-<name>-<n>/`, `run-<workflow>-<slug>-<n>/`
  (`run.json`, `report.html`, `packet/`), `dashboard.html` copied from the Toolbox, and
  `overview.html`.
- The next version name, the one function for it; a Run file names the exact versions it reads.
- `new_run` writes a valid starting Run file for its Workflow (ticket 05) and returns the Run
  (its methods are ticket 37's).
- `overview.html`, generated through `page.py`: every run, its Objective, and which run fed
  which.
- If gap G2 has `new_study` copy the Cleaning script template into `cleaning/`, that copy.
- The end-to-end test of `eh.example_study()` (ticket 22's function makes a Study through
  `new_study`).

## Order with ticket 48

`new_run` makes the run's folder and Run file; it does not write the run's notebook. Ticket
48, which runs later (it is blocked by 37, which is blocked by this ticket), adds that call
to `new_run` in `study.py` with `notebooks.notebook_text` (G1, and ticket 01's gap on the
build's order; decided 2026-12-03 so no ticket calls a stub).

## Files

- `eda_helper/study.py`
- `tests/toolbox/test_study.py`, `tests/toolbox/test_example_study.py`

## Implements

v1-16 Q101 (the four public names here), Q107 (`study.py`); v1-23 Q45 (the overview lists the
Objectives; reusing one means copying a Run file), Q46 (versions in names, folders flat, the
layout sketch), Q47 (Derived sets beside the Clean dataset); v1-30 Q125 (the overview of every
run and which run fed which); v1-15 Q35 and v1-16 Q38 (the Study holds its Cleaning scripts;
data splits as subfolders processed as batches).

## Done when

- Tests hold: a new Study has the layout; opening one that isn't a Study is refused; versions
  increase and never overwrite; `open_run` prints the progress line; the overview names each run
  and what fed it; `example_study` makes a Study that opens.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The public docstrings, prints
  and refusals are what a user sees: the beginner reader reads them.

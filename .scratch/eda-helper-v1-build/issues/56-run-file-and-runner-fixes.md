# Run file and runner fixes (fix wave 3)

Type: task
Status: open
Blocked by: -

## What to build

From 0.2 ticket 19's Answer (`.scratch/eda-helper-v0.2/issues/19-the-v1-whiteboard-review.md`), which the user decided on 2026-12-05:

- Q1: the explore Report says "no transform was offered" for columns prepare transformed;
  `report.py` reads the wrong Lineage step name. Fix it, with a test on a transformed column.
- Q3: `accept_all` skips any Proposal that fails its own check (the Split's balance rule
  among them); it stays open for the person's Decision, which needs a reason. Say so where
  `accept_all` prints what it took.
- Q5: the Run plan stops offering "period" and "grouping and period" sections to explore (the
  Dashboard's copy of the Run plan rules too); periods' own use of Period columns is unchanged.
- Q16: an optional `units` per Target in the Run file (Python check and the Dashboard's), used
  wherever a Report writes a Target's units ("41.2 in order_value's units" becomes "41.2 dollars"
  when given); unchanged when not given.
- Q17: the runner keeps a copy of the Run file beside each Derived set and Causal graph it
  writes, as a Clean dataset does, so each traces to its run.
- Q20: the Run file's `split_folders` becomes `batch_folders` everywhere (Toolbox, Dashboard,
  Reports' labels, Copilot file 02 and the Copilot evaluation's tasks, tests). The glossary
  already calls it a Batch folder.
- Q21: superseded `typed-columns-*` folders are deleted after a prepare export; no `.pyc` is
  written when a Cleaning script loads (bytecode off around the load).
- Q27 (glossary, `cd4a3a7`): only declared hypotheses, and the Confirmation part's checks of
  them, are primary; `records.py` and `report.py` still word "primary" the old way (the drift
  review's note). Match them to the glossary.

## Files

- `eda_helper/run_file.py`, `run.py`, `run_plan.py`, `report.py`, `report_explore.py`,
  `steps_explore.py` (units only), `suite_tests.py` (units only), `dashboard.py`,
  `dashboard.html` (regenerated), `steps_prepare.py`, `study.py`, `cleaning.py`, `records.py`
- `copilot/02-writing-a-run-file.md`, `copilot/07-fixing-a-refusal.md` if it names the field,
  `tools/copilot_tasks/*.toml` that name the field
- their tests in `tests/toolbox/`

`eda_helper/guide.html` is generated: whichever ticket changes a guide entry rebuilds it just
before committing and commits it, so the last commit holds every entry.

## Implements

The user's whiteboard review (0.2 ticket 19), and everything `CLAUDE.md` and the v1 map's Notes
hold.

## Done when

- Each decision above holds, with a test written first (the `tdd` skill) wherever behaviour
  changes.
- `.venv/Scripts/python -m pytest -n 2` passes.
- The `code-review` skill has run with this ticket as its spec, and its findings are fixed or
  answered here.
- Anything a user sees that changed has had the beginner reader, its report linked here.

## Comments

# Split explore's steps and Report by step

Type: task
Status: open
Blocked by: none (moved ahead of 0.3's ticket 35 by the user, 2026-12-08)

## What to build

A refactor, with nothing a person sees changed: `steps_explore.py` (about 5,000 lines)
and `report_explore.py` (about 2,600) become one module per explore step and one Report
module per section group, so later tickets that wire into different steps own different
files and run side by side (G2).

- One module per step the `explore` Workflow lists (the Run plan, the grid, Segments and
  Leads, the models, Confirmation and the rest), named `steps_explore_<step>.py`, plus one
  module for what several steps share (the profile, the Target's type check, the Predictor
  sets); the Report likewise.
- `workflows.py` points at the new functions; `steps_describe.py` imports from where the
  shared pieces now live.
- Each module keeps to `docs/agents/standards.md` (50-line bodies, one function per recurring
  task); a shared private helper moves to the shared module, not into two.
- The tests split the same way, one file per module; no test changes what it asserts.

## Files

- eda_helper/steps_explore.py and eda_helper/report_explore.py (split; each may stay as the shared module)
- eda_helper/steps_explore_*.py, eda_helper/report_explore_*.py (new)
- eda_helper/workflows.py, eda_helper/steps_describe.py (imports only)
- tools/toolbox_registry.py (the new rows, at L4 and L5)
- tests/toolbox/test_steps_explore*.py, tests/toolbox/test_report_explore*.py

## Implements

G2.

## Done when

- `pytest --full` passes unchanged, and the Example Report is byte-identical before and after.
- No module over the standards' limits; no private helper in two modules.
- The Definition of done; nothing that ships names a planning record.

## Comments


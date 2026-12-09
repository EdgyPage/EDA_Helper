# Decisions from error costs in explore

Type: task
Status: open
Blocked by: 06, 26, G7 (built beside 35, the user, 2026-12-08: they share files, not results)

Blocked by 35 for `steps_explore.py` and `report_explore.py`.

## What to build

26's decisions in explore, for each yes/no or class Target with `objective.costs`.

- **In the models step** (D34 Q20, Q21): the threshold or the cost-weighted rule from
  Validation, with its intervals; greyed with a warning where calibration fails (G7).
- **In the Confirmation step** (D34 Q20): checked once, beside the cost at the most likely
  class; the confusion matrix (v1 build 62's) redrawn at the chosen threshold or rule; marked
  "Checked on Confirmation".
- **The Report** (D34 Q22): the cost curve (06) and the sentence, exploratory.
- 38's calibration repair runs before this reads the chances; this ticket reads what the models
  step gives it.

## Files

- `eda_helper/steps_explore.py`, `eda_helper/report_explore.py`
- `tests/toolbox/test_steps_explore.py`, `tests/toolbox/test_report_explore.py`

## Implements

D34 Q20, Q21, Q22.

## Done when

- On the example with planted costs, the threshold, its interval, the Confirmation check and
  the curve show, and the Report passes `report_checks`.
- A three-class Target gets the rule's cost against the most likely class's.
- `--full` (Report size). The sentence: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

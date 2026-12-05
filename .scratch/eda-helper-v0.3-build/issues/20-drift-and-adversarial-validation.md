# Drift and adversarial validation

Type: task
Status: open
Blocked by: 14

Blocked by 14 for permutation importance's one function.

## What to build

D31 Q11 and Q12: how far the data shifts between parts and years, in `drift.py`.

- **One measure, PSI** (Q11), for every column: number columns on Training's deciles,
  categories on their levels; read as under 0.1 stable, 0.1 to 0.25 moderate, over 0.25 large;
  one pass per column.
- **Between parts**: Training against Validation, and Training against Confirmation,
  Predictors only. **Between years**: each year against the first, when there is a date.
  **Inside a year**: a sentence pointing to a periods run, which finds when a shift happened
  (reading R12).
- **Adversarial validation** (Q12): gradient boosting on 200,000 sampled rows asked to tell
  Training rows from Validation rows, and Training rows from Confirmation rows; Predictors
  only, never the Target. An AUC near 0.5 means the parts look alike; over 0.7, the 5
  Predictors that tell them apart most, by 14's permutation importance.
- **Not an opening** (Q12): no Target or score is read, so it is not an opening of the
  Confirmation part; it returns which parts' Predictors it read, for the Run summary (34).

## Files

- `eda_helper/drift.py`
- `tests/toolbox/test_drift.py` (new)
- `docs/guide/`: new entries for the population stability index and for adversarial
  validation

## Implements

D31 Q11, Q12.

## Done when

- PSI matches a worked value; a planted shifted column reads "large" and is named among the 5.
- The functions run on frames with no Target column.
- Scaling along rows and along columns; memory flat as columns double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

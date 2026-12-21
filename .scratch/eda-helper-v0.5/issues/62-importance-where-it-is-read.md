# 62: Permutation importance for the Leaderboard's models and D27's classes

Type: task
Status: open
Blocked by: 61, 27, 53

## What to build

[D29](../decisions.md#d29---06s-choices-importance-segment-tables-the-budget-convergence).
Permutation importance is measured for the Leaderboard's models and for any other fit D27's
classes need (27's task tickets say which); every other Model card says importance wasn't
measured for it and why. 05: the Leaderboard's 10 slots hold about half of importance's time.
A result change (D07).

## Files

- `eda_helper/understanding.py`, `eda_helper/steps_explore_models.py`, 53's Predictor record,
  `eda_helper/model_cards.py`, the importance table and Model card Report writers.
- `tests/toolbox/test_understanding.py`, `test_steps_explore_search.py`, the Model card and
  Report tests, `CHANGES.md` and this ticket.

## Done when

- No fit outside the Leaderboard and D27's needs is measured; each such card says so.
- Use the union of eligible displayed slots over the Target's views and surviving fits
  needed for 53's record and shortening. A model dropped in round 3 stays visible but gets
  no interval. Measure each required fit once. Check the Model card cannot silently compute
  importance again when deliberately omitted, and that D36 distinguishes missing evidence.
- The byte check lists every difference; the scaling test for the models step runs.

## Comments

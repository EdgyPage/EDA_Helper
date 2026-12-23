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

- Maintainer. When you add the "not measured, and why" state, save the reason in one place
  for refused and unmeasured fits alike. `model_cards._importances_json` now copies a
  refusal into `importances.sentences`, which the Report never reads, since it returns on
  the card's `refusal` first. Drop that copy and the test that pins it.
- Maintainer. In `report_explore_cards.py`, read `importances["measure"]` and
  `importances["resamples"]` directly. Delete the branches for a card without them, the
  test lines in `test_report_explore.py` that remove a key, and the fallback to
  `entry["predictor"]` in `_importance_table`. They serve cards from an earlier Toolbox
  version, and those never reach the Report: a Checkpoint's fingerprint includes the
  version. 61's Comments asked for them, so say why they went in 61 too.

- 2026-12-23, maintainer. Built beside 56 and 79. In `steps_explore_models.py` change only what
  measures importance and what decides which fits it is measured for. 56 owns the search's choice of
  lists, `search.py` and the leaderboard's writer.

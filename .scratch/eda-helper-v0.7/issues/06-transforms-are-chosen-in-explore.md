# 06: Transforms are chosen in explore

Type: task
Status: open
Blocked by: 02, 05

## What to build

[D09](../decisions.md#d09---transforms-are-chosen-in-explore-provisional) and [D27](../decisions.md#d27---transforms-leave-prepares-proposals).

- prepare shows each column's shape and proposes no transform. A person can still add one by hand, by today's functions.
- explore makes features in the order 02 settled: raw columns, zero flags, ratios, shape against the Target, then the scaling
  inside each model.
- A Clean dataset that already holds a transformed column works as before, and explore doesn't make the same column twice.
- 0.6's search stage for straightened columns stays until 09 shows whether the new funnel replaces it.
- The guide and prepare's notebook say plainly why: linear models ask for normal errors, not normal Predictors.

- `suite_transforms.fitted_power_of` can fail on a made column (SciPy's `BracketError`, found by 02). Leave that candidate out and log it.

## Files

`steps_prepare.py`, `suite_transforms.py`, `steps_explore_features.py`, `steps_explore_models.py`, prepare's notebook, `run_file.py`,
`dashboard.py`, `replay_recipe.py`, tests, the guide, `CHANGES.md`.

## Done when

- Tests: prepare proposes none; one added by hand still replays; a dataset made before 0.7 runs unchanged.
- The beginner reader has read prepare's new pages.

## Comments

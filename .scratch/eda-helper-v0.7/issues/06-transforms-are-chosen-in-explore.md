# 06: Transforms are chosen in explore

Type: task
Status: open
Blocked by: 02, 05, 30

Design decisions · [D37](../decisions.md#d37---q2), [D41](../decisions.md#d41---q6)

## What to build

**In the one search:** the first moves of [the one search](../map.md#the-one-search), and the plain model every branch starts from.

**Revise transform ownership.** Apply D27 and D29 together. Keep manual changes and older transformed datasets readable. Separate raw inputs, zero flags, raw ratios, breaks, local transformations and final model scaling. Protect the raw model throughout. Record exact domain, training units, invalid values and failed power fits. Keep the 0.6 straightening path until 09 compares it. Test both new and legacy preparation and replay.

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

- Replay raw, flagged, transformed and legacy inputs in their original order. Log a failed transform without assigning it a successful fit. A missing input required by the chosen equation has an explicit row-level reason.
- Tests: prepare proposes none; one added by hand still replays; a dataset made before 0.7 runs unchanged.
- The beginner reader has read prepare's new pages.

## Comments
- 2026-12-30, maintainer, before the tests phase, **what is ready.** `moves.Move` is where a kind of idea plugs into the search, each fit has a number (05), and `option_offered`, `option_refused` and `option_chosen` are the log's rows for one (30). A power that can't be fitted is an `option_refused` row with its reason, and takes no number.
  - *In this ticket:* prepare stops proposing a transform; explore keeps 0.6's `straightened` as a move and adds the zero flag as one. The raw column always stays on offer. Ratios are 07's, shapes and breaks 09's and 10's: make no stand-in for them, and leave the order they take in one named place.
  - *Every Training row* scores and fits a flag or a power ([D65](../decisions.md#d65---patterns-and-segments-are-looked-for-on-every-training-row)). Where today's stage reads a sample of 50,000 to choose a model's list, leave it, and say in the log's row which was read.
  - *Built beside this one:* 13 and 31, which also touch `replay_recipe.py`, `run_file.py` and `dashboard.py`. Keep edits there small and in your own functions.
  - On data with no zeros and no transform proposed, a run's choices are those of today: the byte check is mine to run after.

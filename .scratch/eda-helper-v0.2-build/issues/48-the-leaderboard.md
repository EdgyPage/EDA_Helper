# The leaderboard for every model choice

Type: task
Status: open
Blocked by: 11, 26, 28, G12, G13

## What to build

Round 9's Q8 (the user: "I don't want a scenario where I lose visibility on a whole family of
models that win slots 2-10 but slot 1 is a random overtuned different family of model by
coincidence"), which D10's Comments apply wherever a run chooses a model: in 0.2, explore's
chosen models per Target (here) and `suite.only: "best"` (ticket 30).

- **The leaderboard:** the Report shows the top `suite.leaderboard` candidates (10 by default,
  5 to 50; ticket 11's key) per Target, each with its Validation score and interval and its
  family (G12); every candidate in a Data packet table.
- **Each family's best:** beside it, the best candidate of each model family, so no family
  disappears behind one winner.
- **Ties:** every candidate whose interval overlaps the winner's is marked "tied with the
  winner", and the Report says so: "the top 6 are within each other's intervals; the
  Validation part can't rank them".
- **A lone winner:** where the winner's family holds no other slot in the top 10 and another
  family holds most of them, the Report says it plainly: "gradient boosting holds slots 2 to 9;
  the winner, a kNN, is the only one of its family in the top 10, and may be tuned to these
  rows."
- **Confirmation:** scored once for the winner and the best of each other family in the top 10
  (and the plain fit as G13 settles), all "Checked on Confirmation", on the same resamples. The
  winner stays the one chosen on Validation.

## Files

- `eda_helper/steps_explore.py` (the leaderboard Artifact, the Confirmation step's candidates),
  `eda_helper/report_explore.py`, `eda_helper/segments.py` (`best_models_of`, if the choice
  lives there)
- `docs/guide/leaderboard.md` (new)
- `tests/toolbox/test_steps_explore.py`, `test_report_explore.py`, `test_segments.py`

## Implements

Round 9's Q8 (`.scratch/eda-helper-v0.2/round-9.md`, "The user's answers so far") and its
amendment in D10's Comments.

## Done when

- On the example and on a planted case where one family holds slots 2 to 9, the leaderboard,
  each family's best, the tie marks and the lone-winner sentence show; the Report passes
  `report_checks`.
- Confirmation scores exactly the winner and each other family's best in the top 10, on one set
  of resamples (a test counts the resampling calls).
- Scaling: Confirmation's scoring doubling the candidates at most 2.5 times as long, its memory
  flat as candidates double.
- The sentences and the guide entry: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

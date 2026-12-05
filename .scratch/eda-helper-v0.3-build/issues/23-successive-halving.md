# Successive halving

Type: task
Status: open
Blocked by: 17, G20

## What to build

D25 Q4, as Q5's answer changed it: the search's stage 6, in `halving.py`, the Toolbox's own,
not scikit-learn's.

- **The candidates**: every model the run may fit, each at points of its settings' vetted
  ranges (v02b-32), drawn as G20 settles.
- **The rungs**: every candidate fitted on 25,000 Training rows; the best third go on to
  75,000 rows; the best third of those to 200,000 (the cap). Each rung is scored on a
  50,000-row Validation sample, the last on the full Validation part.
- **The budget guides, never blocks** (Q4, Q5): a candidate whose fit at 200,000 rows would
  take more than the budget has left is fitted, with a warning naming it; it is not dropped.
- **Checkpoints** (Q6): each rung is a Checkpoint (17's); a stopped halving resumes at the
  unfinished rung, keeping every fit already made.
- **Every candidate** returned as 02's record, for the leaderboard (38).

## Files

- `eda_helper/halving.py`
- `tests/toolbox/test_halving.py` (new)
- `docs/guide/successive-halving.md` (new)

## Implements

D25 Q4, Q5, Q6.

## Done when

- On planted candidates, the planted best reaches the last rung; each rung keeps a third.
- Stopped mid-rung and resumed, no finished fit is made again.
- An over-budget candidate is fitted with its warning.
- Scaling along candidates and along rows; memory flat as candidates double.
- The guide entry: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).

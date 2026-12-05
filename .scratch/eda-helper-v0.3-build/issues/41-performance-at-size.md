# Performance at size, with 0.3's defaults

Type: task
Status: open
Blocked by: 32, 33, 44, 45, G15

## What to build

D09 Q1's budgets held with everything 0.3 runs by default: the guided search, the interaction
screen, permutation importance, model curves, learning curves, Markov blankets, the Gaussian
graphical model, unusual rows, drift and conformal intervals.

- **Time**: all five Workflows at 1,000,000 rows by 40 columns, explore with
  `suite.search: "default"`, against the time budget as G15 settles; each step's time recorded
  in the Comments.
- **Memory**: the memory test holds each step under 1 GB and each run under 2 GB, the new steps
  and the search's stages included.
- **Over budget**: each step's measured time reported to the user, and the ticket stops; no
  lever without a decision (as 0.2's G9).

## Files

- `tests/toolbox/test_memory_budget.py`
- modules only if G15's answer takes a lever

## Implements

D09 Q1 (the budgets), with D25 Q5's default budget; G15.

## Done when

- `--full`, with the memory test on CI's Linux runs.
- Each Workflow's time at size, and each step's, in the Comments.
- The Definition of done.

## Comments

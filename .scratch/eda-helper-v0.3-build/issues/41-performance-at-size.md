# Performance at size, with 0.3's defaults

Type: task
Status: out-of-scope
Blocked by: 32, 33, 35, 37, 38, G15 (the user, 2026-12-08: it needs what runs by default, not prediction or comparing)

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

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).
- **Held for the testing push** (the user, 2026-12-10): 41, and so 48, wait for a separate
  testing push, which also owns CI's settings. Measured on Linux at the hosted memory Study's
  scales (floor pins, one process): scale 1 (50,183 orders) 53 min, peak step 141 MiB; 0.5,
  23 min, 85 MiB; 0.25, 11 min, 52 MiB. CI ran about 1.3 to 2.1 times slower than that Linux.
  At scale 2 the walk ran past CI's 30-minute job limit. Nearly all of the time is explore's
  models step, which appears to fit every model again on each run after its decisions are
  accepted (at scale 1, about 11 minutes per Target per pass).
- **Out of scope** (the user, 2026-12-10): performance at size moves to a later version, and the
  1,000,000-row confirmation is dropped as a requirement of this build. 48 no longer waits on
  this ticket. The measurements above stay as that version's starting point.

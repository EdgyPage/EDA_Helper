# The detectable difference

Type: task
Status: open
Blocked by: 02

## What to build

D36 Q5 and Q6's arithmetic and wording, in `intervals.py` and `wording.py`:

- the detectable difference of any claim from its own interval: half-width x 2.80 / 1.96, in
  the Target's units, at the level the claim is judged at (5% exploratory, Holm's level for
  declared hypotheses);
- with a stated `smallest_difference`: each test's power to find it, and TOST
  (statsmodels' `ttost_ind` for two means; the whole 90% interval inside plus or minus the
  difference for the rest), the only way a Report says the groups are alike;
- `not_detected_sentence` gains both clauses, so the wording lives in one place;
- no observed power.

## Files

- eda_helper/intervals.py
- eda_helper/wording.py
- tests/toolbox/test_intervals.py, tests/toolbox/test_wording.py
- docs/guide/detectable-difference.md (new)

## Implements

D36 Q5, Q6.

## Done when

- On synthetic two-group data, about 80% of simulated draws with the true difference set to the detectable difference find it.
- TOST says "alike" only when the 90% interval sits inside the stated difference.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


# Comparison with the best level

Type: task
Status: open
Blocked by: 02

## What to build

D48's one function, in `best_level.py`, that effects, experiment and explore call:

- each level against the best level in the Target's `better` direction by Hsu's MCB at the
  run's confidence level (the critical values from scipy's one-sided Dunnett); a level whose
  interval reaches 0 is tied for best; with no `better`, the level with the most rows, no
  level called best, and a warning;
- one overall test of "do the levels differ at all", and the count of comparisons;
- spread: each level's standard deviation for a number Target; for a rate, the spread across
  the periods of `spread_by`, else the sentence saying stability can't be read and how to
  name a column; raw and adjusted (the adjustment handed in by the caller), the most
  consistent level with its interval, ties;
- the four readings and the mismatch flag (neither level tied with the other);
- 8 levels at most: the 7 with the most rows plus "Other", or the levels the Run file lists,
  with a warning naming what was folded;
- the three sentence shapes (effects, Factor, Segments), each through `wording.py`'s callers,
  not written here.

## Files

- eda_helper/best_level.py
- tests/toolbox/test_best_level.py (new)
- docs/guide/comparison-with-the-best.md (new)

## Implements

D48.

## Done when

- On synthetic levels with a planted best and a planted steadiest, MCB finds the best and ties within noise, and a planted mismatch is flagged only when clear.
- Scaling along rows (250,000 to 500,000) and along its count, each at most 2.5 times as long; memory flat as the count doubles.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


# Units across Nodes

Type: task
Status: open
Blocked by: 01

## What to build

`eda_helper/units.py`: one row per Unit for an effects run, from each Node's dataset.

- Collapse each Node's events to one row per Unit first, as Proposals: count and whether it
  happened, always; last value for each measured column; duration where start and end
  timestamps exist.
- Time order: drop events after the last Node's outcome-time column from that Unit's
  Predictors, counted for the Lineage; with no time column, say order couldn't be checked; use a
  follow-up window when the Run file gives one; warn on Units that return to an earlier Node.
- Per edge, the share of Units whose times run against it, with a tolerance; warn, never refuse.
- Keyless Nodes join by time: the Unit takes the keyless Node's value on the day it passed the
  Node the edge points into, with the Run file's lag (0 days by default).
- Units that never reach the end: the second Target, "reached the end" (yes or no), proposed
  automatically, and the share that dropped out.
- Joining in 2 GB: Unit keys mapped to integer codes, joined one column at a time.

## Files

- `eda_helper/units.py`
- `tests/toolbox/test_units.py`

## Implements

v1-21 Q69-Q73 (all of it), Q39 comment (follow-up window; warn on rework loops), and the
pre-ticket answers (Units share the Unit key, no crosswalk; keyless Nodes; warn when
timestamps contradict an edge); v1-22 (one vectorized subtraction per edge; keyless Nodes by
time bucket).

## Done when

- Tests hold, on synthetic three-Node data with a keyless staffing Node: the collapsed
  Predictors; events after the outcome dropped and counted; the lagged day join; the edge
  contradiction share; the reached-the-end Target and drop-out share; memory flat as Units grow.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Warnings and Proposal wording
  are what a user sees: the beginner reader reads them.

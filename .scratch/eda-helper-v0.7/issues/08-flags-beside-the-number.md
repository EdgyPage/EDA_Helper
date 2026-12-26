# 08: Yes/no flags beside the number

Type: task
Status: open
Blocked by: 05, 06

## What to build

[D10](../decisions.md#d10---flags-provisional).

- Three flags for a number column: is zero, where Training holds enough zeros; above its median; and above a searched point,
  whose search is 03's and arrives with 10.
- Each is offered beside its number, never in its place, and kept only where Validation shows it helps.
- The median is Training's. A value equal to it counts as not above, and the guide says so.
- The guide says what a flag alone costs: in the probe, a median flag alone caught 74% of a straight line.

## Files

`features.py`, `steps_explore_features.py`, `replay_functions.py`, `replay_recipe.py`, `run_file.py`, tests, the guide, `CHANGES.md`.

## Done when

- Tests: a pile of zeros that matters is found; a flag that adds nothing is not kept; new rows are flagged by Training's median; a
  missing value stays missing.

## Comments

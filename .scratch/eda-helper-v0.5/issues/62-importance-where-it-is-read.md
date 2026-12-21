# 62: Permutation importance for the Leaderboard's models and D27's classes

Type: task
Status: open
Blocked by: 61, 27

## What to build

[D29](../decisions.md#d29---06s-choices-importance-segment-tables-the-budget-convergence).
Permutation importance is measured for the Leaderboard's models and for any other fit D27's
classes need (27's task tickets say which); every other Model card says importance wasn't
measured for it and why. 05: the Leaderboard's 10 slots hold about half of importance's time.
A result change (D07).

## Files

To be written when 27 reports (its tickets name the fits D27's classes read):
`eda_helper/understanding.py`, `eda_helper/steps_explore_models.py`, the Model card writer,
their tests, `CHANGES.md`, this ticket.

## Done when

- No fit outside the Leaderboard and D27's needs is measured; each such card says so.
- The byte check lists every difference; the scaling test for the models step runs.

## Comments

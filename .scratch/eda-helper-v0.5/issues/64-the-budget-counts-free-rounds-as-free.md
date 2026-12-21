# 64: The search's budget counts free rounds as free

Type: task
Status: open
Blocked by: 28

## What to build

[D29](../decisions.md#d29---06s-choices-importance-segment-tables-the-budget-convergence).
`halving._halve` divides the budget by 1.44 to pay for rounds 2 and 3, which cost no fits where
the loss cache holds their scores (16: every rung's rows coincide below 25,000 Training rows).
Price those rounds at what they cost: the budget then buys about 44% more candidates. A result
change (D07): more candidates, so picks and the search's path move.

## Files

- `eda_helper/halving.py` (the budget's division, by whether rungs coincide), the search's
  path sentence that states the candidates bought.
- `tests/toolbox/test_halving.py` (or the search's test file).
- `CHANGES.md` (0.5.0), this ticket.

## Done when

- Where rungs coincide, the budget pays for rung 1's fits only; past 25,000 Training rows,
  as today.
- The byte check lists every difference.

## Comments

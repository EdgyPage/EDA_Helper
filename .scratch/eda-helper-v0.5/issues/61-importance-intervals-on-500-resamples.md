# 61: Permutation importance's intervals on 500 resamples

Type: task
Status: open
Blocked by: 26

## What to build

[D29](../decisions.md#d29---06s-choices-importance-segment-tables-the-budget-convergence).
Permutation importance's intervals (`understanding._importance_of`) draw 500 Unit resamples, not
2,000; the Model card and the importance table state the count. 05: intervals are most of
importance's cost, which is explore's largest. A result change (D07): the intervals' ends move.

## Files

- `eda_helper/understanding.py` (the resample count, one named constant), the importance
  table's caption and the Model card's sentence that state it.
- `tests/toolbox/test_understanding.py`.
- `CHANGES.md` (0.5.0): "Permutation importance's intervals use 500 resamples, not 2,000:
  about four times faster; their ends can move slightly."
- This ticket.

## Done when

- The count is one constant, stated where the intervals are read.
- The byte check against the base: every difference is an importance interval's end or the
  stated count, and the ticket lists them.
- The scaling test for importance runs (`tools/run_tests.py scaling`, that test).

## Comments

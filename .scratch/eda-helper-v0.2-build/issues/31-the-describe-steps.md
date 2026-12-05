# The `describe` Workflow's steps

Type: task
Status: open
Blocked by: 11, 28

## What to build

D46 Q1 to Q3 and Q5: the steps ticket 11 named in `steps_describe.py`, built from the functions
explore's steps call, so nothing is written twice and no public name is added. A step calls
explore's lower functions (`associations`, `collinearity`, `suite_distributions`,
`suite_control_charts`, `segments`, `missing_data`) rather than explore's steps, so
`steps_explore.py` is not changed.

- **What it finds** (D46 Q2): each column's distribution with its fitted family; the
  missingness profile and patterns (ticket 28's functions); the association matrix over every
  pair of columns; collinear clusters and VIFs; groups of rows alike, each described by how it
  differs from the rest (the existing sampled clustering); weekly control charts per column
  when there is a date.
- **Honesty** (D46 Q3): pairs ranked by effect size, never by p-value; the top 30 with
  intervals at the run's level; every finding exploratory, worded as association; the top pairs
  found on Training and measured once on the Confirmation part, marked "Checked on
  Confirmation".
- **Cost** (D46 Q5): estimates on every Training row; intervals only for the top 30 pairs, on a
  200,000-row sample.

## Files

- `eda_helper/steps_describe.py`
- `tests/toolbox/test_steps_describe.py` (new)

## Implements

D46 Q1, Q2, Q3, Q5.

## Done when

- A `describe` run on the example runs every step to its Checkpoints with no Target.
- Scaling: the pairs step doubling the rows, and doubling the number of pairs, each at most 2.5
  times as long; memory flat as pairs double, one pair held at a time.
- Nothing a user sees yet (34 writes the Report); the Definition of done.

## Comments

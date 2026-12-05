# Quantile fits made once

Type: task
Status: open
Blocked by: 13

## What to build

D09 Q2: each quantile regression model is fitted once, in explore's models step, and its
coefficients reused by the Segment and Confirmation steps, which only predict from it (today
`QuantReg.fit` is refitted in three of explore's steps, about 3,000 s at 1,000,000 rows by 40
columns, research 08). Reusing it changes no result. The smaller 50,000-row sample is not
taken here: ticket 23 takes it only if explore is still over its budget (D09 Q2, G9).

## Files

- `eda_helper/suite_models.py`, `eda_helper/steps_explore.py`
- `tests/toolbox/test_suite_models.py`, `test_steps_explore.py`

## Implements

D09 Q2, Q7.

## Done when

- Explore's Report on the example is unchanged, and `QuantReg.fit` runs once per quantile
  model per Target (a test counts the calls).
- The scaling test (D09 Q7): explore's quantile path doubling the rows (250,000 to 500,000),
  and doubling the Predictors, each at most 2.5 times as long; and the fitted model kept without
  its data (`remove_data`), its memory flat as Predictors double ("Memory at size").
- Nothing a user sees changes; the Definition of done.

## Comments

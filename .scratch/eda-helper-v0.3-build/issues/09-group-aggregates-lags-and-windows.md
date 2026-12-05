# Group aggregates, lags and rolling windows

Type: task
Status: open
Blocked by: 01, 02, G1, G2

## What to build

The catalog's features that read other rows, in `group_features.py`.

- **Group aggregates over a Grouping column** (D27 Q6): the group's mean, a row's deviation
  from it, its rank within the group and the group's count, from Training rows only; proposed
  when a Grouping column is set, the count on by default (D27 Q1). The deviation is the one
  D26 Q5 makes for a number by category interaction (21).
- **Lags and rolling windows** (D27 Q7): only when the Run file names a Unit key and a date,
  and only on request (G2): the previous value plus 7- and 28-day windows per Unit, from
  strictly earlier rows, never across a Split cut from the future.

## Files

- `eda_helper/group_features.py`
- `tests/toolbox/test_group_features.py` (new)
- `docs/guide/`: new entries for group aggregates, and for lags and rolling windows, each
  stating its leakage rule

## Implements

D27 Q1, Q6, Q7; D26 Q5 (the deviation it reuses).

## Done when

- A Validation row's group mean is Training's; a planted later row never enters a window, and
  no window crosses a forward cut.
- Scaling along rows and along Units; memory flat as Units double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

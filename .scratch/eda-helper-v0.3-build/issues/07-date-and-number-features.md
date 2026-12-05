# Date and number features

Type: task
Status: open
Blocked by: 01, 02, G1, G2, G12

## What to build

The rote feature catalog itself, and its date and number features, in `features.py`.

- **The catalog** (D27, D01 Q34): per column type, each feature with its default (on, proposed
  by a check, or named), its leakage rule and its guide entry. It is the one table the Types
  form's "will get" column (30), explore's models step (15) and the search's stage 2 (38) read;
  08's and 09's features join it by their names.
- **Dates** (D27 Q2): month, quarter, week of year and weekend on, and hour when the column
  has times; days between two date columns for the pairs the person names (G2); holidays from
  a holiday table the person puts in the Study (G2's form), never from a network.
- **Numbers** (D27 Q3): v1's missing indicator above 1% missing, read, not copied; clipping at
  the 1st and 99th Training percentiles, proposed when outliers are flagged (G12); quantile
  bins, proposed for the linear models; splines, proposed when a linearity check fails (G12).
- **Fitted on Training rows only** (G1), with fitted values (bounds, bin edges, knots) a later
  run and `predict` replay.

## Files

- `eda_helper/features.py`
- `tests/toolbox/test_features.py` (new)
- `docs/guide/`: a new entry per feature (date parts, days between two dates, holidays,
  clipping, quantile bins, splines), each stating its leakage rule

## Implements

D27 Q1, Q2, Q3 (with G12), Q8 (the catalog the Types form reads); D01 Q34.

## Done when

- Each feature matches a worked value on synthetic data.
- A planted extreme in the Validation part leaves clipping's bounds and the bins unchanged.
- A holiday table in the Study is read; none is fetched.
- Scaling along rows and along columns; memory flat as columns double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

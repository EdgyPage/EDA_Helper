# Unusual rows

Type: task
Status: open
Blocked by: 01, 02, 03, 05, G2

Blocked by 03 for `steps_describe.py` and 05 for `segments.py`, in case the move below is
needed.

## What to build

D31 Q9 and Q10: finding unusual rows and saying how they differ, in `outliers.py`. Rows are
shown, never deleted.

- **The isolation forest** by default (Q9): scikit-learn's `IsolationForest` over every
  Predictor (categories as codes), 100 trees of 256 rows each; every Training row scored in
  chunks, O(n × 100 × log 256); the 1% of rows with the highest scores marked unusual.
- **Mahalanobis distance** on a robust covariance when named (G2): `MinCovDet` over the number
  columns only, fitted on a 200,000-row sample, O(m·p²) per step.
- **How they differ** (Q10): the unusual rows described by how they differ from the rest, as
  describe's groups are ("price above 9,000 in 71% of them, against 2% elsewhere"), through
  describe's own function (v02b-31). If that function lives in `steps_describe.py` (L4), it
  moves here to `segments.py` (L2), so both read one function.
- **Their row numbers**, for a Data packet table.

## Files

- `eda_helper/outliers.py`
- `eda_helper/segments.py` and `eda_helper/steps_describe.py`, only for the move
- `tests/toolbox/test_outliers.py` (new), and `test_segments.py`, `test_steps_describe.py`
  if the move is made
- `docs/guide/`: new entries for the isolation forest and for Mahalanobis distance on a robust
  covariance

## Implements

D31 Q9, Q10.

## Done when

- Planted outliers land in the top 1%; the description names the planted column first.
- Scoring in chunks keeps memory flat as rows double; scaling along rows.
- The guide entries and the description's sentence: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

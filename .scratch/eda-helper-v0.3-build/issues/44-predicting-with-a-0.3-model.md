# Predicting with a 0.3 model

Type: task
Status: open
Blocked by: 40

## What to build

D33 Q18 and D34 Q22 in `predict(path)` and its prediction table (v02b-44).

- **Replay** through 40's one function: rote features, encodings, interactions, reductions and
  the prior shift, chunk by chunk, never holding the whole file.
- **The interval** (D33 Q18): conformal intervals become the prediction table's one interval
  for every model; the column headers say they are prediction intervals.
- **Classes** get a `prediction_set` column (D33 Q18).
- **A `decision` column** from the threshold or the cost-weighted rule (D34 Q22), where the
  run had costs.
- **A level never seen** in Training gets the pooled interval, and `uncertain_because` says so
  (D33 Q18).

## Files

- `eda_helper/predictions.py`
- `tests/toolbox/test_predictions.py`

## Implements

D33 Q18; D34 Q22.

## Done when

- On the example's held-back rows, the intervals cover about what was promised, and each
  decision matches the card's threshold or rule.
- An unseen level gets the pooled interval and its reason.
- Scaling along rows; memory flat as rows double (chunked).
- The new columns and reasons: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

# Category encodings

Type: task
Status: open
Blocked by: 01, 02, G1

## What to build

The catalog's category, ordered and identifier features, in `encodings.py`.

- **Frequency encoding** always (D27 Q4), counted on Training rows.
- **Target encoding** in the Toolbox's own folds grouped by Unit, never scikit-learn's
  `TargetEncoder`, which cross-fits without Unit groups (D24): past 50 levels for every model
  (D27 Q4, D23 Q20); from 10 levels for kNN, naive Bayes and the linear SVM inside the search
  (D23 Q20, D25 Q2's stage 4).
- **Ordered categories** (D27 Q4): integer codes; threshold indicators by proposal.
- **Identifiers and text-like columns** (D27 Q5): length and prefix, by proposal only; an
  identifier itself is never a Predictor.
- One-hot encoding up to 50 levels with rare levels pooled, and missing as its own level, stay
  as v1 and 0.2 make them: read, not copied.

## Files

- `eda_helper/encodings.py`
- `tests/toolbox/test_encodings.py` (new)
- `docs/guide/`: new entries for frequency encoding, target encoding, ordered codes and
  threshold indicators, and identifier length and prefix

## Implements

D27 Q4, Q5; D24 (target encoding in Unit-grouped folds); D23 Q20.

## Done when

- A row's target encoding never reads its own Unit's Target (a planted Unit with one extreme
  value).
- Frequency counts come from Training rows only.
- Scaling along rows and along levels; memory flat as levels double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

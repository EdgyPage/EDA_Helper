# Class balance, calibration repair and row selection

Type: task
Status: open
Blocked by: 01, 02, G2, G4, G7

## What to build

The augmentation and row-selection variants, in `augmentation.py`, touching the Training part
only (D01 Q27).

- **Balanced class weights** for a class Target whose smallest class is under 20%, corrected
  by the closed-form prior shift on the logit scale (D22, D23 Q20, Q22).
- **The rare-class sample**: where the 200,000-row cap binds and a class is rare, a sample
  that keeps every rare-class row and weights the rest (D22, D23 Q20).
- **Only when named** (G2) or overnight (G4): random oversampling, and SMOTE and SMOTE-NC for
  the weak learners, built on scikit-learn's `NearestNeighbors` (D22). D22's Out list is never
  built.
- **Inside the folds**: resampling is redone inside Unit-grouped folds, never before them
  (D22's guardrails).
- **Calibration repair** (D23 Q22): after any resampling other than class weights, Platt's
  sigmoid fitted on the Training part's out-of-fold predictions, never on Validation; checked
  on Validation by G7's rule, returning both curves for 10's chart.
- **Fitting with the Split's stratum weights** when `suite.fit_weights` is "stratum" (D23 Q22).
- **Row selection, only when named** (D23 Q20, D01 Q28): fitting without the unusual rows (D31
  Q10, 19) or named years (G2); what is left out is returned for the Report and the Model card.
- **Real rows only** (D23 Q22): what the module returns marks synthetic rows, so every n, test
  and interval counts real rows.

## Files

- `eda_helper/augmentation.py`
- `tests/toolbox/test_augmentation.py` (new)
- `docs/guide/`: new entries for class weights and the prior shift, the rare-class sample,
  SMOTE and SMOTE-NC, and Platt's sigmoid; `docs/guide/calibration-curve.md` (both curves)

## Implements

D22; D23 Q20, Q22; D01 Q27, Q28; D31 Q10 (fitting without the unusual rows).

## Done when

- The prior shift brings a planted model's mean chance back to the real prevalence.
- No synthetic row lands in a fold's held-out rows, and none is counted in an n.
- Platt's sigmoid never reads a Validation row.
- Scaling along rows; memory flat as rows double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).

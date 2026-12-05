# Fills in the search, and iterative imputation

Type: task
Status: open
Blocked by: 03, G4

## What to build

D28's 0.3 part, in `missing_data.py`: fills as the search's stage-1 options.

- **Each fill choice as an option** (D28 Q13, Q14, D23 Q20, D25 Q2): the mean, the median or
  the mode for a number, missing as its own level for a category, each beside its missing
  indicator, kept only where it beats dropping rows on Validation.
- **Iterative imputation** (D28 Q17): an option only overnight (G4), on the 200,000-row
  sample, through scikit-learn's `IterativeImputer` behind its `enable_iterative_imputer`
  import at the floor version; `KNNImputer` stays out.
- **Counted as filled, never as observed** (D28 Q15), as 0.2's fills are (v02b-35).

## Files

- `eda_helper/missing_data.py`
- `tests/toolbox/test_missing_data.py`
- `docs/guide/filling-missing-values.md`, `docs/guide/iterative-imputation.md` (new)

## Implements

D28 Q13, Q15, Q17; D23 Q20; D25 Q2 (stage 1).

## Done when

- On a planted case, a fill that beats dropping rows is offered as kept, and one that doesn't
  is not.
- Iterative imputation runs at the floor and newest scikit-learn (CI's jobs).
- Scaling along rows and along columns; memory flat as columns double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).

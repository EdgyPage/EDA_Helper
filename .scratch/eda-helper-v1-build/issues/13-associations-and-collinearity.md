# Associations and collinearity

Type: task
Status: open
Blocked by: 01

## What to build

`eda_helper/associations.py`: one association matrix across column types, each cell labelled
with its measure (Pearson and Spearman for numbers, the correlation ratio η for a number and a
category, Cramér's V bias-corrected for two categories, the point-biserial for a yes/no column),
each with its interval, computed column by column from the cache.

`eda_helper/collinearity.py`: VIF as the inverse correlation matrix's diagonal, GVIF (Fox and
Monette) for categoricals, Belsley condition indices on scaled columns (never statsmodels'
unscaled condition-number warning as the verdict). The pruning Proposal: per collinear group,
drop the highest-VIF Predictor in turn until every VIF is under 10, those over 5 flagged, each
threshold shown with its source; the Decision may keep another member; never pooled into a
principal component; Target-blind.

## Files

- `eda_helper/associations.py`, `eda_helper/collinearity.py`
- `tests/toolbox/test_associations.py`, `tests/toolbox/test_collinearity.py`
- `docs/guide/` one entry per measure (each correlation, η, Cramér's V, VIF, GVIF, condition
  indices) and for pruning; Cramér's V's bias correction starts "source checked: no" (v1-29
  Q120)

## Implements

v1-10 (association measures; VIF, GVIF, Belsley; Target-blind pruning keeps inference valid);
v1-17 Accept B (one matrix, each cell labelled with its measure, Cramér's V bias-corrected; VIF
flags at 5 and 10 with sources) and Q84 (drop the highest VIF in turn under 10, the Decision may
keep another, no principal component).

## Done when

- Tests hold each measure against SciPy or a worked value, GVIF against a hand-computed case,
  the pruning order on a synthetic collinear group, and that the Target is never read.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries and the
  pruning Proposal's wording are what a user sees: the beginner reader reads them.

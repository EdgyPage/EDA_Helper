# Dimensionality reduction

Type: task
Status: open
Blocked by: 01, 02, G23

## What to build

D24 and D23 Q20: reduction variants, each kept later only where it beats the plain fit, in
`reduction.py`. Components are built inside the Training part's folds only (D01 Q30).

- **Cluster means** at a VIF over 10, for every model: each collinear group (from
  `collinearity`) becomes the mean of its standardized members, so names survive.
- **PCA, or FAMD for mixed columns** (numpy's SVD), at 90% of variance: for kNN, naive Bayes,
  the linear SVM, LDA and QDA; for the GLMs only at a VIF over 10 or past 100 terms.
- **A supervised projection**, cross-fitted in Unit-grouped folds: PLS for a number Target (as
  G23 settles), LDA's projection for three classes or more.
- **Loadings** returned for each component, for the Model card (D23 Q22, D01 Q30).

## Files

- `eda_helper/reduction.py`
- `tests/toolbox/test_reduction.py` (new)
- `docs/guide/`: new entries for cluster means, PCA and FAMD, and PLS and LDA's projection

## Implements

D24; D23 Q20, Q22; D01 Q30.

## Done when

- On planted collinear columns, cluster means keep their names and PCA keeps 90% of variance.
- No component reads a row outside its fold's Training rows (a planted Validation row leaves
  the loadings unchanged).
- Scaling along rows and along columns; memory flat as rows double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

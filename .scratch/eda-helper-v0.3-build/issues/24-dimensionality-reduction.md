# Dimensionality reduction

Type: task
Status: resolved
Blocked by: 01, 02, G23

## What to build

D24 and D23 Q20: reduction variants, each kept later only where it beats the plain fit, in
`reduction.py`. Components are built inside the Training part's folds only (D01 Q30).

- **Cluster means** at a VIF over 10, for every model: each collinear group of at least two
  numeric Predictors (from `collinearity`) becomes the mean of its standardized members, so
  names survive. Mixed, categorical and singleton groups keep their original columns.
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

- **Tests phase.** The module seams cover eligible variants, a fit on explicit Training
  positions, replay of the frozen fit and supervised fitting with an explicit Unit fold
  count. The clustered numeric test uses groups from the existing Training collinearity
  Proposal. The PCA and FAMD cases have worked variance and score expectations. Both
  supervised methods are checked for useful projections, complete Unit exclusion and
  unchanged loadings when the held-out or future rows change. Loadings retain the source
  Predictor names and the category levels used in FAMD.
- **Growth checks.** The actual PCA fit takes 250,000 and 500,000 Training rows at eight
  columns, and eight and sixteen columns at 50,000 Training rows. The row test traces
  fitting allocations with a 1 MiB working batch budget, excluding the supplied columns
  and row positions and the separate replay output. A score-distance check depends on
  the last of 500,000 Training rows and distinguishes a fit stopped at 200,000.
- **Red verification.** The focused `--full -n 0 -p no:cacheprovider` run reached 30
  expected failures for the three reduction entry points missing from the stub. Ruff
  and the whitespace check passed. The 252-line test file reverse-checks against the
  frozen `.pytest_cache/v03-tests-phase.diff`, SHA-256
  `f90a62ccbb2f6ffbab96016a28c4bf13ff424750a9fed5329a946cad1368a1e3`.
- **Implementation.** An explicit set of Training positions fits the scales, level shares
  and component weights. Replay scores the supplied positions in order. Cluster means
  average only Training collinearity groups with at least two number Predictors and leave
  other Predictors in their original units. A category used in a projection must be present in
  its fitting rows to get a score at replay. PLS accepts a requested component count
  (one if unspecified). LDA uses up to the class count minus one. Supervised Unit folds
  need an explicit fold count and fit once per fold. The Model card can read the score
  weights by component, Predictor and level from the fit. Explore integration belongs to 38.
- **PCA fit measurements.** On Windows with the repository development environment, the
  shared scaling helpers timed the fit after preparing numeric Series and row positions.
  The seed was 24 and the working batch budget was 1 MiB. At width eight, 250,000 to 500,000
  rows took 0.0377 s to 0.0696 s (1.84×), and fit-only traced peaks were 807,495 to 807,463
  bytes. At 50,000 rows, eight to sixteen columns took 0.00731 s to 0.01636 s (2.24×) with
  traced peaks of 807,335 to 908,604 bytes (1.13×). These are fit allocations reported by
  `tracemalloc`, excluding input data, row positions and the separately returned replay
  scores. Reproduce with `.venv/Scripts/python -B -m pytest tests/toolbox/test_reduction.py
  --full -n 0 -p no:cacheprovider -rP`. The tests use `scaling`; the four absolute peaks can
  be read with its `_peak_bytes_of` on the corresponding `_pca_fit_at` calls.
- **Work by input shape.** Numeric fitting scans the columns a batch at a time. Cluster
  means only need those scales for their members. With `n` fitting rows and `q` terms after
  category expansion, PCA and FAMD accumulate a `q`-by-`q` cross-product table in
  O(n·q²) work, then decompose it in O(q³). The wider timing is an observation at eight and
  sixteen terms. PLS also accumulates Predictor–Target products and then deflates the
  small matrices once per component. LDA first accumulates class centers, then makes a
  within-class cross-product pass. Its centers add storage proportional to classes times
  terms. Supervised fitting repeats this work per fold and the Unit splitter uses row
  positions proportional to Training rows. The working byte budget bounds row batches
  while the cross-products and named loadings grow with the number of expanded terms.
  Replay's output grows with the requested rows times the retained components.
- **Numerical checks.** With 389 rows and eight number Predictors, two batch sizes (700 bytes
  and 1 MiB) gave PCA, three-component PLS and LDA scores agreeing within 1.4e-13. PLS agreed
  with scikit-learn's three-component regression scores after allowing for axis sign and
  population versus sample standard deviation. The 90% boundary, extreme finite numeric
  values and an unfamiliar scored category level were checked directly. The five guide
  sources render with their anchors. The release build regenerates the shipped Guide page.
- **Green verification.** The reduction tests and repo guards passed together with
  `--full -n 0 -p no:cacheprovider` (1,323 passed). A targeted rerun of the reduction,
  Standards, one-way and Guide checks passed after preserving exact integer category labels
  in the named loadings (549 passed). Ruff, the whitespace check and the frozen tests-patch
  reverse check passed.
- **Review fixes.** Exact category codes supply Training counts, and numeric rows with
  nonfinite scores return missing scores. PCA treats differences at the 90% boundary within
  floating-point tolerance as equal. The fit checks expanded term and class matrix sizes
  before dense allocation, with a 256 MiB estimate for the matrices, solver and loadings.
  A 12,000-level FAMD refusal used 961,695 traced bytes. LDA ranks directions by the share
  of total spread between class centers, which preserves perfect separation when a direction
  has no within-class spread. On a planted full-rank five-class case, the four directions
  matched the subspace from SciPy's generalized Fisher eigensolver. The supervised folds
  take Unit codes grouped as in the Split.
- **Cluster mean decision and handoff.** The 2026-12-08 map decision keeps the original
  columns for mixed and categorical groups. A singleton also keeps its original column.
  Only an averaged group produces a named component and loadings. A fit with empty
  `components` adds no candidate for 38. Two regressions using actual collinearity
  Proposals failed before the fix and passed afterward.
- **Focused verification after review.** The frozen tests and separate regressions passed
  together with `--full -n 0 -p no:cacheprovider -rP` (41 passed). In the isolated run the
  timing ratios were 1.94× for 250,000 to 500,000 rows at eight terms and 2.38× for eight
  to sixteen terms at 50,000 rows. The corresponding fit-only traced peaks were
  808,090 to 806,058 bytes and 804,898 to 912,336 bytes. The combined reduction, Guide and
  repo guards run passed (599 passed, 3 deselected). Ruff, whitespace and the frozen patch
  hash and reverse checks passed.
- **Beginner reader.** The [reader report](../reports/24-beginner-reader.md) is linked here.
  The Guide states conditional search rules and shows how mixed groups keep their original
  columns. PLS describes number and category contributions separately. LDA compares
  prediction performance with the plain fit on Validation. The refusal and Guide name
  the fit memory limit and the Predictor category levels that add terms. The regression,
  Guide, wording and Standards checks passed after the edits (604 passed). The stage's
  integrated verification belongs in the build map.

### Rows for the one-function table

| Task | The one function |
| --- | --- |
| Which reduction variants a model can try | `reduction.reduction_choices` |
| Fitting a Predictor reduction on specified Training rows | `reduction.fit_reduction` |
| Fitting supervised Predictor reductions in Training Unit folds | `reduction.reduction_folds_of` |

### For CHANGES.md

- Added Training-fitted cluster means, PCA and FAMD, plus PLS and LDA projections fitted in
  Unit folds. Each reduction stores the named loadings and parameters to score later rows.

# Markov blankets and the Gaussian graphical model

Type: task
Status: resolved
Blocked by: 01, 02, G8

## What to build

The graphical models that need no drawn graph to fit, in `graphical_models.py`.

- **IAMB** (D21 Q5): the Target's Markov blanket found from the data, on `graph_data`'s
  `partial_correlation` and its threshold, over the cross-product table, on Training; each
  member measured again on Validation with its strength and interval.
- **The drawn graph's blanket** (D21 Q5): from a Causal graph, the Target's parents, children
  and the children's other parents; the three lists (in both, only in the graph, only in the
  data) and the sentence "the data and the drawn graph agree on 5 of 7; the data finds a link
  the graph lacks between X and the Target (0.06, 0.05 to 0.07)".
- **A found child of the Target**, by G8's rule, for 16's warning and Proposal.
- **The blanket as a Predictor list** for the search's stage 4 (D21 Q5, D25 Q2).
- **The Gaussian graphical model** (D21 Q8): scikit-learn's `GraphicalLassoCV` over the number
  columns on normal scores, on a 200,000-row Training sample, its penalty chosen by 5-fold
  cross-validation grouped by Unit; its edges with their partial correlations (02's record);
  an edge claims only "related once every other number column is adjusted for".

## Files

- `eda_helper/graphical_models.py`
- `tests/toolbox/test_graphical_models.py` (new)
- `docs/guide/`: new entries for the Markov blanket and for the Gaussian graphical model

## Implements

D21 Q5, Q8; D01 Q25.

## Done when

- On a planted chain with a collider, IAMB finds the blanket, and G8's rule names the child.
- The three lists and the sentence match a planted disagreement.
- `GraphicalLassoCV` recovers a planted sparse structure; its folds keep each Unit in one fold.
- Scaling along rows and along columns; memory flat as rows double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase exercised `markov_blanket_of` and `blanket_comparison_of` through the Training collider, a proxy removed during shrink, a below-threshold link, changed Validation and a drawn disagreement. `gaussian_graphical_model_of` uses a signed sparse chain, held-out perturbation, the 200,000-row Training sample and five Unit-grouped folds. Scaling doubles 250,000 to 500,000 rows for both fits and checks flat peak memory. Width doubles 8 to 16 Predictors on 24,000 rows for IAMB and 4 to 8 number columns on 16,000 rows for the Gaussian graphical model. The narrow full run collected ten tests and all failed at the missing methods.
- Implementation ran `.venv/Scripts/python -B -m pytest tests/toolbox/test_graphical_models.py
  --full -n 0 -rP -p no:cacheprovider` with the dev venv interpreter. All ten passed. Width growth
  was 1.87× for IAMB and 1.06× for the Gaussian graphical model on the tests-phase workloads.
  Doubling the rows from 250,000 to 500,000 gave 0.68× for IAMB after cross-product construction
  and 1.18× for the graph fit after the sample cap. Both Python allocation peaks passed the
  shared flat-memory bound. These are local ratios on the planted structures.
- With P candidate Predictors, IAMB's forward pass makes at most P(P+1)/2 partial-correlation
  calls. The shrink, marginal check and Validation read each use at most P calls. Child
  checks add at most P(P−1), and each call reads a submatrix of the cross-products. As the
  adjustment set grows, its basis width drives the eigendecomposition cost and temporary
  matrix size. No partial-correlation call reads the raw rows.
- The graphical model fits at most 200,000 rows. With M sampled rows and P number columns,
  it checks completeness in O(MP), spends O(PM log M) on ranks, holds one M-by-P score
  matrix, and stores five pairs of Unit fold indices. The covariance work grows with the
  fitted row count and the square of the width. Coordinate descent work also depends on
  the width, candidate penalties and convergence. Folds run serially. The result shows
  its sampled Training population, actual complete row count, columns and penalty. It
  carries a reason where fewer than two varying columns or five Units are available.
- A tied-rank probe matched `graph_data._ordered_plan` and the expected ranks, and a
  four-Unit probe skipped fitting. The first implementation had the rank/(n+1) transform
  in two places because `graph_data._ordered_plan` also computes bins.
- Scoped Ruff, One Way, row-loop and registry checks passed (88 pytest checks). The Guide
  checks passed (434). The frozen patch reversed cleanly in check mode for the tests file.
- Review fixes reuse IAMB's first Training measurements to classify marginal links for the
  child check. Shrink and Validation still use at most P calls each. The drawn blanket walks
  the graph's Nodes in their order and keeps the first occurrence of each column.
- The Gaussian graphical model skips when a number column is constant in any fold's fitting
  rows, or when the chosen penalty lacks a finite mean score across the five folds. The
  planted 200-row data put all variation in one of five Units. The pinned estimator produced
  only non-finite mean scores in the reviewer's layout. With Fortran-order scores it could
  also produce fragile finite numbers from rounding a fold's mathematical zero variance.
  The fold check reads one column at a time in each already constructed fold. Separate
  regressions cover the planted Unit split and a fitted estimator returning an unscored
  penalty. The frozen grouped-fold fixture now supplies the estimator's `cv_results_` test
  attribute. A prefix comparison against the frozen patch found no other edits to existing
  tests or assertions.
- Review authorized the small `graph_data.py` extraction so the row-table binning and
  graphical model share the normal-score conversion. A direct test holds its tied ranks.
  This is a separable refactor with the `graph_data.py` threshold predicates, reusable before
  the ticket's own methods.
- A local probe used `tests/toolbox/scaling.py`'s `_fastest_seconds_of` and `_peak_bytes_of`
  on the ticket's existing synthetic jobs. Below the cap, the four-column graphical model
  took 0.1193 s at 50,000 rows and 0.2021 s at 100,000 rows (1.69×). IAMB's peak at 24,000
  rows grew from 49,760 to 52,543 bytes with 8 to 16 Predictors (1.06×). The graphical model's
  peak grew from 2,642,411 to 4,220,322 bytes with four to eight columns at 16,000 rows (1.60×).
  These are peaks of Python allocations after constructing the synthetic inputs. The score
  matrix itself holds up to 64,000,000 bytes at 200,000 rows by 40 columns, before fold indices,
  rank buffers and the serial solver's current fold copies. Memory grows with width.
- The shared `stated_sample` on pinned NumPy has a population-dependent dense selection
  path. For a 200,000-row draw, isolated peaks were 3.60, 5.60 and 9.60 MB from 250,000,
  500,000 and 1,000,000 input rows. The peak reached 81.60 MB below the 10,000,000-row
  switch, then was about 3.70 MB at 10,000,000 and 40,000,000. The fit and scores are capped
  by the sample size. The existing capped-fit scaling check measures the full path and
  passed at its tested sizes, with the fit dominating its peak there. This ticket keeps
  the shared sampler and existing seeded selection behavior. A replacement at the shared
  seam would need reproducibility and allocation checks across the supported NumPy versions.
- The final review-fix run of `test_graphical_models.py` and `test_graph_data.py` with
  `--full -n 0 -rP -p no:cacheprovider` passed all 41 checks. Width ratios were 1.95× and
  1.57×. Above the cap and after table construction, row ratios were 1.16× and 1.08×,
  respectively. Both flat-peak checks passed. Standards, One Way, row-loop, registry and
  Guide checks passed (526), and scoped Ruff and `git diff --check` passed.
- The Standards and Spec reviews are addressed above. The
  [beginner reader report](../reports/12-beginner-reader.md) prompted a table-construction
  example, column and Unit alignment, and explanations of sample counts and skipped folds.
  The comparison explains its count and distinguishes Training selection from the Validation
  strength and interval, including weak or unavailable Validation measurements. The Guide
  describes graph edges as fitted associations. No Workflow calls these methods yet.
- Post-wording, the ordinary `-B -m pytest -p no:cacheprovider` suite passed 6,316 tests,
  with three skips for the pinned SciPy release and unavailable Windows alias privileges.
  Scoped Ruff and `git diff --check` passed. The drift ledger has no open items.
- The final serial `--full` run across the two graph test files and the Guide passed 474
  tests. IAMB grew 2.12× with width and 0.92× with rows after table construction. The
  Gaussian model grew 1.56× with width and 1.21× with rows above the cap. Both flat-memory
  checks passed.
- The remaining check is the existing 30-column graph search's fixed local 0.5-second
  bound. While other local suites were active, the search took 0.984 seconds in the
  grouped run and 1.101 seconds when rerun as the sole test in its pytest process.
  The same single test using `graph_data.py` from base `e635329` took 1.066 seconds.
  The base and updated search recovered the same planted column skeleton and Node links
  and stayed within the table-build bound. The test and its timing limit are unchanged.

### Rows for the one-function table

| Choice | The one way |
| --- | --- |
| Put present values on the normal scale by rank, with tied values taking their mean rank | `graph_data.normal_scores_of` |
| Compare a partial correlation with its own threshold only when measured | `graph_data.PartialCorrelation.reaches_threshold` and `falls_below_threshold` |

### For CHANGES.md

- Find a Target's Markov blanket on Training, measure its links on Validation, and compare
  it with a drawn Causal graph. Estimate an undirected graph of number columns on a capped
  Training sample, with its penalty chosen using Unit-grouped folds.

# Unusual rows

Type: task
Status: resolved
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

- Tests phase. Exercise `outliers.unusual_rows_of(table, predictors, training, seed)` with
  `training` a row-aligned Boolean mask. The result carries selected zero-based positions in
  the input's original row order convention, independent of pandas labels, and the contrast
  table with `column`, `group median`, `rest median` and the percentage `description` shared
  with Describe. `method="mahalanobis"` names the robust method and `chunk_rows` allows
  parity checks. The existing Describe columns remain available. The top-share example uses
  exactly 400 Training rows with a clear cutoff. Rounding, ties and missing-value handling
  are unspecified in D31 and the tests leave those decisions open.
- Performance checks. On 250,000 and 500,000 numeric Training orders, measure time at
  12 Predictors and working allocation at 40 Predictors with 4,096 rows per scoring batch.
  Subtract the necessary selected-row output and allow row-sized vectors for membership and
  per-column evidence. The test detects growth from holding an eager wide scoring matrix.
  The cap check intercepts the 200,000-row sklearn fit and runs the estimator on a small
  subset there. The foreground case runs the actual robust fit and checks the planted rows.
- Red at `20ad4b0`. Run `pytest --full -n 0 -p no:cacheprovider` on `test_outliers.py` and
  `test_steps_describe.py` with `-k "outliers or the_row_groups_split"`. Seven outliers tests
  fail on the missing entry point and the Describe test fails on the missing description.
- Implementation. The result keeps original zero-based positions in table order. It scores
  complete Training rows, rounds the selected 1% up, and uses table order to break score ties.
  `fit_samples` records each draw in eligible Training order with its size, method and seed.
  With at most 256 eligible rows, one every-row draw applies to all 100 trees. Above 256,
  each tree gets an independent draw of 256 without replacement from the entire eligible
  population. The draws and resulting splits can differ from a single eager sklearn fit with
  the same seed. Taking the mean of the trees' log scores before exponentiating recovers
  the forest score from the mean adjusted path length. An in-memory check on the same 100
  trees and 150 scored rows matched sklearn's forest scores within 4.45e-16.
- Implementation. The shared contrast keeps Describe's measure order and both median
  columns. It compares numeric cuts or category levels by the gap in percentage points.
  Unusual-row evidence puts the biggest gaps first. The robust method uses only numeric
  Predictors and explains when there are too few rows for the fit or its covariance is
  singular.
- Verification. Run `pytest --full -n 0 -p no:cacheprovider -rP` on `test_outliers.py`,
  `test_steps_describe.py` and `test_segments.py`. All 113 tests passed on Windows.
  Runtime with 12 numeric Predictors grew 2.27× from 250,000 to 500,000 rows, against
  a 2.5× bound. Working allocations with 40 numeric Predictors and 4,096-row scoring
  batches were 9.3 and 17.6 MiB after subtracting the selected rows' array, against a
  permitted increase of 11.4 MiB. The scaling tests construct their inputs before
  measuring. Ruff and the 827 repo checks for standards, offline code, and the guide
  passed. Both new guide entries rendered from their sources.
- Review fixes. Reuse number and category columns as saved in the Clean dataset,
  including the category's level codes. Each categorical contrast holds counts for
  one column's levels and temporary positions for its scored rows. The supplied
  table retains its category code arrays and level indexes throughout. The encoded
  scoring matrix is capped at 1 MiB and 4,096 rows by default, with a one-row
  minimum. A caller can set a smaller row limit. Scoring also holds one score per
  eligible Training row. At fit time, forest draws use at most 256 rows apiece
  and robust covariance reads at most 200,000 sampled rows.
- Review fixes. Derive each tree's row and split randomness from the run seed and
  its draw number. For the row draw, combine two 32-bit words in the recorded
  sample seed. The third word is the seed scikit-learn accepts for the tree.
  Robust covariance fits and scores with one scaling learned from the Training
  sample when number ranges need conditioning. It returns an unranked result
  when the fit's covariance is singular. Tiny numeric cuts use a decimal literal
  in the contrast sentence. Invalid method names and scoring batch sizes use the
  Toolbox refusal.
- Review verification. The scoped `--full` run passed all 124 tests. At 12 numeric
  Predictors, going from 250,000 to 500,000 rows took 1.97× as long. At 40 numeric
  Predictors, the working peak went from 9.3 to 17.6 MiB. With 18,000 rows and
  18,000 category levels per Predictor, increasing width from four to 32
  Predictors raised the measured peak from 1.9 to 2.1 MiB. The inputs were
  already loaded when tracing began. Regressions verify the encoded batch cap,
  unchanged Training results when held-out values change within the same saved
  levels, stable robust rankings across unit changes, a truly singular fit,
  tiny numeric cuts and invalid-option refusals. Ruff and all 827 targeted
  repository checks passed. The frozen tests and ticket prefix were verified.
- **Beginner reader.** See the [reader report](../reports/19-beginner-reader.md). Both
  entries identify the callable, and the Mahalanobis entry describes its future Workflow
  use. The docstrings explain the Training mask, fit sample positions, table positions,
  and Describe's medians and percentage comparisons. The forest Guide explains repeated
  rows across draws, and the notes explain why a run could give no ranking.
- **Finish checks.** The ordinary suite passed 6,468 tests with three environment
  skips. Ruff passed. All frozen hunks in the two test files and the ticket matched
  the original tests-phase patch.

### Rows for the one-function table

| Task | The one function |
| --- | --- |
| Describing how one set of rows differs from the rest, with medians and shares | `segments.row_group_contrasts_of` |

### For CHANGES.md

- Find unusual Training rows with an isolation forest or a named robust Mahalanobis
  distance. Keep their original positions and describe how their Predictor values differ
  from other scored Training rows. Describe's row groups use the same percentage comparisons.

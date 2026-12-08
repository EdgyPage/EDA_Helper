# Understanding a model: the methods

Type: task
Status: resolved
Blocked by: 01, 02

## What to build

D32 Q13 to Q15 in `understanding.py`: what a model leans on, how its prediction moves, and
whether more rows would help. Each claim is about the model, never the world.

- **Permutation importance** (Q13), the one function for it: for every fitted model, the
  closed-form ones too, on a 20,000-row Validation sample with 5 repeats; each Predictor
  permuted as a whole column (all of a category's terms together), never one term; each
  collinear cluster (from `collinearity`) also permuted together; the drop in the model's main
  score with a Unit-resampled interval; "together they matter; alone each looks small" where a
  cluster shows it; worded "the model leans on X", never "X drives the Target". 22 moves 0.2's
  Model card importance (v02b-38) onto it.
- **Model curve data** (Q14), as 02's record: the model's average prediction over 20 points
  from the Predictor's 5th to 95th percentile on a 2,000-row sample, and 50 ICE lines.
- **Learning curves** (Q15): a model refitted at 12,500, 25,000, 50,000, 100,000 and 200,000
  Training rows, each scored on Validation with its interval, and the sentence reading the last
  step: "doubling from 100,000 to 200,000 rows improved the median miss by 0.3 days (0.1 to
  0.5): more data may still help", or "no measurable gain from more rows" when its interval
  crosses zero.

## Files

- `eda_helper/understanding.py`
- `tests/toolbox/test_understanding.py` (new)
- `docs/guide/permutation-importance.md` (rewritten to D32 Q13); new entries for partial
  dependence and ICE (the model curve) and for learning curves

## Implements

D32 Q13, Q14, Q15.

## Done when

- A planted Predictor the model ignores scores near 0; two planted collinear Predictors show
  the cluster sentence.
- A category's terms are permuted together (a test counts the permuted columns).
- The learning curve's two sentences each come from a planted case.
- Scaling along Predictors and along rows; memory flat as Predictors double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

### Implementation

- Importance uses the Model library's prediction functions, the leading leaderboard measure
  (median miss for numbers and AUC for yes/no), and the whole-Target log loss for classes.
  Each Predictor or fitted collinear group gets a separate Unit bootstrap. Within each draw
  the baseline and all five shuffles use the same Unit counts and Split weights.
- The numeric model curve uses the full complete Validation range for the two percentiles,
  and samples once for the predictions. Its shared record holds a scalar prediction at
  each grid value. For 22 and 32, skip or decline plots that need a category axis or a
  multiclass probability selection. The record and Graph request have no rule for either.
- Learning points offer nested Training samples and use independently resampled Validation
  scores. They share the preprocessing already prepared from the full Training part, such
  as fills and pooled levels. The last-step interval compares the later and earlier models
  on the same Validation Units in each draw. Pass the Target's stated unit when available.
- For 22, move Model card consumers off `suite_models.permutation_importances_of`, then
  remove the older singleton-only algorithm. Pass the collinearity pruning Proposals'
  `columns` as the clusters. Importance keeps only members used in the fit, then drops
  singletons and duplicate groups. The fit and prediction machinery belongs in the Model
  library. Its `ModelRows.predictors` annotation accepts a read-only Mapping so a prediction
  batch can read donor columns on demand. The legacy importance function still builds a
  fixed dictionary per shuffle until 22 moves its callers. This narrow type change in
  `suite_models.py` is the seam for 18 and 22.

### Review fixes

- Spec, failed rungs. Expected fit failures get a warning with the Training size and the
  fitter's reason. The next size still runs. The real QDA regression gives the smaller
  sample one rare-class row and checks that the 25,000-row score is still reported.
- Spec, model caps. If the original fit's Sample describes the same complete Training
  population and its size matches the fit's row count, the planned sizes stop at that
  cap and any duplicates are removed before fitting. The real kNN test observes exactly
  two fits, at 12,500 and 20,000 rows, and checks that the second contains every row of the
  first. Where the Sample cannot establish a cap, the method offers the stated sizes
  until a fit uses fewer rows than offered, then reports the actual count with a warning.
  That fit may have sampled again, so membership in the previous fit is uncertain.
- Standards, prediction batches. Importance, model curves and learning scores use the
  same width-bounded prediction path. It uses the Model library's design terms and covers
  one-column-per-Predictor models and class outputs as well. The Mapping is aligned with
  batch-local Targets, Units, weights, part codes and fill flags. A real weighted OLS model
  with a 12-level category checks predictions, scores and intervals across boundaries forced
  down to 20 rows per batch, and checks alignment inside the prediction adapter.
- The capped 250,000-to-500,000-row test was appended alongside the regressions. It holds
  width at four and checks the same 20,000-row sample, 21 calls and 420,000 predicted rows
  at both sizes. All 240 original tests-phase lines were verified against the frozen patch's
  Git blob `4ebba1cd7240da51017105b8639be85348a3e311`.

### Performance evidence

Run `.venv/Scripts/python -B -m pytest tests/toolbox/test_understanding.py --full -n 0 -rP -p no:cacheprovider`.
The frozen scaling fixture uses a constant-width prediction adapter, 40 Units and 40
resamples to isolate the importance calculation. After review, doubling Predictors from
4 to 8 at 2,000 Validation rows took 1.57 times as long. Doubling Validation rows from
2,000 to 4,000 at 4 Predictors took 1.50 times as long. Both held the other dimension fixed.

Instrumenting the same fixture's `predict_first` at the model boundary counted 21 to 41
prediction calls and 42,000 to 82,000 predicted rows for the width change. The row change
kept 21 calls and increased predicted rows from 42,000 to 84,000. At width 4 with the
Validation population doubled from 250,000 to 500,000, both runs had a 20,000-row sample,
21 calls and 420,000 predicted rows. The capped scaling regression using those populations
and the same fixture took 0.93 times as long at the larger size. The work
counts follow from one original pass plus five per Predictor or cluster, split into batches
when the encoded width requires it. A model that computes over the full design can also
cost more per pass as its own width grows.

After review, with 8,000 Validation rows, doubling from 24 to 48 Predictors increased the
traced working peak from 3,647,939 to 3,651,440 bytes (1.001 times), from
`scaling._peak_bytes_of` with the same fixture and data generation outside the measurement.
This measures the importance work with that adapter. Actual prediction designs are
batched using their encoded width and the shared design cell limit. The scoring step keeps
one group's predictions or score functions at a time, and the Unit resampling engine bounds
each batch of weights.

### Builder checks

- All 9 frozen Toolbox tests passed with `--full`. Ruff, the tests-phase reverse patch,
  and `git diff --check` passed.
- The broader repo check flagged two guide entries for using "average". After changing
  the wording to "mean", all six targeted checks across the three guide entries passed.
- After review fixes, all 13 ticket Toolbox tests passed with `--full`. The 593 focused
  repo checks passed across the guide, registry, tree standards, row loops, scaling marks
  and planning-reference files. Ruff passed.
- After the reader edits, the serial `--full` run of the understanding and two Guide test
  files passed all 449 tests. The ordinary repository run passed 6,335 tests with 3 skips
  using three workers. One skip depended on the installed SciPy version. Two required
  a Windows privilege for creating filesystem aliases. Ruff and the frozen blob check passed.
- An optional expanded serial run flagged the existing numeric
  `test_the_scores_at_250_000_rows_take_at_most_twice_their_time_before` case. Its local limit
  is 94.2 seconds. Other test invocations were running concurrently. The benchmark calls
  `validation_scores_of`, whose computation is unchanged. The optional run was stopped
  while still running older SVM scaling checks, and the console emitted no final traceback
  or elapsed time for the flagged case.
- On synthetic numeric data, the real OLS and gradient boosting models each refit at
  12,500 and 25,000 rows and reported a paired last-step interval. A weighted class
  prediction check exercised both AUC and multiclass log loss. Splitting prediction into
  smaller batches preserved both the estimates and their intervals.

### Beginner reader

The [reader's report](../reports/14-beginner-reader.md) covers the methods and Guide.
The Guide now uses orders to explain the paired interval, explains preset sizes and
model limits, names the direction of each score and says which preparation each fit
reuses. The last-step reading names the Training sizes, Validation measure and interval.
The model curve refusal gives the specific reason, and the Guide presents substitution
as one possible explanation for group importance. Tickets 22 and 32 own the Workflow
wiring and its reader checks.

### Rows for the one-function table

| What is done | The one function |
| --- | --- |
| Model reliance from whole-Predictor and collinear-group permutations on Validation | `understanding.permutation_importances_of` |
| The mean and individual prediction lines when a number Predictor varies | `understanding.model_curve_of` |
| Validation scores at increasing Training sizes and the paired last-step change | `understanding.learning_curve_of` |

### For CHANGES.md

- Measure how a fitted model leans on each Predictor or group of overlapping Predictors,
  with intervals from Validation Units. Read how predictions move in a model curve and
  how much the Validation score gains from more Training rows in a learning curve.

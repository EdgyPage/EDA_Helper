# 26: Permutation importance predicts each changed row once

Type: task
Status: resolved
Blocked by: 25

## What to build

From [05's findings](../research/05-profiling.md). A pure speed-up: every output stays the
same, held by the byte check ([D08](../decisions.md#d08---the-byte-check-is-the-gate)).

- **Why it repeats.** `understanding.permutation_importances_of` predicts every sampled
  Validation row 5 times for each Predictor and collinear cluster, each time with a donor
  row's values in the changed columns. A row whose donor holds its own values is the
  baseline row, already predicted; and over a group's five shuffles a row given the same
  donor values again is predicted again. At 2,504 orders, of the 4.72 million rows importance
  predicts for the final fits, 21.5% equal the baseline and 2.82 million (60%) are distinct
  changed rows (`research/05/probe_rows.py`): Predictors such as site, channel, priority and
  items hold few values.
- **Which models.** The reuse gives the same bytes only for a model whose prediction of a row
  reads that row alone. `probe_rows.py` predicted each fit's sample whole, reversed, in
  batches of 37 and rows alone: gradient boosting, the random forest, the shallow tree, kNN
  and naive Bayes gave the same bytes every way; the BLAS-backed ones (OLS, the GLMs, the
  quantile regressions, elastic net, logit, LDA, the linear and kernel SVMs, the Bayesian
  network's regression) did not, their last bits moving with the batch. Those are cheap to
  predict; the row-independent ones are the costly ones (kNN, boosting, the forest: 53 of the
  62 minutes of predictions at the default scale).
- **The change.** For a row-independent model (a stated set of Model library rows, each held
  by a test like `probe_rows.py`'s), each group draws its five donor permutations as today
  (the same generator calls in the same order), then predicts each distinct (row, donor
  values) once, in one call, and builds each shuffle's predictions from those and the
  baseline. Every score, interval and seed follows as today. Other models are unchanged.
- **What it buys.** `research/05/probe_reuse.py`, every row-independent final fit at 2,504
  orders: 2.09 million prediction rows become 1.25 million (60%), the prediction seconds 120
  → 56, every importance table the same to the byte. At the default scale about 40% of kNN's,
  boosting's and the forest's 53 minutes of importance predictions: about 20 minutes.

## Files

- `eda_helper/understanding.py` (`permutation_importances_of`, `_predictions_with`).
- `eda_helper/suite_models.py` or `eda_helper/rules.json`: where a Model library row states
  that it predicts row by row, if it is a property of the row.
- `eda_helper/guide.html` rebuilt with `tools/build_guide.py` if its sources change.
- `eda_helper/report_explore_leaderboards.py`, only the inherited 28 refusal rendering
  failure found in the nearby suite. The maintainer will commit that correction separately.
- `tests/toolbox/test_understanding.py`: the tables equal today's, byte for byte, for each
  row-independent model; each such model's predictions are the same bytes alone and in any
  batch (a test per model, so a library update that breaks it fails loudly).
- This ticket.

## Done when

- The byte check passes against the ticket's base.
- A test counts the rows importance predicts: each distinct changed row once.

## Comments

- [Beginner reader](../reports/26-beginner-reader.md). The three docstrings now say
  that predictions keep the original sample order, that the seven-class limit applies
  to both gradient boosting and naive Bayes, and that the multinomial Logit warning
  uses `MOST_CLASSES`. The existing claims about intervals, plain fits and random
  forests await user review in [66](66-the-beginner-readers-stops.md).

- Review fixes, Standards and Spec (D07, D08). On scikit-learn 1.5.2, the 16-Predictor
  kNN fixture with ties reproduced a change in `x0` importance from 0.010610535279533262
  to 0.009414440899659926. Reuse now requires a fitted KD tree or ball tree. Brute force
  and any unknown search keep the original batches, including when scikit-learn does
  not expose its private `_fit_method`. The estimator and its settings stay unchanged.
- Review fixes, Spec (D07, D08). With NumPy 2.1.3 and scikit-learn 1.5.2, the
  `multiclass_rows` fixture (512 Training, 83 Validation, five Predictors) matched whole
  and single-row predictions for two through seven classes. At eight classes, 247
  gradient boosting probabilities and 40 naive Bayes probabilities differed. Both also
  differed at ten. These two rows allow reuse up to seven classes, including number
  Targets for boosting. This measured boundary depends on the libraries. The test at
  seven checks all 83 single rows, reversed order and batches of 37. At eight classes
  and for both kNN fallbacks, tests compare prediction batch shapes, prediction bytes,
  importance and interval bytes with the same fit given five full shuffles. Each fit's
  Model library rule runs once before any group is shuffled.
- Review fixes, Standards. In `test_importance_reuse_scales_with_rows_and_width`, one
  cluster grew from 8 to 16 Predictors at 16 total, 4,000 Validation rows, 240 Training
  rows, 40 Units and 40 resamples. With constant-width prediction, the whole importance
  call took 1.07× as long. Peak allocation passed the 1.5× bound. A separate reading
  with `scaling._peak_bytes_of` on the same jobs gave 2,644,632 and 2,632,088 bytes.
  All 17 targeted cases in `test_understanding.py` passed with
  `--full -n 0 -p no:cacheprovider -rP` (the three tests below, the seven-class test
  and the three `test_importance_preserves_batches_for_*` tests). Ruff passed.
  Rebuilding the guide changed only its source fingerprint.

Rows for the one-function table

| Task | The one function |
| --- | --- |
| Whether a fit's predictions can be reused across batches | `suite_models.ModelRow.predicts_independently` (0.5's 26) |
| The class limit for reusing gradient boosting and naive Bayes predictions | `suite_models._within_batch_independent_classes` (0.5's 26) |
| Predictions for each shuffle of one Predictor or cluster in sample order | `understanding._shuffled_predictions` (0.5's 26) |

- Fix round 1. The nearby run had two failures. The leaderboard now uses `Series.str.cat`
  to join each refused model to its reason, keeping the same words and HTML escaping.
  Both failures and the row loop and refusal rendering checks passed with
  `-n 0 -p no:cacheprovider -rP`. Graph preview growth measured 1.55× from 400 to 800 KiB
  on rerun, within the 2.5× bound. The preview code and tests are unchanged.

- Implementation. Only the five tested Model library rows set `batch_independent` in
  `MODEL_CODE`. Each Predictor or cluster draws the same five permutations. For those
  models, `duplicate_groups` groups each sample position with its donor values, starting
  with the baseline and reading one changed column at a time. Only new combinations go
  through the existing prediction batches. Grouping work grows with sample rows times
  changed columns for five shuffles. Its arrays grow with sample rows alone.
  All 11 cases in the three tests below passed with `--full -n 0 -p no:cacheprovider -rP`.
  Each model predicted 959 rows against 2,158 at `eed7dd0`, with identical importance
  and interval bytes. Runtime grew 1.41× with rows and 2.04× with Predictors in the
  scaling fixture. Peak allocation stayed within 1.5× when width doubled. Ruff passed.
  Rebuilding the guide changed only its source fingerprint. The byte check follows at finish.

- Tests. In `tests/toolbox/test_understanding.py`, `test_prediction_bytes_are_independent_of_batch`
  checks `predictions_of` whole, reversed, in 37s and alone for all five models.
  `test_importance_predicts_each_distinct_change_once` checks `permutation_importances_of` against
  five full shuffles through the OLS adapter for each Predictor and cluster. With seed 7,
  83 of 129 Validation rows and 40 resamples, each fit predicted 2,158 rows on the base
  where 959 suffice. Run `test_importance_reuse_scales_with_rows_and_width` with
  `-n 0 -p no:cacheprovider -rP` for 2,000 to 4,000 rows, 4 to 8 Predictors and the peak
  at 8 and 16 Predictors on 4,000 rows, with 40 resamples and constant-width prediction.

- Maintainer. Reuse is local to one Predictor or cluster and its stated sample.
  Keep the existing prediction batches bounded and the generator calls in their original
  order. Verify the scaling of this path on small fixtures below the example Study's
  row count. The general population scaling fixtures exceed that limit.

- Shares `understanding.py` with 25; it goes after 25.
- A version of scikit-learn whose prediction of a row depends on its batch for one of these
  models would make the byte check fail on the newest pins: the per-model test catches it.

## Answer

For each Predictor or cluster, permutation importance now reuses the baseline and
predicts each distinct change to a sample row once across the five shuffles.
The shallow tree and random forest can reuse predictions. So can kNN with a fitted
KD tree or ball tree, gradient boosting for number Targets, and gradient boosting
and naive Bayes for up to seven classes. All other fits keep the original batches.
The review tests above cover tied neighbours and the seven-class boundary.

With seed 7, 83 sampled Validation rows, four Predictors, one cluster and 40 resamples,
each of the five eligible fits predicted 959 rows including the baseline, down from
2,158. The importance and interval bytes matched the five full shuffles.

The nearby checks passed after the focused reruns. All 17 targeted cases passed.
With 63 integrated, the standard suite had 10,172 passes and seven skips. All three
importance scaling tests in `test_understanding.py` passed with `--full -n 0 -rP`.
With the test model reading only the first Predictor, runtime on the reuse path
grew 1.73× from 2,000 to 4,000 Validation rows and 1.98× from four to eight
Predictors. With 16 Predictors and 4,000 rows, widening one cluster from eight
Predictors to all 16 took 0.95× as long.
Peak allocation stayed within the 1.5× bound when either width doubled.

`tools/byte_check.py check 4bc0716` compared the base including 63 with `ba1004a`,
including the separate correction to 28's refusal text join in `f820a3c`.
The [D08 check](../../byte-check/4bc0716-ba1004a.md) passed across all seven
Workflows. All 1,930 files matched after removing per-run noise.
Comments record both reviews and the [beginner reader's findings](../reports/26-beginner-reader.md).

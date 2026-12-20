# 26: Permutation importance predicts each changed row once

Type: task
Status: open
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
- `tests/toolbox/test_understanding.py`: the tables equal today's, byte for byte, for each
  row-independent model; each such model's predictions are the same bytes alone and in any
  batch (a test per model, so a library update that breaks it fails loudly).
- This ticket.

## Done when

- The byte check passes against the ticket's base.
- A test counts the rows importance predicts: each distinct changed row once.

## Comments

- Shares `understanding.py` with 25; it goes after 25.
- A version of scikit-learn whose prediction of a row depends on its batch for one of these
  models would make the byte check fail on the newest pins: the per-model test catches it.

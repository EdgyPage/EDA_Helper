# 65: Convergence is a fit's stop condition

Type: task
Status: open
Blocked by: 28, 35

## What to build

[D29](../decisions.md#d29---06s-choices-importance-segment-tables-the-budget-convergence).
A fit stops when it converges. An iteration limit stays only for the edge case where it doesn't,
and then the Model card says the fit stopped at the limit without converging. From 17: LinearSVR
(the SVM for number Targets) reaches liblinear's 1,000-iteration limit at every ratio. Find
every suite model with an iteration limit, set each so a converging fit always ends by
converging (its tolerance, or a limit far above what converging fits use, measured on the
example Study and 14's planted data), and record non-convergence on the card. A result change
(D07).

## Files

- `eda_helper/suite_models.py` (each model's limit and the convergence record), the Model card
  writer's sentence.
- `eda_helper/model_cards.py`, `report_explore_cards.py`, `streamed_fits.py`
  where needed and directly affected guide entries and the rebuilt guide.
- `tests/toolbox/test_suite_models.py`: a converging fit ends below its limit; a fit that can't
  converge stops at it and says so.
- Direct tests of the saved and rendered Model card and any affected solver checks.
- `CHANGES.md` (0.5.0), this ticket.

## Done when

- No model's fit on the example Study stops at its limit unless it can't converge, and each
  such card says so.
- The byte check lists every difference; the scaling test for the SVMs runs.

## Comments

- 35's beginner reader saw all three calibration folds stop at 1,000
  iterations on a sample of 75 rows and had to find a separate warning.
  Include this case on the card and check the explanation with the reader.

- Maintainer. Check implicit defaults too. The suite includes ElasticNetCV,
  QuantReg, MNLogit, ordered Logit, Cox, the Huber loop, streamed GLMs,
  linear SVC and SVR and both kinds of kernel SVM. Record what happens
  for each. A chosen number of boosting trees is a model setting. Keep it
  and other hyperparameters, and keep existing refusal paths for failed fits.
  Separate non-convergence in a tuning fold from the final fit. Check what the
  library says about convergence before attributing a stop to its limit.
- Measure against the example Study and 14's planted samples. Include the
  sample sizes, observed iterations and reasons for the chosen limits here.
  Use small fixtures, no more rows than the example. Test the exhausted
  case by controlling the solver limit in the test. Retain 35's per-fold
  record and include the reason on the affected fit's own card, including
  when that fit is reused. Preserve existing warnings. Rebuild the guide
  after the last change to `suite_models.py`. D30 already set 0.5.0.

- 2026-12-22, maintainer. Built beside 36, so leave `halving.py`, `steps_explore_models.py`,
  `costs.py` and `report_explore_leaderboards.py` alone. A convergence record reaches the card
  through what the fit already returns. If a needed change sits in one of those files, leave it
  undone and name it here; the maintainer makes it after 36 merges.

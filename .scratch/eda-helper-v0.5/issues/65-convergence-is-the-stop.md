# 65: Convergence is a fit's stop condition

Type: task
Status: resolved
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

- 2026-12-22, tests phase. The tests are the `ITERATING` cases and the convergence tests
  beside them in `test_suite_models.py`, the card tests in `test_model_cards.py` and
  `test_a_fit_read_back_still_says_it_stopped_at_its_limit_on_its_card` in
  `test_kept_fits.py`. The seam: `FittedModel.convergence`, a sequence of records with `fit`
  ("final", "tuning folds", "calibration fold 1" to 3), `stop` ("converged", "limit",
  "solver" for the library's own early stop), `iterations` (None where the library gives no
  count) and `limit`; the card's JSON key `convergence` holds the same, and its words say
  "without converging" and "limit of N". Each limit is a module constant read at fit time:
  `LIBLINEAR_ITERATIONS`, `ELASTIC_NET_ITERATIONS`, `QUANTILE_ITERATIONS` (new),
  `MOST_ITERATIONS`, `COX_ITERATIONS`. The two scikit-learn matches of LinearSVR now read
  `LIBLINEAR_ITERATIONS`. GLMs aren't in the cases: one that doesn't settle is still refused.
- Tests phase, measured on the planted data (2,000 rows, about 1,200 Training), for the
  limits. LinearSVR: 549 iterations (number), 371 (counts), 1,738 at C 5 and epsilon 0.5.
  Kernel SVM for a number: 24,290 and 49,219 (counts); 4,275 on 300 rows and 100 columns.
  Kernel SVM for classes: 32 to 64, and 1,270 to 1,855 on the 75-row sample, so its folds
  converge once the limit is above 1,000. Linear SVM 4, elastic net 8, Huber 16, quantile 64
  (median) and 275 (90th percentile). The example Study isn't measured yet. No test covers a
  fit kept on disk before this ticket, which has no record and may have stopped at 1,000.

- 2026-12-22, implementation. Built `SolverStop` records on `FittedModel.convergence`, the
  card's `convergence` key and its sentence for a fit that didn't converge. A fit that
  converged adds no sentence. A robust regression whose scale is 0 counts as stopped by the
  solver, as RLM's own warning says. A quantile fit rebuilt from saved coefficients has no
  record; its card was written with the first fit.
- Measured on the example Study's Clean dataset (about 28,000 Training rows, a list of 7 or 8
  Predictors and one of 12 or 13), beside the planted counts above. Every fit converged.
  Linear SVM 4 to 7; linear SVR 88 to 768; kernel SVM 5 to 8 for classes, 294 to 48,654 for a
  number (231 s); elastic net's final fit 13 to 18; quantile 192 to 2,691 (82 s), so three of
  its eight fits passed the library's 1,000; multinomial Logit 6; robust 20 to 23; ordered
  Logit at most 154, its gradient calls. The example has no time-to-event Target, so Cox was
  only checked to converge on the planted data.
- Limits: liblinear 1,000,000 (20 times the most), quantile 100,000 (37 times), elastic net
  100,000 (its final fits took 18, but near-copies passed 1,000 on the tuning folds).
  Cox stays at 100 and `MOST_ITERATIONS` at 500. A streamed GLM keeps its refusal at 100
  passes and has no record.
- Open, outside Files: an ordered Logit on 80 synthetic terms of very different spreads
  converged after 325 steps, so 500 isn't far above it. Raising `MOST_ITERATIONS` needs
  `rules.json`'s `newton_iterations`, `bfgs_iterations` and `huber_iterations`, which
  `test_costs.py` holds to it. `rules.json` also still calls 1,000 the most steps for
  `svm_iterations`, `quantile_iterations` and `coordinate_sweeps`, which is no longer true.

- 2026-12-22, fix phase. Routine edit outside Files: `test_predictions.py`'s test of a Grouping
  level never seen. Its two interval quantile fits converge at 1,423 and 5,604 iterations;
  before, they stopped at 1,000 and the run dropped them for one shared interval width. The
  interval now widens those fits, so its width differs by row, and the test checks the pooled
  amount added to each row's fits.

- 2026-12-22, review fixes. Fixed: the plain expressions in `_elastic_net_stops` and
  `_card_head_of`, one helper (`_stop_of`) for the repeated converged-or-limit choice, the
  names and docstring in the card writer, the multinomial Logit guide's two terms for one thing
  (guide rebuilt), and the prediction intervals' line in `CHANGES.md`.
- Sample sizes for the example Study's counts above. Every fit read every Training row, since
  the smallest cap is 50,000: 28,160 rows for `order_value`, 28,234 for `items` and `priority`,
  27,647 for `late` and 28,011 for `channel`.
- Limits, corrected. The most a converging quantile fit took is 5,604, an interval's end on
  `test_predictions.py`'s data, so its limit of 100,000 is 18 times that. Cox's planted fit
  (600 Units) converges at a limit of 6 and not at 5, so 100 is about 17 times that and stays.
- Declined: renaming `SolverStop.stop`. The tests phase's tests and the card's saved JSON read
  that name.
- Declined here, for the maintainer: `rules.json` is outside Files and isn't a routine edit.
  It needs `svm_iterations` 1,000,000, and `quantile_iterations` and `coordinate_sweeps`
  100,000. `MOST_ITERATIONS` can't rise without its three entries there, which
  `test_costs.py` holds equal to it, so 500 stays only 1.5 times the 325 steps noted above.
- Not run yet: the SVM scaling tests (they need `--full`, which this phase may not use) and
  the byte check (it compares commits). Both are in Done when. The beginner reader is the
  build's next phase; its report gets linked here.

- 2026-12-22, wording. [The beginner reader's report](../reports/65-beginner-reader.md), saved
  verbatim but for the user's folder in one path, which git may not hold. Fixed stops 3 to 9:
  the linear SVM's entry says its card names the folds, the elastic net's card says "strength",
  the two sentences in `CHANGES.md` are reworded, the SVM entries say the card calls passes
  iterations, "settle" became "converge" where it is about these fits, and `SolverStop`'s
  docstring is split. The guide is rebuilt.
- Left for the user, since each changes what a sentence claims: what a reader should do with an
  unconverged fit and whether its scores are in doubt (stop 1), why a solver stops early, on the
  card and in the guide entries (stop 2), convergence in the elastic net's entry (stop 4), and
  "A fit now stops when it converges" in `CHANGES.md` and the guide.

- Finish phase: the byte check of `18ebc06` against `93e8901` finds 37 of 1,930 files different,
  all in the explore run ([18ebc06-93e8901.md](../../byte-check/18ebc06-93e8901.md), which
  quotes each file's first difference). Those are the cards' new `convergence` key, and the
  prediction intervals for `order_value`, now two quantile fits widened where 0.4 fell back to
  one shared width, with their coverage. Both are this ticket's changes. The SVM scaling test
  hasn't run: this phase may not use `--full`. It stays for the maintainer, before the merge.

- 2026-12-22, maintainer, before the merge. The four step counts in `rules.json` keep their
  values and now say they are what an estimate counts, no longer the most steps. They feed the
  budget and the Run plan, so the new limits there would raise those estimates 100 to 1,000
  times for fits that mostly converge in far fewer steps. The ordered Logit has its own limit, 10,000, since 500 was only 1.5
  times what one planted fit took. The SVM scaling tests ran: 6 passed, and the linear SVR's row
  doubling is an expected failure, as `fc67e79` marked it before this ticket.

# 31 · Reconstruct raw and paired statistics in Replay

Type: task
Status: resolved
Blocked by: 05, 30

Design decisions · [D38](../decisions.md#d38---q3), [D40](../decisions.md#d40---q5), [D42](../decisions.md#d42---q7)

## What to build

Publish evidence for every fit, set, population, route and policy at each stage reached. Follow D42 for the full metric list. Retain class coding, threshold equality, actual-by-predicted counts, continuous predictions, residuals, sufficient totals, costs, masks, weights, Unit membership and interval inputs or a deterministic way to regenerate them. Preserve raw counts separately from weighted results. Compare each serving step with the all-row model and relevant ancestor on the same eligible rows. Avoid materializing every fit-by-row combination.

## Scope

Extend the score publisher, suite class conventions and Replay calculations. Preserve existing measures and intervals. Score by the thresholds and error costs 0.6 has; new policies are 36's, in 0.8. Let 18 verify standalone scripts.

## Done when

Use an independent calculation for rates, losses, paired changes and intervals. Reconcile the four paired outcomes and every exclusive partition. Include no positives, no predicted positives, class zero as positive, no variance, missing labels or predictions, a single Unit, repeated Units, ties, weights and unavailable interval coverage. Report reasons and denominators. A losing fit has no scores beyond its actual stages. No accuracy claim on unlabeled rows.

## Comments
- 2026-12-30, maintainer, before the tests phase, **what is ready.** The register names every fit with its scores (05), the log has each fit's Training and Validation loss and the set that serves (30), and `comparison_rows_of` gives the rows two models are both judged on (12). Read [D42](../decisions.md#d42---q7) in full before the tests.
  - *Sets, populations and routes:* today each Target has one branch and one set. Write for a tree of them, and test it on a made record, as 30 did.
  - *Size:* say how many KB a run's raw statistics add. No table has a row for each fit and each row: hold predictions once for the fits the run keeps, and give the way to make the rest again.
  - *Files*, since the ticket names none: the module that publishes scores, `suite_models.py`'s class conventions, `replay_recipe.py`, `replay_functions.py`, `run_log/actions.py`, tests, the guide, `CHANGES.md`. A new module where the arithmetic is its own.
  - Published scores and intervals stay as they are to the last digit.
  - *Built beside this one:* 06 and 13. Keep edits in `replay_recipe.py` small and in your own functions.
- 2026-12-30, tests phase: `tests/toolbox/test_raw_statistics.py` (37 tests) tests the arithmetic through a new module, `raw_statistics`, against scikit-learn and sums worked out by hand. `tests/toolbox/test_raw_statistics_in_a_run.py` tests one seam, a run's log and packet, read by `run_log.statistics_of` and `run_log.kept_predictions_of`, and what Replay makes of them. All fail today for want of these names or of the log's rows. Each file's docstring sets its interface. In short:
  - *The log.* One new action, `statistics_kept`: a row for each fit, or set, by part, population, route and policy. A fit's statistics stop at the parts it was scored on. A set has a row for the whole and one for each branch that served.
  - *Who serves, on a made tree.* `served_statistics_of` gives three exclusive views (route, fit, decision) and compares each route with every branch above it. Today's run has one branch, so its log holds no comparison yet: 13 to 15 are to log theirs.
  - *Size.* A fit's rows may add 4 KB for its two parts, and none may hold a list as long as the data. Predictions are held once, for the fits with a Model card. The others are made again from the register and checked by `rows_hash`.
  - *Names kept from 0.6:* `recall` is D42's sensitivity, and `bias` stays the median miss, so the mean one is `mean_error`.
  - *Tried on a throwaway stand-in outside the repo:* the 37 arithmetic tests passed. The run's tests had none, so their fixtures ran and their expectations haven't been seen to pass.
  - *Not tested:* a whole script run outside the Toolbox (18's), and cost columns or weights in a whole run, which only the arithmetic tests cover.
  - *Outside Files, for the finish phase:* both files' times in `tests/file_seconds.json`, and the new module in `tools/toolbox_registry.py`.
- 2026-12-30, implement phase, **what was built.** `raw_statistics.py` has the arithmetic, `steps_explore_model_statistics.py` logs it for the models and Confirmation steps, `run_log/statistics.py` reads it back, and a Replay script has one more step, `compare_raw_statistics`. All 57 tests pass, and a Replay script run outside the Toolbox still matches. Choices the ticket left open:
  - *Size:* a small run of 35 fits logs 40 rows, 44 KB in all, about 1.1 KB each. The predictions take about 20 bytes for each row and model: 31 KB for 5 models on 240 rows.
  - *Intervals:* the log holds how to draw each one again, not its ends, since working them out for every fit would cost as much as scoring it again.
  - *The baseline* had no search loss, so the register now gives it one, and a Training loss, from the resamples it was scored on. No published score changes.
  - *Reasons a row wasn't scored:* `no_target`, `incomplete` (no Unit, or no value a model needs), `not_in_sample`, `no_prediction`. `ModelRows` gained `no_target` for this.
  - *Replay* compares the counts of rows scored, raw and weighted, on Validation and Confirmation. It doesn't compare the rows left out, or Training, where the run can read a sample.
  - *Not covered:* a time to event has no raw statistics. The interval coverage measure always says it has no value in the log: the run publishes coverage on Confirmation in `table:confirmation-coverage`.
  - *Edits outside Files:* `fit_numbers.py`, `steps_explore_search_fits.py`, `steps_explore_search_rounds.py`, `steps_explore_models.py` and `steps_explore_confirmation.py` (each fit's statistics are kept where it is scored); `replay_script.py` (the new step); `run_log/__init__.py` and `run_log/log.py` (the readers, and which fit a row is about); `report_decided.py` (that page leaves these rows out, as it does `model_tried`); `tools/toolbox_registry.py`; `guide.html`, regenerated.
  - *Tests changed:* `test_run_log.py` and `test_report_run_log.py` leave the new rows out as they do `model_tried`. `tests/repo/test_one_way.py` no longer counts the word "raw" as a fixed folder name, as it already didn't "run", since the statistics' key is `raw`. That loosens a repo check, so the reviewer should look at it.
- 2026-12-30, fix phase, expectations the new behaviour made wrong, both outside Files:
  - `test_run.py`: `by_identifier` also reads a `fit-<number>` column of the kept predictions by its model, as it does every other number of a fit. The two runs' predictions were equal, and only the numbers in the column names differed.
  - `test_replay_models.py`: a script may import `RAW_STATISTICS`, which is data the functions file holds, as `ROWS_FILE` is.
  - The mutual information screen's time bound failed once (2.54x) with 6 workers running. This ticket doesn't touch `screens.py`. Alone (`-n 0`) it passed at 2.11x, so nothing was changed.
- 2026-12-30, review fixes, **what changed.**
  - *Denominators:* `rows` in the log has `scored_weight`, the scored rows' summed weight, which Replay works out again and compares. Every other denominator is in the matrix or the sums already.
  - *Interval coverage:* the reason in the log now says that coverage is checked on Confirmation alone, or that the `confirmation-coverage` table has it.
  - *`tests/repo/test_one_way.py`* (outside Files) counts "raw" as a folder's name again wherever it is joined to a path, and passes it as a key. A planted example of each holds it.
  - *Memory:* `kept_predictions_of` reads its text 10,000 lines at a time.
  - *Scaling tests*, in `test_raw_statistics_in_a_run.py` (`--full -m scaling -n 0 -rP`): 250,000 to 500,000 rows, 20% of them scored, took 2.08x to 2.18x (a number) and 1.98x to 2.01x (yes/no), run alone. Beside other workers the yes/no one once took 2.55x, over the 2.5x bound. 4 to 8 fits on 100,000 rows took 1.88x and 1.73x, with a flat peak. The predictions table grew by 160 KB for each model of 20,000 rows, one column of numbers.
  - *Code:* no type alias, `json_number_of` in place of `_plain`, no `value or default`, and functions named for what they return. `has_loss` is now `lacks_loss`.
- 2026-12-30, review findings declined, each with why:
  - *Replay of paired outcomes (Spec a1), left open for the maintainer:* a Replay script makes one model again, and no run logs a comparison yet, so it has no pair to check. `paired_statistics_of` works one out from two columns of `kept_predictions_of`. Replay already works the measures out again, as the published scores. It doesn't redo the priced decision, since a recipe holds no costs; 36 has policies.
  - *Residual distribution (a3):* the ticket allows a way to make residuals again. The packet has the predictions of fits with a Model card, and any other fit is made again from its register row.
  - *`error_costs` for the chosen model only (a4):* 0.6 chooses a threshold from the costs for that model alone. A threshold for the others would be a new policy, 36's.
  - *Comparisons, and one branch in `_log_set` (a5):* a run has one branch today, and no record of who served a row. 13 to 15 add both, and log `comparisons` then.
  - *The baseline's losses (b):* it is a scored fit, so its statistics and its register row need them.
  - *`raw_totals_of` repeats the arithmetic:* on purpose, since Replay's check must not call what it checks.
  - *`_resampled_aucs_of` from `segments`:* `replay_functions` already imports it so, and a new name for it is outside this ticket.
  - *`pooled_statistics_of` has no caller:* the ticket asks for counts pooled before rates, and its tests hold it for 13 to 15.
  - *Task table:* its own rule keeps its rows here until the release check.
- 2026-12-30, wording phase. The beginner reader's report is [reports/31-beginner-reader.md](../reports/31-beginner-reader.md), word for word but for its local path, written as `<user folder>`.
  - *Fixed:* stops 1 to 3, 5 to 8, 10, 12 and 13; the order of stop 4's names; stop 9's docstrings; stop 11's `fit-8` beside `model-8`.
  - *Left, since each changes what a sentence claims or is more than wording:* the four sentences that claim more than their numbers show, the packet README's silence on the prediction files first; stop 4's meaning of `eligible`, which is every row of the part not marked to be left out, those with no known outcome among them; stop 9's two functions named `statistics_of` and their missing examples; stop 11's column of weights that are all 1.
- 2026-12-30, fix phase: `test_steps_explore.py` (outside Files) compares the kept predictions of a long history without the columns of the models that the step leaves out, as it already did with their rows in the other tables, and checks that no other column is missing or added. Lines over 96 characters were wrapped, with no text changed.
- 2026-12-30, finish phase: `tests/file_seconds.json` (outside Files) has both new test files' times, 2.7 and 28.7 seconds, measured without the scaling tests, which CI doesn't run.

**Rows for the one-function table**

| Task | Function |
| --- | --- |
| The counts, sums and measures of a model's predictions, of parts pooled, of two models paired, and of a set as it served | `raw_statistics.statistics_of`, `raw_statistics.pooled_statistics_of`, `raw_statistics.paired_statistics_of`, `raw_statistics.served_statistics_of` (0.7's 31) |
| What the log holds of a fit's statistics on a part | `steps_explore_model_statistics.fit_statistics_of` (0.7's 31) |
| A run's raw statistics and kept predictions, read back | `run_log.statistics_of`, `run_log.kept_predictions_of` (0.7's 31) |
- 2026-12-30, maintainer: the packet's README and the run log's page now say that the kept-predictions tables hold each row's actual value, and to leave them out of a shared packet. Copilot file 36 says it too.
- 2026-12-30, **byte check,** 37ba21a8 to e1c535e6: 388 of 3,809 files differ, from the new counts in the log, the kept predictions, the register's losses of the baseline, and each Replay script's new step. No leaderboard or Model card.

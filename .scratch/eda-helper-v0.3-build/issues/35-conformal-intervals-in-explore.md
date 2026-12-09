# Conformal intervals in explore

Type: task
Status: open
Blocked by: 25, 34

Blocked by 34 for `steps_explore.py` and `report_explore.py`.

## What to build

25's intervals in explore's models and Confirmation steps.

- **In the models step** (D33 Q16, Q17): each model's conformal quantiles, or its class
  threshold, from Validation errors, Mondrian by Grouping column, kept for the Model card and
  the prediction table (40, 44).
- **In the Confirmation step** (D33 Q18): the coverage achieved per Segment, on the same single
  opening as the scores, with its warning, and the drift sentence where the Split is
  time-blocked.
- **The Report**: these are prediction intervals, not a coefficient's confidence interval, and
  its headers say so.

## Files

- `eda_helper/steps_explore.py`, `eda_helper/report_explore.py`
- `tests/toolbox/test_steps_explore.py`, `tests/toolbox/test_report_explore.py`

## Implements

D33 Q16, Q17, Q18.

## Done when

- On the example, each model's coverage on Confirmation is stated per Segment, and the
  Confirmation part is opened once (a test counts the openings).
- A planted Segment under its promise gets the warning.
- `--full` (Report size). The sentences and headers: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **From 25's beginner reader.** In the Confirmation Report, name the configured coverage
  share as the coverage target and show the uncertainty interval around the measured share.
  Beside the coverage sentence, explain that the target assumes comparable outcomes on
  Validation and new rows.
  Give the reason when an uncertainty interval is unavailable and leave the warning
  undecided in that case. Explain what was resampled in terms of the data's Unit, for
  example all package rows from each sampled shipment. Render a calibrated CQR interval
  whose lower end exceeds its upper end as empty. For CQR, share the Training fits for the
  Target and use the fitted ends for each row.
- **Tests phase.** `test_steps_explore.py`: `test_the_models_step_calibrates_each_model_s_interval_on_validation_by_site`, `test_confirmation_states_each_model_s_coverage_per_segment_on_its_one_opening` (the example, through the step results: `table:prediction-intervals-<target>` from `models`, columns `model, grouping_column ("" pooled), level, validation_rows, uses_pooled, coverage, quantile | threshold, quantile_ends`; `table:confirmation-coverage-<target>` from `confirmation`, `coverage_by_segment`'s columns plus `model`, "All rows" first), `test_a_planted_segment_under_its_coverage_gets_the_warning_and_drift_sentence` and `test_a_skewed_target_s_intervals_use_its_fitted_quantile_ends` (rote one-Target runs to the end, through the Data packet and Report; `suite.coverage` read); `test_report_explore.py`: `test_each_confirmation_part_states_prediction_interval_coverage_per_segment` (the Confirmation part's text and headers).
- **Implement phase.** `steps_explore_models.py` calibrates each compared model on Validation (`conformal.calibrate_intervals`/`calibrate_sets`, Mondrian by each Grouping column the Clean dataset holds) into `table:prediction-intervals-<target>`; `steps_explore_confirmation.py` recalibrates with the same helpers (coverage and Grouping columns read from that table, since the step doesn't read `suite`) and checks each scored model per Segment with `coverage_by_segment` on the one opening, `time_blocked` from the Split method; `report_explore_confirmation.py` shows an "All rows" table and a per-Segment table under "Prediction interval/set coverage" headers. Choices: CQR shares one pair of quantile fits on the `full` list for every model; where those fits don't converge (statsmodels' IterationLimitWarning, seen on the example's order_value) the intervals fall back to absolute misses and the table's caption says so; a row with no uncertainty interval shows "Undecided" as its warning. Left open: `test_a_planted_segment_under_its_coverage_gets_the_warning_and_drift_sentence` fails on its setup, not the build: `decide_warned` accepts the leakage Proposal `leave_out:value:amount` (the Target is 2 x amount), so ols fits without amount and every interval is about 380 wide; the test needs to reject that Proposal (the implement phase may not edit it). `test_confirmation_states_each_model_s_coverage_per_segment_on_its_one_opening` asserts `"90%"` in the sentence, but `conformal.coverage_by_segment` (ticket 25) writes `percent_text`'s "90.0%"; the test's expectation needs "90.0%".
- **Fix phase.** The Report's coverage warnings are now column-wise (no `itertuples` row loop). The models step fits the skewed Target's two quantile ends once and keeps their coefficients in `models-profile` (`quantile_ends`); Confirmation rebuilds them from those, with no second fit. Two tests-phase tests were wrong, not the build: `"90%"` became `"90.0%"`, which is what ticket 25's `coverage_by_segment` writes; and `planted_coverage_study` now rejects the warned `leave_out:` Proposal. Its Target is 2 x amount, so accepting that Proposal fitted ols without amount, and no Segment could fall short. Sixteen of the listed failures fail the same way on the base 51b9031 and are not this ticket's to fix: go's stop count, the winner's top slots, the 5 MB Report (5,647,914 bytes at base), the section order, the fills honesty check, the Period levels, the best run, the rote quantile bins, the quantile fits counted once, the saved models, and `_replay_model_columns`'s `level`. Once the base is fixed, `test_each_quantile_model_is_fitted_once_by_the_models_step_and_only_predicted_after`'s models-step list also needs this ticket's CQR end fit for order_value.
- **Fix phase, blocked.** `test_a_planted_segment_under_its_coverage_gets_the_warning_and_drift_sentence` now gets its warning and drift sentence. It still fails on its last honesty check, `Evidence: no Citation` on the `leave_out:value:amount` Proposal, whether that Proposal is accepted or rejected. `run_plan._leave_out_proposal` gives a leakage Proposal no `artifact_ids`. Fixing that needs an edit to `eda_helper/run_plan.py`, which is outside this ticket's Files.
- **Review fixes.** Standards: a class Target's coverage hits (`_coverage_hits_of`, was `_covered_of`) now compare each row's chance of its actual class with the calibration's per-row threshold (`scores_for`, the rule `prediction_sets` keeps), with no row loop; the prediction intervals table builds each Grouping column's levels as columns (`_level_labels_of`, `value_counts`, `reindex`), with no loop over levels. New tests: `test_a_class_target_s_coverage_hits_match_its_prediction_sets` (parity with `prediction_sets`), and two `scaling` tests, the class hits doubling the rows (`scaling.ROWS`, 250,000 to 500,000: 1.90x) and the table doubling a Grouping column's levels (100,000 to 200,000, two Validation rows each: 1.83x), run with `pytest tests/toolbox/test_steps_explore.py --full -n 0 -rP -k "coverage_hits or prediction_intervals_table"`. The Confirmation part now links the `conformal-prediction-intervals` or `prediction-sets` guide entry (both exist under `docs/guide/`). One `_interval_kind` says "interval" or "set"; the `Calibration` alias is gone; renamed `_saved_quantile_ends` to `_quantile_ends_record`, `_quantile_ends_again` to `_saved_quantile_ends_of`, `_quantile_ends_at` to `_predicted_ends_of`; `validation_predictions` restored; `_coverage_of` takes `rows, held_out` and names its parts `validation_part, confirmation_part`, with a split docstring; `_time_blocked` reads as two returns; `_prediction_intervals_of` takes `quantile_ends, unfit` as two arguments; the `.conformal` import is in order. Spec: the Report now says an interval whose calibrated lower end passes its upper end is empty and holds no outcome, and names the two reasons a share has no uncertainty interval (too few distinct Units, or no spread in the Unit resamples), the coverage column saying which.
- **Rows for the one-function table.** | Whether a Target's models predict an interval or a set | `steps_explore_models._interval_kind` |
- **Review answers.** Declined: a scaling test as the model count doubles: the per-model loop does one vectorized calibration and coverage per model, the configured `suite.only` list, not rows. The Data Clump record for `(rows, positions, grouping, coverage, ends)`: the two call sites pass different parts, and `ends` is ticket 25's own `quantile_ends` argument type. `promised` (ticket 25's `coverage_by_segment` column) and `coverage` (the tests phase's column) keep their names. `_quantile_model_of` is imported across modules as its own docstring says the Segments and Confirmation steps rebuild from it; the other private imports follow the explore steps' existing pattern. The `isinstance` switch in `_coverage_hits_of` reads the calibration it is given, not the Target type. Moving the interval code to its own module needs a `tools/toolbox_registry.py` entry, outside Files: left for 48 or a refactor commit. Spec: the planted-Segment test's last honesty check still needs `run_plan._leave_out_proposal` to give `artifact_ids` (outside Files, blocked). `--full` and the beginner reader are the finish phase's. The openings are counted in `test_confirmation_states_each_model_s_coverage_per_segment_on_its_one_opening` (`confirmation_openings` pieces). For the user to confirm: CQR falls back to absolute misses, said in the table's caption, where the quantile fits don't converge.
- **Beginner reader.** [Report](../reports/35-beginner-reader.md) (its absolute paths written as `<user folder>` and `<scratchpad>`, as git holds no local path). Fixed: a set is "the set of classes" a new row's outcome falls in, not a "range" (6); the coverage target is tied to the rows' "promised" (1); an empty interval's lower end "lies above" its upper end (7); "Undecided" points at "the coverage column" (8); the unconverged CQR caption says the interval is the prediction plus or minus a half width from absolute Validation misses, and names the quantile regressions (11). "In brackets" (4) stays, the Report's word for parentheses elsewhere. For the user: the packet's `coverage` column means the target in `prediction-intervals-*` and the measured share in `confirmation-coverage-*`, and `quantile` holds a half width (2, 3: tests-phase columns); the resampling sentence and packet caption name a Unit resample where one row per Unit gets the exact binomial interval (4); why a baseline covers 100.0% (100.0 to 100.0) (5); the guide link dropped as `eda_helper/guide.html` lacks the entry (9); saying the Split was cut by time beside the drift sentence, and that many Segment checks warn by chance (10, claims); pointing at the chosen model's Segment rows (12); the guide's "confidence interval" for coverage against the Report's "uncertainty interval" (13).

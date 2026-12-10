# Predicting with a 0.3 model

Type: task
Status: resolved
Blocked by: 40

## What to build

D33 Q18 and D34 Q22 in `predict(path)` and its prediction table (v02b-44).

- **Replay** through 40's one function: rote features, encodings, interactions, reductions and
  the prior shift, chunk by chunk, never holding the whole file.
- **The interval** (D33 Q18): conformal intervals become the prediction table's one interval
  for every model; the column headers say they are prediction intervals.
- **Classes** get a `prediction_set` column (D33 Q18).
- **A `decision` column** from the threshold or the cost-weighted rule (D34 Q22), where the
  run had costs.
- **A level never seen** in Training gets the pooled interval, and `uncertain_because` says so
  (D33 Q18).

## Files

- `eda_helper/predictions.py`
- `tests/toolbox/test_predictions.py`

## Implements

D33 Q18; D34 Q22.

## Done when

- On the example's held-back rows, the intervals cover about what was promised, and each
  decision matches the card's threshold or rule.
- An unseen level gets the pooled interval and its reason.
- Scaling along rows; memory flat as rows double (chunked).
- The new columns and reasons: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: the seam is `FittedModel.predict(path)`'s CSV, read with `read.raw_chunks`, beside the card (`card["conformal"]`, `card["decision"]`) and `model_cards.design_of`. `test_predictions.py`'s module walk now has `region` (97% "central") as its Grouping column and `objective.costs` on `late`, and rejects the group-aggregate Proposals the Grouping column offers (a new Raw file can't be predicted with them). New tests: `test_every_model_s_table_gives_its_prediction_interval` (ols, knn: `prediction_interval_low`/`_high`, no `interval_low` or `prediction_set`), `test_on_the_held_back_rows_the_intervals_cover_about_what_was_promised` (ols, knn: Confirmation rows within 0.06 of the card's coverage, and within 2 rows of the run's own `table:confirmation-coverage` "All rows"), `test_a_class_target_s_table_gives_each_row_its_prediction_set` (late logit: `prediction_set`, classes joined by "; ", the same coverage checks), `test_each_decision_follows_the_card_s_threshold_from_the_stated_costs` (`decision` is "yes" where `chance_yes >= threshold`), `test_a_target_without_stated_costs_gets_no_decision_column` (passes already, a guard), `test_a_grouping_level_never_seen_gets_the_pooled_interval_and_says_so` (an unseen region gets the same interval as a level using the pooled value, 2 x the pooled half width without quantile ends, and `uncertain_because` names the level, `region` and "pooled"), `test_predict_replays_each_row_from_the_model_card_alone` (ols, logit, the models profile deleted: predictions equal the saved fit's on `design_of`'s Validation rows). The scaling test is parametrized over order_value ols and late logit. The cost-weighted rule for several classes has no test: the walk has no Target of several classes.
- Implement phase: `predict` now rebuilds its Training rows and feature recipes from the card (`design_of`, `card["design"]`), and reads the models profile only for a Bayesian network or a card without a design. It adds `prediction_interval_low`/`_high` or `prediction_set` (the card's `conformal` levels made back into a `ConformalIntervals`/`ConformalSets`), and a `decision` column when the card has a usable rule. Choices the ticket left open: a skewed Target's two quantile fits are fitted again on the design rows, since the card doesn't hold their coefficients. A threshold rule without a threshold (the calibration check failed) gives no `decision` column. The cost-weighted rule takes its matrix from the run's Run file, and a row missing a named cost column gets a blank decision and a reason. Levels with too few Validation rows get a reason as well as unseen ones. Interactions and reductions on new rows are still refused, as before. It uses private helpers from `conformal` (`_Calibration`) and `error_costs` (`_costs_of`, `_cost_weighted_classes_of`, `_Part`); public seams there would be cleaner, but those files are outside Files. Two fixes to the tests phase's tests: `confirmation_coverage` reads `measured_coverage`, the column's actual name, and the unseen-level test compares interval widths, because `region` is in the full Predictor list, so the predictions differ.
- Review fixes: plain `if`s replace the conditional unpacking in `_replay_of` and the score comprehension in `_calibrated_of`; `_calibrated_of` now only rebuilds the calibration (no pair), and the quantile-ends refit moved to `_quantile_ends_of`; the card's number-versus-classes question is asked once (`_calibrates_intervals`), and `_note_pooled_levels` reads it from the calibration; `_prediction_chunks` uses `replay.predictors` alone and `_added_width(replay)`, beside `_calibrated_columns` and `_decisions_of`, in place of the `+ 3`; renamed `_Calibrated` to `_CardCalibration` and `_without_design` to `_is_without_design`.
- Declined (Standards, private imports): a public "classes by cost from chances" in `error_costs` and a public calibration constructor in `conformal` would be cleaner, but both files are outside Files; left for the maintainer (`_Part` included).
- Declined (Standards, data clumps): `known`/`small` are each Grouping column's level sets, read together by `_note_pooled_levels`; `known` also names the Grouping columns to read, which is what they are. `_decision_rule_of`'s pair is the rule and the costs it needs, used together once; a record adds a type for one call.
- Answered (Spec, interactions and reductions): replaying them on new rows is not delivered here; `predict` still refuses them with its message, as before this ticket. Deferred to the maintainer to schedule.
- Answered (Spec, memory with quantile ends): the two quantile fits are made once per `predict` from the Training rows, not from the new file, so they don't grow as the new file's rows double; the chunks stay bounded.
- Answered (Spec, reader): the beginner reader runs in the finish phase and its report is linked then.
- Answered (Spec, too few Validation rows and wording): those levels use the pooled value on the card already (`uses_pooled`), so the row's reason says so. A level never seen in Training is never seen on Validation either, and the reason says "not seen on Validation" because that is the condition the calibration keys on: it covers the ticket's case and a level Training had but Validation lacked.
- Answered (Spec, loosened unseen-level test): the width check is the pooled interval's claim; the centre differs because `region` is a Predictor, so the prediction itself moves.
- The [beginner reader report](../reports/44-beginner-reader.md) (its local paths written relative to the repo) prompted these wording fixes in `predict`'s docstring and reasons: the interval and set "aim to include" their coverage across many rows (`card["conformal"]`), and one row's set may miss; an empty `prediction_set` cell is an empty set or a blank row (which has a reason); `decision` holds the Target's own class names, follows the costs' threshold rather than the larger chance (so it can differ from the set), and is absent where the threshold rule's calibration check failed; "expected cost" and "pooled" are spelled out, with the 500-row floor and the caveat that coverage at a new level holds only as far as it behaves like Validation; the pooled-level reason is a whole clause ("..., so it gets the prediction set pooled over all levels") and the printout reads "rows with a level of region that has too few Validation rows"; "cost column X missing" now reads "X, a column the stated costs name, missing, so no decision". Left for the user: printing the coverage and the threshold (with its interval) beside the table, whether `decision` should show the threshold's uncertainty, the double flag an unseen level's zero count raises, and documenting endless or crossed interval ends.

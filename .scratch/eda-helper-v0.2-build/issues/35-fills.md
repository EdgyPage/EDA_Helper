# Fills for missing values

Type: task
Status: resolved
Blocked by: 28, 32

## What to build

D28 Q13 to Q15 and its Comments:

- **The default** (D28 Q13): missing as its own level for every category Predictor; a number
  Predictor filled only when named.
- **`columns.fills`** (D28 Q14, Comments; ticket 11's key): the mean, the median or the mode for
  a number, missing as a level for a category, each beside a missing indicator
  (`price_was_missing`), fitted after the Split on Training rows only, so the Clean dataset
  stays as measured; applied only to model fitting and prediction. The test grid, effect sizes,
  distributions, collinearity and the effects models read observed values only (effects states
  its dropped count). A fill change reruns from the models step.
- **The Proposal** (D28 Q13): when complete rows would drop more than 10% of the Training part,
  explore proposes the median fill with its indicator for the columns that cause the loss,
  ranked by rows each one costs.
- **Counting** (D28 Q15): every n a model's score states reads "n = 196,400 rows (8,210 with a
  filled value)"; a filled value is never counted as observed; each filled Predictor gets a
  Lineage entry ("filled with the Training median 12.4 where missing (34,100 rows);
  price_was_missing marks them"). (The Model card and `predict` replay the fill: 38, 44.)

## Files

- `eda_helper/missing_data.py`, `eda_helper/suite_models.py`, `eda_helper/steps_explore.py`,
  `eda_helper/report_explore.py`
- `docs/guide/filling-missing-values.md` (new)
- `tests/toolbox/test_missing_data.py`, `test_suite_models.py`, `test_steps_explore.py`,
  `test_report_explore.py`

## Implements

D28 Q13, Q14, Q15 and its Comments (from D27's Answer).

## Done when

- A fill is fitted on Training rows only (a test with different Validation values), and the
  Clean dataset is unchanged.
- On the example with planted missing values, the Proposal shows past 10%, the n and Lineage
  wording show, and the Report passes `report_checks`.
- Scaling: building a model's rows with fills doubling the rows, and doubling the filled
  Predictors, each at most 2.5 times as long; memory flat as filled Predictors double.
- The Proposal, wording and guide entry: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: `test_missing_data.py` pins `missing_data.fitted_fill` (Training rows only; `Fill.column/how/value/indicator`; refused where the fill doesn't suit the column), `MISSING_LEVEL`, `indicator_name`, `fill_lineage_sentence`, `filled_n_text`, `fill_costs_of` and `fill_proposal_of` (`fill:<target>`, change `{"fills": {col: "median"}}`, past 10% only), and the guide entry; `test_suite_models.py` pins `model_rows_of(..., fills=)` (category missing level by default, indicator right after its Predictor in each list holding it, none where Training never misses it, `ModelRows.filled`, input unchanged), `fill_lineage_of`, `complete_rows_sentence`, and the scaling/working-memory tests; `test_steps_explore.py` reruns the models step with values planted missing via `steps_explore.open_clean_dataset` (Proposal ranked, accepted fill's Lineage and indicator terms); `test_report_explore.py` pins the scores' "n = ... rows (... with a filled value)", the Lineage sentence and `fill:late` in the Report. Effects' dropped count isn't pinned (effects' files aren't this ticket's).
- Implement phase: `missing_data` gains `Fill`, `fitted_fill`, `indicator_name`, `fill_lineage_sentence`, `filled_n_text`, `fill_costs_of`, `fill_proposal_of`; `suite_models.model_rows_of(fills=)` fills via `_filled_of` (each fill worked out on the Training rows holding the Target, Unit and no left-out mark, before Predictor completeness, so it is never circular), with `ModelRows.filled/fills/fill_rows`, `fill_lineage_of`, `fills_table_of`, `filled_rows_in`; explore's models step opens its columns once (`_model_columns_of`), proposes `fill:<target>` over the Predictors `columns.fills` doesn't name, reads `columns.fills` plus an accepted or changed fill Decision (Lineage names the Decision), stores the fills in `profile:models` for the later steps, adds `table:model-fills-<target>` and `table:fill-costs-<target>`, and puts "The scores read n = … rows (… with a filled value)." in the Validation and Confirmation scores' captions; the Report shows the fills table, the Proposal and its costs table. Choices the ticket left open: a category's missing level is "(missing)", gets no indicator (it would duplicate the level), is added only where the Training part misses it (else those rows still drop) and pools into "Other" when rare like any level; a number fill with no Training row missing still fills other parts but reads no indicator; the leaderboard's "n = … Validation rows" isn't given the filled count. Test edits: `test_report_explore.py`'s `with_fills` fixture writes the new step's Artifacts the example's Data packet lacks (a run writes every step's Artifacts), and the older `test_the_model_checks_show_...` expectation moves from order_value's `elastic_net` (now proposed: channel's missing level takes its list to 20 terms) to late's `random_forest`. Effects' dropped count is left to effects' ticket. The `--full` end-to-end runs weren't run in this phase.
- Review fixes: `missing_data` reads columns through `suite_transforms.numbers_of`, and `fill_costs_of`/`fill_proposal_of` share one per-Predictor scan (`_number_missing_rows_of`); `suite_models.fill_training_rows_of` is now the one maker of the Training rows a fill is worked out on, read by `model_rows_of` and explore's `_fill_proposal_of` (which no longer builds its own mask), with `steps_explore._left_out_column_of` the one reader of whether the Split's left-out column is there; `filled_rows_in` is inlined (`rows.filled[positions]`); the `or ""`, the inline was/were and the conditional argument are plain `if`s; `_Filled`/`_filled_of`/`held` are renamed `_AfterFills`/`_after_fills_of`/`present_words`; the leaderboards' Data packet captions now state the filled count; the fills section links `filling-missing-values` once `guide.html` holds it (guarded on `links.guide_titles`, since the entry isn't in the page until 49/26/33/47 regenerate it and a link to a missing anchor fails `report_checks`), with a test.
- Rows for the one-function table: | A model's missing values filled, worked out on Training | `missing_data.fitted_fill` | Reviewer | ; | A fill's indicator column's name | `missing_data.indicator_name` | Reviewer | ; | A filled Predictor's Lineage sentence | `missing_data.fill_lineage_sentence` | Reviewer | ; | A model's n with its filled rows | `missing_data.filled_n_text` | Reviewer | ; | The Training rows each Predictor costs the models | `missing_data.fill_costs_of` | Reviewer | ; | The Training rows a fill is worked out on | `suite_models.fill_training_rows_of` | Reviewer |.
- Declined: one Lineage entry per indicator (the spec gives each filled Predictor one entry naming its indicator, "price_was_missing marks them", and the tests phase pins exactly one per filled Predictor); a shared category-test helper (`isinstance(..., pd.CategoricalDtype)` is the idiom of 17 modules, a repo-wide refactor, not this ticket's); `FILL_STEP` beside `MODELS` (`missing_data` can't import `steps_explore`, which imports it); `how` as one string and the `(columns, profile, sets)` clumps (`how` mirrors `columns.fills`' one value, and the clumps follow the existing `_rows_and_fits_of` seam); the Shotgun Surgery (the ticket's Files span those modules); the 10% in prose (the guide and docstrings say the number a reader needs, `MOST_DROPPED_SHARE` holds it for code).
- Spec answers: the Report's leaderboard sentence keeps "n = … Validation rows" (its Data packet caption now gives the filled count, and the scores table shown just above it states it); the test grid, effect sizes, distributions, collinearity and effects read the Clean dataset, which a fill never changes (the fills live only in `ModelRows`, and the Clean-dataset-unchanged test pins it), so they read observed values without an edit to their files; `fill_rows` counts the rows the models read in every part (`part >= 0`, the rows complete after the fill), as the docstring says; a fill change rerunning from the models step is pinned by `test_workflows.py`'s `"columns.fills" in steps["models"].reads`. For the user: a category's fill gets no `_was_missing` indicator, as its "(missing)" level marks the same rows; the spec line reads "each beside a missing indicator", so whether a category also gets one is the user's call.
- For CHANGES.md: models fill a category's missing values as their own level by default and a number Predictor where `columns.fills` names it (Training mean, median or mode, beside a `_was_missing` indicator); explore proposes `fill:<target>` past 10% of Training rows dropped; scores state "n = … rows (… with a filled value)"; each filled Predictor gets a Lineage entry; new guide entry "Filling missing values".
- **Beginner reader** (opus): [35-beginner-reader.md](../reports/35-beginner-reader.md) (saved verbatim but for local paths). Fixed from it: the fill Proposal names what its 10% is of ("the Training rows a model of late would read if no Predictor were missing"), says why the median, drops the doubled "on", says a row can miss more than one, and shows how to answer with the mean or mode (stops 1, 6, 7, 13); the fills table's caption names the three parts its row count spans (2); `fitted_fill`'s docstring and refusal (9, 10: "a mean, median or mode fills only a number", the column quoted both times); `model_rows_of`'s Training-rows sentence (11); "but for it" rewritten (12); the complete-rows sentence puts "present or filled" on the Predictors only (14); the guide says a proposed fill is a number Predictor's (3), names the 10%'s base (1), why the median and how to answer with another fill (6, 7), that fills add Predictor terms the model checks count (5), that the n's filled rows sit inside it and include a "(missing)" level (15), that a mean or mode fill narrows the spread too (18), and that a rare "(missing)" level pools into "Other" and a category Training never misses still drops (19). Left for the user: the Lineage sentence's row count spanning all parts and an entry saying a category's fill is the default (2, 4; the sentence is pinned by the tests phase); `run.decide` refusing a bad fill value at `decide`, not the next `go`, and its docstring's example (7, `run.py`); a fill named for a column covering its log transform (8); what to do with a filled Predictor's coefficient (18); the overclaims "the scores stay honest", "lets the model learn that the filled rows differ", "a gap shows in the indicator's own coefficient" and the Proposal not citing the Missingness finding; CONTEXT.md:183's "beside each filled Predictor ... a missing indicator" (a category gets none).

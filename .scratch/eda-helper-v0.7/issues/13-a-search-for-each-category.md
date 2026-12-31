# 13: A search for each category the user names

Type: task
Status: resolved
Blocked by: 04, 12, 30, 32, 42

Design decisions · [D38](../decisions.md#d38---q3), [D39](../decisions.md#d39---q4), [D41](../decisions.md#d41---q6)

## What to build

**In the one search:** the split the user names. It is made at the first branch without asking the residuals, and each child then runs the same search.

**Revise category searches.** One shared Split. For a named column fit the all-rows model with indicators and each supported level without that column. Learn every transform locally, retain losing fits and record too-few and absent Validation cases. Distinguish automatic, disabled and named routing. Verify off by byte comparison. Serial production and separate measurement jobs must agree. The transfer’s raw all-rows baseline omits category indicators.

[D18](../decisions.md#d18---n1-searches-as-segments-of-one-run-provisional), [D19](../decisions.md#d19---routing-can-be-turned-off-and-every-route-says-what-defines-it) and the `routing` setting of [D26](../decisions.md#d26---the-routing-setting).

- `routing` is `"auto"`, `"off"` or a column's name. Until 14, `"auto"` acts as `"off"` and says so.
- For a named column of n categories: one search on all rows with the column one-hot encoded, and one on each category's rows
  without it. Every supported fit is numbered and shown, including losing candidates.
- A category with fewer rows than 04's limit gets no search, and is named as using the all-rows model.
- Transforms, ratios and breaks are learned within each Segment's own Training rows.
- Each Segment's search is a job of its own that reads nothing another wrote, run one after another in the Toolbox
  ([D32](../decisions.md#d32---measurements-run-side-by-side-on-dev-alone)).
- The one Split serves all. No Segment draws its own.

## Files

`run_file.py`, `run_plan.py`, `workflows.py`, `steps_explore_models.py`, `steps_explore_search.py`, `run_log/actions.py`, `dashboard.py`,
`replay_recipe.py`, tests, the guide, `CONTEXT.md`, `CHANGES.md`.

## Done when

- A named split column is available to the all-row rival as indicators. Log a known but unsupported level separately from missing or unseen inputs. Reproduce each local menu and its evaluation population.
- Tests: n + 1 searches; a small category; a category missing from Validation; `"off"` gives the run it gives today, by the byte check.
- A script makes one Segment's model again, and matches.

## Comments
- 2026-12-30, by [D66](../decisions.md#d66---each-level-reads-only-its-own-rows-and-must-prove-more): 12's `segments.RowIndex.rows_of` finds a nested rule from the whole dataset's columns. Give it the parent's rows to cut from, so a branch reads no row its parent doesn't have. 14 uses the same call.
- 2026-12-30, from 12: no run asks `segments.RowIndex` yet. Hand steps the run's folder, and give each branch its rows from it. `run_plan`'s table of category searches counts every category with a Training row: leave out those under your fewest rows, and change its words where a run now makes these searches.
- 2026-12-30, maintainer, before the tests phase, **what is ready.** `branch.Branch` holds a branch's rows, columns and models, and `steps_explore_search.search_branch` searches one. `segments.RowIndex` gives a category's rows (12), `steps_explore_model_rows.comparison_rows_of` the rows two models are both judged on, and the log's `branch_opened`, `option_chosen` with `opens`, and `set_frozen` hold the tree (30).
  - *Fewest rows:* 400 Training rows for a category's own search, by 04, and at least 40 of the rarer outcome for a yes/no Target, by 41. A smaller one is a `branch_opened` row with `not_searched`, and the all-rows model serves it. Name both limits once, since 14 reads them too.
  - *Rows come from the parent:* give `RowIndex.rows_of` the parent's rows to cut from (D66). Test that the children of a split never share a row, and hold none their parent lacks.
  - *A branch needs a name of its own:* `Branch.identifier` always ends in `branch-1`, and has to count.
  - *Memory:* one branch's columns and fits are let go before the next begins. The work computer has 1 GB.
  - `"auto"` acts as `"off"` until 14, and says so. With `"off"`, a run is today's: the byte check is mine to run after.
  - *Built beside this one:* 06 and 31. Keep edits in `replay_recipe.py`, `run_file.py` and `dashboard.py` small and in your own functions.
- 2026-12-30, tests phase: the new `tests/toolbox/test_category_searches.py` (30 tests) tests one seam, the models step told a `suite.routing`, by the searches it runs, its log rows and its Artifacts, and `segments.RowIndex.rows_of(..., within=)`. Tests added to `test_run_file.py`, `test_dashboard.py` and `test_run_plan.py` hold the setting, its field and the plan's table. All new ones fail today for want of the setting, the limits, the split or `within`. The interface is in the new file's docstring. In short:
  - *The tree.* The search of all rows first, reading the named column even where it isn't offered, then each supported category's without it. Every other category, and the rows with none, is a `branch_opened` row with `not_searched` and a new code `unsupported`: `too_few_rows`, `too_few_outcomes`, `no_validation_rows`, `unseen` (no Training row) or `missing`. So the branches share out every row.
  - *The limits* are `branch.FEWEST_TRAINING_ROWS` and `branch.FEWEST_RARER_OUTCOMES`, counted on Training rows that hold the Target. The Run plan's table reads them too, and leaves out a category with no Validation row.
  - *The setting in the log.* The first branch's row has `routing`, but not where it is "off", so that "off" can give the log it gives today. The byte check of "off" is still to run.
  - *A category's model beside the all-rows model* is a new table, `table:category-searches-<Target>`, on the rows both can predict. Which one serves is 15's, so the set stays the all-rows model's, and no test reads its `branches`.
  - *Chosen here, for the reviewer:* a named column of numbers, the Target, the Unit key, one that isn't there, and one the Causal graph bars are each refused.
  - *Tried by hand on today's code, with branches made for the purpose:* a category's search gives what a Study of its rows alone gives, in this process and in one of its own; the own model loses in the Study planted for that; the Replay test's Study walks in 25 seconds, with 898 Training rows in the site it asks about.
  - *Not tested:* a time-to-event Target with a named column, two Clean datasets where one lacks the column, a Confirmation score for a category's model, and routing with `suite.search` "off". The implement phase says what each does.
  - *Expectations changed:* the lists of `suite` keys in `test_run_file.py` and `test_dashboard.py` gain `routing`.
  - *Outside Files, for later phases:* `eda_helper/rules.json` holds the Run file's keys, defaults and sentences, so the setting can't work without it; `branch.py`, `segments.py`, `run.py` and `steps_explore_run_log_search.py` hold the limits, `within`, the run's folder and the branch's row; `tests/file_seconds.json` needs the new test file's time.
- 2026-12-30, implement phase, **built.** `steps_explore_models._split_models_of` searches the first branch, then each supported category's, and gives each to the runner before the next begins. Choices the ticket left open:
  - *Same leader rule, no choice between models.* A category's leading model is first on its own leaderboard. It gets the card, the `model_fitted` row and the script. Its other fits are numbered, with their scores in `table:category-model-scores-<Target>-branch-<n>`. Its search offers no Proposal.
  - *Names and files.* A category's model is `<Target>-branch-2-ols-full`, its files are in `models/<Target>/branch-2`, and its record is `profile:category-models-<Target>-branch-2`. A log row about it names the model, so `run_log.follow_model` keeps the two searches' features and fills apart.
  - *A yes/no category whose Validation rows all have one outcome* has no search, as `no_validation_rows`: no two models can be compared there.
  - *Not tested by the tests phase:* a time-to-event Target isn't split, and its first branch's row says so. A Target whose Clean dataset lacks the column is refused. A category's model gets no Confirmation score and no script that predicts new rows, and says why. With `suite.search` "off", each category still gets its plain fits (tried by hand, as was a Target of three classes and one of noise).
  - *The Run plan refuses a bad column too,* before anything runs, so the plan reads `suite.routing`. Its table keeps a line for a Grouping column with no category big enough, with 0 categories.
  - *For the byte check of "off":* still to run. `run-log-actions.csv` gains the new parameters' meanings, and each Run file its `routing` key, so both differ from the base. Replay scripts of all-rows models should not.
- 2026-12-30, implement phase, **edits outside Files:** `rules.json` (the key, its default, its sentence); `branch.py`, `segments.py`, `fit_numbers.py`, `steps_explore.py`, `steps_explore_run_log.py`, `steps_explore_run_log_search.py`, `run_log/log.py`, `steps_explore_model_rows.py`, `steps_explore_model_details.py`, `steps_explore_model_replay.py`, `steps_explore_search_candidates.py`, `steps_explore_search_fits.py` (a branch's number, limits, rows, Checkpoints, loss and log rows); `run.py`, `records.py`, `predictions.py`, `model_cards.py` (its files and card); `replay_functions.py`, `replay_script.py`, `report_publish.py` (the script's step, and `rows.csv`'s two columns); `predict_script.py`, `report_explore.py`, `report_explore_cards.py`, `report_decided.py` (each failed or misread a category's model).
- 2026-12-30, implement phase, a warning mended in `suite_models.py`: a resample of one outcome made NumPy warn where a category has few Validation rows. The numbers are the same.
- 2026-12-30, implement phase, moved: `log_picks` and what it calls went to `steps_explore_run_log_search.py`, to keep `steps_explore_run_log.py` within its limit of lines. `test_run_log.py`'s import follows.
- 2026-12-30, implement phase, expectations and generated files: 14 Run file hashes in `test_dashboard.py` include `routing` now. The page's own script in Node gives 13 of the 14 the same, and the one with a digits key wasn't checked that way. Regenerated `dashboard.html`, `guide.html` and `docs/workflows.md`; added the new test file's time to `tests/file_seconds.json`.
- 2026-12-30, fix phase, expectations the new setting and field made old: `test_run.py`'s `PLAN_KEY_CHANGES` gains `routing`, `test_records.py`'s `ModelToWrite` gains `branch`, and `test_dashboard_graph_and_plan.py`'s recorded Run file gains `suite.routing`, in the place the built page's `runFileText` writes it in Node. That recording also lacks `columns.known_times`, which the page writes; it did before this ticket, and is left.
- 2026-12-30, fix phase, three scaling tests (`test_links.py`, `test_steps_explore_links.py`, `test_understanding.py`) had failed at 2.61, 2.65 and 2.67 times against a bound of 2.5. Run again once, one at a time, with no code changed for them, they gave 1.91, 2.07 and 2.05. The ticket's diff doesn't touch `links.py`, `steps_explore_links.py` or `understanding.py`, so this reads as the machine's load, not a slower step.
- 2026-12-30, review fixes, **fixed.** The model index's folders have names of their own in `run.py`; `loss_of_predictions` uses `_loss_on_every_unit`; the card's identifier is an `if`; the split and the Run plan count a category's rows with one function; `_add_scores` and a category's search share `_scored_fits_of`; the branch's label is made in `branch.py` alone; `CHANGES.md` says that "off" adds nothing to the log. Renamed: `split_columns`, `only_here`, `after_searches`, `is_in_category`.
  - *Lineage:* each search now adds its own entry for a column that another search made too, and its reason opens with the search it is of. A new test holds it.
  - *Cost as categories grow:* the split and the rows by part of each branch are counted in one pass over the rows, not one a category. `test_a_split_scales_as_its_categories_double` splits 96,000 rows, none of whose sites has enough for a search, and took 1.48 times as long at 4,000 sites as at 2,000 (bound 2.5). Run it with `pytest --full -n 0 -rP` by its id. No peak test: the split keeps one line for each category, so its own answer grows with them.
  - *Rows from the parent (D66):* each category's search now cuts its rows from the branch above's, with `rows_of(..., within=)`.
- 2026-12-30, review fixes, **declined, or for the maintainer.**
  - `is_in_category`, which makes a saved category's rows again, still asks the index with no `within`: its parent is every row, so its one condition is the whole rule.
  - The byte check of "off" is the maintainer's to run, by the note above, and stays open until its result is cited here.
  - A time-to-event Target isn't split, since its models have no search to repeat for each category. The log says so. The maintainer is asked to accept it.
  - "off" still writes no `routing` in the log, so that it gives today's log. A test of the tests phase holds that.
- 2026-12-30, wording phase. The beginner reader's report is [reports/13-beginner-reader.md](../reports/13-beginner-reader.md), word for word but for its local path, written as `<user folder>`.
  - *Fixed:* stops 3 (the log names the table's whole id), 5, 7 ("all-rows model" everywhere), 12, 13, 15 and 16, and the tangled clause of 4. The Dashboard field and the guide say that the Run plan's cost is for Grouping columns only (6). The Run plan caption's limits are in plainer sentences (part of 11). `CHANGES.md` says "leading model", not "best".
  - *Left for the user:* 1 and every "serves", 2, the counts in 4, 8, 9, the model's number in 10, 14, 17 and the rest of 11.
  - *Outside Files:* `steps_explore_run_log_search.py`, `predict_script.py` and `replay_script.py`, for this ticket's own sentences; `dashboard.html` and `guide.html` regenerated.

**Rows for the one-function table.**

| Task | Function |
| --- | --- |
| Each category's Training and Validation rows, and why it has no search of its own | `branch.category_rows_and_support_of` (0.7's 13) |
| A branch's number or label, from its identifier | `branch.number_of_branch`, `branch.label_of_branch` (0.7's 13) |
| The column the Run file routes by, and why a column can't be | `run_plan.routing_column_of`, `run_plan.routing_refusal_of` (0.7's 13) |
| Whether each row is in a saved category | `steps_explore_model_replay.is_in_category` (0.7's 13) |
| The ranking loss of predictions already made, on some rows | `steps_explore_search_fits.loss_of_predictions` (0.7's 13) |
| Writing each Target's picks to the log | `steps_explore_run_log_search.log_picks` (moved by 0.7's 13) |
| Writing a split to the log | `steps_explore_run_log_search.log_split` (0.7's 13) |
- 2026-12-30, maintainer, **joined with 06 and 31.** Each category's fits have their raw statistics, on its own rows alone, and its leading model's predictions are in `table:category-kept-predictions-<target>-<branch>`. The reader's stop 1: naming a column doesn't cost the all-rows model its rows with none, since a category's missing values are read as a level of their own, unless no Training row has any. The log now says "predicts none of these rows" where Training holds none like them, and "serves" elsewhere. Time-to-event Targets stay without category searches: accepted, and said in the log.
- 2026-12-30, **byte check,** 37ba21a8 to 2e2bfebd: 44 of 3,785 files differ, from the `routing` setting, its text in the log's dictionary, the Dashboard and the library, and the Run plan's table, which now counts the categories a run would search. No model, score or script. With no column named, a run is as before.

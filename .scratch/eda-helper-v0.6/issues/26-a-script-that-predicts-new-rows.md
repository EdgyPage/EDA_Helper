# 26: A script that predicts new rows

Type: task
Status: resolved
Blocked by: 23, 24, 44 (joined columns wait for 25)

## What to build

[D04](../decisions.md#d04---what-a-replay-shows) and [12](12-the-replay-script-s-shape.md).

- One self-contained script a model: it reads new Raw data, cleans it, makes the features from what was learned on
  Training, loads the weights and writes the predictions with their intervals. It never fits.
- Lags and group aggregates take earlier rows from the Study's Raw data, with a warning if its hash differs. If the
  file is gone it reads the Clean dataset (D22). Without either those values are missing, and the script says which rows that touches.
- A level or a missing value Training never held is treated as the Toolbox treats it, and counted in the output.
- Other data and other versions are warnings (D21).

## Files

24's modules and functions, 23's module, tests, the guide, `CHANGES.md`.

## Done when

- Tests: given the Confirmation rows as if new, it gives the published predictions; a new level, a missing column and
  an empty file each give a clear message.
- It covers every model 25 does.

## Comments

- 2026-12-25, maintainer. A script is two files, a short one to read and its functions beside it:
  [D30](../decisions.md#d30---a-replay-script-is-two-files).

- 2026-12-26, maintainer. **Built beside 25's last part (2c),** which adds what comes from other datasets to the same modules
  (`replay_recipe.py`, `replay_script.py`, `replay_functions.py`).
  - Put what is new here in a module of its own, with small, named calls into those three, and move nothing in them. 42 is about to merge:
    a model may read its skewed columns through a power, and a pair may be made from straightened columns.
  - Cover every model, feature, fill, interaction, prepared column and Cleaning script that dev's Replay scripts cover today. A model
    that reads a joined column or a summary gets no predicting script yet, and the Report says so. The maintainer adds those once 2c is in.
- The script is read by a person who wants predictions for a new file: `predict` first, short, with the file to read and the file
  to write at the top. It is two files, like a Replay script (D30), and shares its functions file where the two need the same code.
- It never fits. What was learned on Training (bins, means, fills, powers, knots) has to be there without the Training rows:
  take it from the weights file and the recipe, and say in the Comments what each was missing. A test runs it in an empty folder
  that holds only the script's two files, the weights and the new rows, with the Study's data out of reach, for a model that has no lag and
  no group aggregate.
- "Don't demand compliance" (D21) and D33 hold: a new level, a missing value, an extra or a missing column, another version and other data
  are warnings with counts wherever a prediction can still be made. A missing column the model needs is treated as missing
  values, and the output says so for every row; only where nothing at all can be read does it stop.
- The output keeps the new file's own rows and order, with the prediction, its interval or the chance of each class, and one column that
  says what was unusual about the row.
- 23's record of the software, 44's log and 45's page: a model's life and card name its predicting script beside its Replay script.
- The published Report's packet is the one the scripts go in. The run's working packet may hold cards from an earlier pass with no script:
  say if that matters here.

- 2026-12-26. **Tests phase.** `tests/toolbox/test_predict_script.py` (new; its docstring states the seam), four tests in
  `test_replay_models.py` for every saved model of its walk and one for a joined column, and one in `test_replay_prepared.py` for a
  Cleaning script, zones and prepared columns. The seam is what a run leaves in `packet/predict`: `<model>-predict.py`, its functions
  file and `<model>-predict.json`, run in a Python with no Toolbox, against the run's own predictions of the rows it held back
  (`suite_models.predictions_of`) and `FittedModel.predict` on the same new file. Also `predict_script.write_predict_script(recipe)`
  and `predict_script.reason_without_script_of(model)`.
  - Choices made here: a folder of its own, since `test_replay_models.py` holds that `packet/replay` has no other functions file; a
    recipe of its own, so 24's stays as it is; a row a Cleaning script takes out keeps its place, with no prediction and that script named.
  - For the builder: the new file can hold rows the Study has too, so a rolling count must not count one twice. The baseline of
    a time until an event has no card and no weights, so the README names it with the reason. `Run.model` opens no model that reads a
    lag and none on a searched list. The intervals of `items` widen two quantile fits
    (`quantile_ends`), whose coefficients no weights file holds. No test says whether a class Target's `prediction_set` is a column too.
  - `tests/file_seconds.json` needs the new file's time once the scripts are built.

- 2026-12-26. **Implement phase.** `predict_script.py` makes the recipe and the two files, and `predict_functions.py` holds the
  functions they copy. The recipe is 24's of the same model, each step that learns replaced by one given what it learned.
  - What was missing without the Training rows: the weights file has the levels and numbers of the fit alone. 24's recipe and the log
    leave out every fill's value, clipping limit, bin cut, spline knot, level count, mean Target, TF-IDF weight, cluster centre,
    interaction mean and pooled level. So 24's data steps are run once more on the Clean dataset when the Report is published, once
    for each Target, and what they learned goes in the predicting recipe (about 5 s for the models walk's 141 scripts).
  - The mean Target of a level: a script takes the row's own Unit out of it, read from the Study's rows, where the run held back rows of
    Units that Training holds. `FittedModel.predict` doesn't, so the two differ there. The script gives what the run published.
  - A new row that the Study has too, with the same Unit, date and value, takes that row's place in a history, and counts once.
  - A history keeps the run's `cuts`, so a new row reads nothing from before the last one.
  - No `prediction_set` or `decision` column: the ticket asks for the chances.
  - A Cleaning script that isn't found or stops with an error is a warning on every row, and the rows are read uncleaned.
  - The run's working packet: the scripts are written with each Report, so a card in it from a pass before needs nothing. An older
    Report's scripts are taken out of it, as 24's are.
  - **For the maintainer:** `run.model(target, "bayesian_network").predict` measures a skewed Target's interval from two lines fitted on
    the network's own columns, but the run calibrated its width on the lines of the full list. The tests hold the script to the
    Toolbox, so it does the same. The models step fits and keeps those lines (`network_quantile_ends`), one more pair of fits for a run
    with a graph and a skewed Target.
  - Edits outside Files, each needed: `steps_explore_model_intervals.py` and `steps_explore_models.py` keep the Predictors and levels
    of the interval's lines, and the network's own; `report_publish.py` writes the scripts and takes out an older Report's;
    `report.py` (`ReportLinks.scripts`), `report_explore_cards.py` and `report_decided.py` name a model's scripts on its card and life;
    `tools/toolbox_registry.py` lists the two modules; `CONTEXT.md` has the new word; `eda_helper/guide.html` was built again;
    `tests/file_seconds.json` has the new test file's time.
  - In 24's modules, only `replay_script._definitions_text_of` changed: it takes which modules hold the steps' functions.

- 2026-12-26. **Fix phase.** A shared copy (`run.export_topics`) holds no scripts, as it held no Replay script before, but its cards and lives
  linked them, so every share of a models page was refused. Edit outside Files, needed for that: `report_share.py` takes the paragraph on a
  model's scripts out of the copy's pages (`predict_script.without_scripts`). `test_run_log.py` has a test that shares every Topic.

- 2026-12-26. **Review fixes.** Fixed: each Standards finding but those answered below, and Spec 1 and 3.
  - A script whose number has no interval says why (`tell_no_interval`), and so do the packet's README and the Report. It happens where
    the two lines of a skewed Target didn't converge or weren't saved, or the run calibrated no interval.
  - A step's full-length columns are held for one model at a time (`_TrainingRows.let_go_of_all_but`); what a step learned is small and
    kept for the Target, so nothing is learned twice.
  - Cost of `write_predict_scripts`, in `test_predict_script.py` on models made by hand, each with 3 sets of curves no other reads:
    2.0 times the time from 250,000 to 500,000 rows (2 models), 1.8 times from 4 to 8 models (100,000 rows), and a flat peak from 1 to 8
    models (200,000 rows; 36.8 to 133.1 MiB without the fix). Run again with
    `tools/run_tests.py scaling -n 0 -rP -k writing_the_scripts`. The network's own pair of quantile fits has no measurement of its own: it is
    the fit the step already does for the Target, on the graph's columns, once for a Target with a graph.
  - Outside Files: `steps_explore_models.py` (`_record_quantile_ends`, a name only) and `CONTEXT.md` (**Recipe**).
  - Declined, Standards 8: the csv module takes a row at a time and keeps each cell's text, which pandas doesn't for a row with too many
    cells. A comment in `write_predictions` says so.
  - Declined, Standards 9: `joined` holds at most `COMBINED_LEVELS` levels, the run's own cap, so the loop is over a small count.
  - Declined, the smells: the fitting repeated beside `replay_functions` stays, since this ticket moves nothing in 25's modules (above); a new
    Replay step's few entries are each a different fact about it; `behind` is the word of `ReplayedModel.names_behind`; splitting
    `predict_script.py` waits until the joined columns are added to it. `reason_without_script_of` is now 24's own, imported.
  - **For the maintainer**, Spec 2: the baseline of a time until an event has a Replay script and no predicting script. The run saves no
    weights for it, and it gives every row the same risk. The README says so. Say if it should have one.

- 2026-12-26. **Wording phase.** The beginner reader's report is
  [reports/26-beginner-reader-first.md](../reports/26-beginner-reader-first.md), as given but for one path, written with `<user folder>`.
  - Reworded, with the same claims: stops 8 and 9, 11 to 14, 17 to 19 and 21, and the wording in stops 1 to 3, 7, 10, 16 and 20.
    A row with no prediction is now told apart: the row has no number for a Predictor, or the model has no way to read its level.
  - A script that reads the Study's rows takes `rows.csv` from the packet it is in, so its opening and the README now say to leave it
    there, and the README shows the command with the Study's folder last.
  - Left for the user, since each changes what is said or done: the interval's level as a number (stop 2); that a Unit had no earlier row
    in the window (3); reasons that follow from one missing column, their order, and dates outside Training (4 to 6); the column's name
    (7); the model named as the example (10); the functions file's name (15); how to read a predictions file (16); what to do about a
    missing interval (20); rounding (22); and claims A to E.
  - Outside Files: `eda_helper/guide.html` was built again.

### Rows for the one-function table

| Task | The one function |
|---|---|
| The predicting scripts of a run, in its Data packet | `predict_script.write_predict_scripts` (0.6's 26) |
| A predicting script from its recipe | `predict_script_text.write_predict_script` (0.6's 26) |
| The paragraph naming a model's scripts, on its card and its life | `predict_script.scripts_html` (0.6's 26) |
| Each row's level of a category as text, None where missing | `predict_functions.level_texts_of` (0.6's 26) |
| One reason for each cause of what is unusual about a new row | `predict_notes.settle_notes` (0.6's 26) |
| A skewed Target's quantile fits, shared and the network's own | `steps_explore_model_intervals._ends_fitted_on` (0.6's 26) |
| Another dataset's rows read onto the rows by the one rule, with nothing printed | `replay_functions.join_linked_columns` (0.6's 26, from 25's `add_linked_columns`) |
| Another dataset's rows for a predicting script, from a file, the Study or both | `predict_linked.read_linked_dataset` (0.6's 26) |
| A file's rows that the Study doesn't have, added to its own | `predict_linked.with_given_rows` (0.6's 26) |
| The power of each number a pair is made from | `replay_functions.pair_powers_of` (0.6's 26) |
| A new row's number read through the power a pair's step gives it | `predict_functions.numbers_through` (0.6's 26) |
| The smallest value above zero, which Box-Cox raises a lower one to | `suite_transforms.lowest_above_zero_of` (0.6's 26) |
| Which rows of a given file prepare would leave out | `predict_linked.left_out_rows_of` (0.6's 26) |

- 2026-12-26. **Test fixes.** Outside Files: `test_report_explore.py`'s byte-for-byte rebuild now copies the run's `models` folder beside
  its log. The predicting scripts read the weights there, so without them the rebuilt cards named no predicting script. No assertion changed.

- 2026-12-26. **Finish phase, as far as it goes before 25's 2c.** The Status is `open` again: joined columns and 18's summaries are added
  once 2c is in. What the maintainer asked for, by number:
  1. The baseline of a time until an event has no script, and the README's sentence says why. Nothing changed.
  2. **The network's interval was a fault, and it is mended.** The run set the width on the lines of the full list
     (`_predicted_ends_of(quantile_ends, rows, ...)`), and `_replay_of` in `predictions.py` fits its lines on the network's own rows.
     The network's card held the same half width as OLS's in each of the made Studies. The models step now fits the
     network's own two lines, calibrates on them, and says so in the intervals table's caption. The Confirmation step
     rebuilds them for the published coverage. `predict` needed no change: it already read those lines.
     - 48 made Studies (400, 800, 1,600 and 3,000 rows, 12 of each; a lognormal Target; 10 numbers and a category offered, 3 of them in
       the graph; in half the graph holds every cause). Coverage of `predict`'s intervals on 4,000 fresh rows each, with an aim of 90%:

       | Rows | Before | After |
       |---|---|---|
       | 400 | 96.9% | 91.2% |
       | 800 | 94.6% | 89.2% |
       | 1,600 | 93.0% | 90.2% |
       | 3,000 | 92.3% | 89.9% |
       | All 48 | 94.2% (89.3% to 98.7%) | 90.1% (82.4% to 95.0%) |

       The mean gap to 90% fell from 4.2 to 2.2 points. In the middle Study the interval is 6% narrower (45% narrower to 8% wider). OLS's
       intervals didn't move. The coverage the run publishes from Confirmation was 89.9% and is 90.2%: it was right for the lines it used,
       which weren't `predict`'s. The spread after is that of a width set on a few hundred Validation rows or fewer.
     - `test_a_skewed_target_s_interval_holds_the_share_it_was_calibrated_for` in `test_replay_models.py` fails on 47737fca for the network.
  3. `outside_training` is yes or no, and `check_this_row` names each column outside and how far the furthest is. A script checks the
     columns the model's Predictors are made from, dates among them, and then what is made from them where that isn't told already.
     The date by which a Unit's earlier rows are found isn't checked, or every later row would say yes. A model that reads parts of
     the date does say yes for every row after Training's last date.
  4. and 5. In the script's comments and opening, the README, the guide and the print. `prediction_interval_level` is the level.
     A row whose Unit has no earlier row in the window says whose and which window.
  6. One reason for one cause (`predict_notes.settle_notes`), the most serious first. `uncertain_because` is `check_this_row` in
     `FittedModel.predict`, `conformal`, the tests, `copilot/10` and its tasks too.
  7. The README and the Report show the model picked for each Target. The functions file is `<model>_predict_functions.py`.
  8. `predict_script.py` is four modules: the scripts of a run (`predict_script`), a recipe (`predict_recipe`), what its steps learned
     (`predict_learned`) and the two files (`predict_script_text`). What a script says of a row is in `predict_notes`, beside
     `predict_functions`. The longest is `predict_functions.py`, 942 lines.
  9. **The network's own pair of quantile fits,** with their predictions of the Validation rows, on four columns with half the rows in
     Training. Run again with `tools/run_tests.py scaling -n 0 -rP -k network_s_own`:

     | Rows | Seconds | Peak MiB |
     |---|---|---|
     | 25,000 | 0.13 | 3.6 |
     | 50,000 | 0.30 | 7.3 |
     | 100,000 | 0.67 | 14.5 |
     | 250,000 | 0.83 | 15.1 |
     | 500,000 | 0.73 | 16.0 |
     | 1,000,000 | 0.89 | 19.1 |

     Twice the rows take about twice of both until Training has 50,000, the most a quantile fit reads, and little more after.
  10. **What it adds to a run.** On the models walk of `test_replay_models.py` (141 scripts, 1,200 rows): 8.1 s and 14.7 MB of the packet's
      31.7. On the walk of `test_predict_script.py` (9 scripts, 1,500 rows): 0.5 s and 0.7 MB of 1.8. No file is near 20 MB. The largest is
      0.18 MB, the functions file of a gamma regression with interactions, then kNN's (0.16) and a random forest's (0.16). Most of each is
      copied code, the same for every row count: the levels and words a recipe holds are all that grow. The weights are apart, in `models`.

      Coordinates: the range of a latitude or a longitude is taken outwards to a tenth of a degree, since the packet gives no row's place.
      `test_report_explore_features.py` caught the exact ends.

  | Where | Before | After |
  |---|---|---|
  | Cell, a new level | "level 'south' of site, which no Training row held", then "no prediction, since the model has no way to read the row's site" | "no prediction, since the model has no way to read site 'south', a level no Training row held" |
  | Cell, no order in the window | "no prediction, since the row has no number for amount_rolling_7d that the model can use" | "no prediction, since customer_id C085 has no amount in the 7 days before the row's order_date (used for ...)" |
  | Cell, one column gone | five reasons, such as "priority_ordered_code -1.0, below every Training row's (0)" | "no prediction, since the file has no column priority (used also for ...)" |
  | Cell, a gap filled | "distance_km missing", then "distance_km's missing value filled with 51.017, the Training median" | "distance_km is missing, so filled with 51.017, the Training median" |
  | Cell, outside | "distance_km 900.0, above every Training row's (85.457)" | "outside Training: distance_km 900, 814.543 above the highest there (85.457)" |
  | Print, first line | "8 rows ... 0 rows got a prediction." | "0 of 8 got a prediction, and the lines below say why." |
  | Print, new | none | the predictions' lowest, middle and highest, rounded; "Each interval is at the 90% level: ... New rows can fall outside theirs more often."; "4 of 8 rows are outside what the Training rows held ... don't trust one there." |
  | Print, no interval | "The predictions have no interval, since ..." | the same, then "Use another model of the Target that has one, or read this one's median error on its Model card." |
  | Script, opening | "If a step reads the Study's own rows, keep it in its Data packet instead" | "It never needs the Study's data." or "It needs the Study's data each time it runs: it works out amount_lag ... from the Study's own rows." |
  | Script, the rows step | "the model never saw one like it" | "That looks at one column at a time, so it misses an unusual mix." |
  | Script, the interval step | "The run chose the half width that held the share of the Validation rows it was asked for." | "wide enough to hold the share `level` of the Validation rows. New rows can fall outside theirs more often. It was only checked on rows like Training's: don't trust one where `outside_training` is yes." |
  | README | "then `prediction` with the two ends of its interval, ..." | a table of each column, then "How far to trust it", "What stops a prediction" and "Where to run it" |
  | README, no interval | why alone | what to do first, then why |
  | Report | "such as predict/fuel_cost-baseline-full-predict.py" | the script of a model picked |
  | Intervals table's caption | "shared by every model" | "shared by every model but the Bayesian network, which has two of its own on the columns its graph gives it" |

  - Outside Files, each needed for the above: `steps_explore_confirmation.py`, `conformal.py` and `predictions.py` (the column's name),
    `docs/guide/conformal-prediction-intervals.md`, `copilot/10` and `tools/copilot_tasks/10` (the column's name alone),
    `tests/repo/test_copilot_files_10_and_11.py`, `CONTEXT.md`, `tools/toolbox_registry.py`; `guide.html` and `dashboard.html` were built again.
  - The guide's and the reader's new text hasn't been read by the beginner reader again.

- 2026-12-26. **What joined columns and summaries will need, by file.**
  - `predict_learned.py`: an entry in `_LEARNED` for 2c's join and for each summary. Neither learns: each reads the linked dataset, so it is
    given as it is, as `_history_given` gives a history. `TrainingRows` runs 2c's steps too, which read another dataset's `split`: it holds
    one Clean dataset's today.
  - `predict_script_text.py`: a step for each in `STEPS`, and its columns in `READS_EARLIER`, so the opening says the script needs the
    Study's data. `RECIPE_VERSION` goes up.
  - `predict_recipe.py`: `_made_steps_of` puts the linked dataset's own steps before the join; `_raw_types_of` reads the types of one dataset;
    `made_from` has to give a joined column the new row's key and date, as it does for a history, so that a key with no match is told once.
  - `predict_functions.py` (942 lines) has little room: put the reading of a linked dataset in a module of its own and add it to the modules
    `write_predict_script` names. It needs a note, `only_if_felt`, for a key that has no match and one for a match with no known value.
  - `predict_script.py`: `_reason_of_the_run` asks 24's `reason_without_script_of`, so a model has a script once 2c lets it through.
  - Tests: `test_a_model_that_reads_a_joined_column_gets_no_predicting_script` goes, and the 40 made Studies of 2c predict too.
  - **When dev is merged, 42's models need the same:** `predict_learned` a power learned on Training for `straighten_columns` and for each
    `straightened` number of a pair, and a step given it. This branch has neither.

- 2026-12-26. **For ticket 30**, what the Copilot files should say.
  - A run leaves `packet/predict/<model>-predict.py` for each saved model. Run it with the new file and the file to write. It needs no EDA Helper.
  - Read `outside_training` first: where yes, don't trust the interval. Then `check_this_row`. Then `prediction_interval_level`.
  - The check looks at one column at a time. New rows can fall outside more often than the level says.
  - Whether a script needs the Study's data is in its opening. A Unit with no recent row can have no prediction.
  - `copilot/10` has the new column name for `FittedModel.predict` already. That one has no `outside_training` and no level column: its
    level is `card["conformal"]["coverage"]`. Both files' measured evaluations are of the old name.
  - Before 0.6, `predict` gave a Bayesian network's interval for a skewed Target too wide on average. Run explore again.

- 2026-12-26, maintainer. The [byte check](../../byte-check/170646d9-37ee21a4.md) of the first part finds 329 of 3,745 files different: the predicting
  scripts and what lists them. No score, setting or interval of the example moved; it has no network on a skewed Target.
- 2026-12-26, maintainer. **Part 2 is the build now under way, and the last.** dev is merged in, with all of 25, 34's log and 42.
  - **Straightened columns and pairs (42):** a model that reads a column through its power, and a pair made from straightened columns,
    predict as the run does, with the power and the smallest Training value taken from what was learned. A test holds each of
    the seven models that can take it. Until this is in, such a model's script would be wrong: no script may be written that
    skips it.
  - **Joined columns and 18's summaries (25's 2c):** the script takes a new file for the Target's rows and, for each linked dataset, the
    file with its newer rows, joined with the rows the Study holds where the person wants both. It says at the top which files it
    needs. The join is 25's one rule, same-day rows included. A linked file that isn't given falls back to the Study's rows, then
    to missing values, each with a count and a warning.
  - **`outside_training` and dates:** check what the model reads, such as the month or the days since a date, and never the raw date
    itself. That new rows are later than Training's last date is said once, in the opening print, with the count and how much
    later. A row isn't flagged for it alone.
  - `FittedModel.predict` in the Toolbox gives `outside_training` and the interval's level too, by the same code, if that is small.
  - The script against the run: for every model kind and on 25's joined and made Studies, the Confirmation rows given as a new file get
    the published predictions and intervals to 1e-9.
  - 25's list "For ticket 27" says what is left for 27 of the scripts' links and marks. Don't do those here.
  - Finish with the Status `resolved`.
- 2026-12-26, maintainer. After the merge the predicting modules read a model's columns through `ReplayedModel.home()`, and name changed and
  added Raw data files by `changed_files_of` and `added_files_of`, as 25 left them. A model with a link gets no predicting script for
  now (`_reason_of_the_run`). `test_predict_script.py` and `test_predict_notes.py` pass; the wider tests weren't run on the merge.
  `test_replay_models.py`'s five tests of predicting scripts may fail for a model that took `straightened`: that is this part's work.

- 2026-12-26. **Tests phase, part 2.** At part 1's seam, what a run leaves in `packet/predict`, run in a Python with no Toolbox:
  joined columns in `test_replay_joined.py` (its docstring states the new names), straightened columns and pairs in `test_replay_models.py`,
  every saved model of the made Studies in `test_replay_made_studies.py`, dates and `FittedModel.predict`'s two new columns in
  `test_predict_script.py`, and one date in `test_predict_notes.py`. Every comparison with the run now covers the interval's two ends, to 1e-9.
  - **Names these tests chose:** `LINKED_ROWS` (a file for each linked dataset, by its name) and `ADD_STUDY_ROWS` at the script's top, and the
    arguments `clean-bakes-1=<file>` and `--without-study-rows`. The screen says "wasn't given", "own day" (D33), "later than" and, as a Replay
    script does, "N of M rows read at least one row of clean-bakes-1".
  - **What they found.** A model that straightens its own columns predicts right already, since its weights hold the power, so those tests
    pass and only guard it. A pair of straightened columns doesn't: a deviation stops the script with a TypeError. Two made Studies' models
    with interactions predict wrong numbers without a word (`elastic_net`, seed 0; `approximate_kernel_svm`, seed 1): the likely cause is the
    same, but it wasn't traced. The other scripts of the kept
    made Studies match to 1e-9 where no dataset is linked.
  - **For the builder.** A given row counts once with the Study's only where every value is the same: nine bakes share an order and a time and
    differ. A category no Training row lacked gives no prediction where its dataset has no row, as `FittedModel.predict` does. No test of
    how a given file's join grows was written, as its function has no name yet: add one (`tests/toolbox/performance.md`).
  - Part 1's `test_a_model_that_reads_a_joined_column_gets_no_predicting_script` is gone, and its test of a date outside Training is
    rewritten, both by the maintainer's note on part 2. `tests/file_seconds.json` needs the new times once the scripts are built.

- 2026-12-27. **Implement phase, part 2.** A pair's steps are given each number's power and its smallest Training value, which was the silent
  fault in the two made Studies too. A new module, `predict_linked.py`, reads another dataset's rows from a file, the Study or both, and joins
  them by 25's rule. A date is only counted. `FittedModel.predict` gives `outside_training` and the interval's level.
  - Run: every test the tests phase wrote, but for the made Studies' under pytest: their predicting test was called directly on the 10 kept
    and on 16 more with a link, and all match to 1e-9. Reading a file with the Study's rows takes 2.19 times as long at 500,000 new rows as at
    250,000, and its peak grows from 191 to 351 MiB: `tools/run_tests.py scaling -n 0 -rP -k given_file`.
  - **Choices.** Whether a row of a file is the Study's too is judged on the columns the model reads: two that differ only in another column
    count once. A file's rows that prepare would leave out (copies, a repeated key, a failed rule) are left out. Whether a time has no hour is
    the run's answer, never that of the few new rows, so a cutoff given as a date alone is read as midnight where the run's had hours, and
    the screen says so. A dataset with no usable file is read from the Study even with `--without-study-rows`.
  - **Left as it is.** A level of another dataset's category that the run read as its rest ("other") isn't told apart from a new one, so a new
    one is read as "other" with no note. A time until an event's `FittedModel.predict` has no `outside_training`: its card holds no ranges.
  - **Two edits to the tests phase's tests, neither to an expected value.** `published_predictions_of` stopped at a card with a width for each
    level, which 16 models of the walk have: it now gives each row its level's. The test with none of the Study's data read what the run
    published from the copy it had just emptied: it reads it from the walk.
  - Outside Files: `replay_functions.py` (`join_linked_columns` and `pair_powers_of` taken out of two functions), `suite_transforms.py`
    (`lowest_above_zero_of`, likewise), `data_quality.py` (a hint taken off `COMPARED_BY`, so a script can copy it), `predictions.py`,
    `tools/toolbox_registry.py`, and `guide.html` built again. `tests/file_seconds.json` still needs the new times.

- 2026-12-27. **Review fixes, part 2.** Fixed: Standards 1, 3 and 4, the table's missing rows (2), and the judgement calls but one.
  `linked_rows` is now a record, `LinkedFiles`, called `linked_files` in the script too. The script's `LINKED_ROWS` keeps its name.
  - Spec c1: the comparison stays on the columns the model reads, since a person's file may lack the others, and then no row would match and
    every shared one would count twice. The screen now says how many rows counted once and by what, or how many of a fixed dataset gave
    way (`tell_rows_in_both`, with a test), and the README and the guide say it too.
  - Standards 2, not done: one function for `left_out_rows_of` and prepare's `data_quality` step would change `steps_prepare.py`, which is outside
    Files and which this ticket works without. **For the maintainer:** a function in `data_quality.py` that gives the failing rows, the copies
    and each key's repeats among the rest would serve both.
  - Declined, `add_linked_rows` printing beside `say_rows_matched`: that one compares each count with the run's own, and new rows have none.
  - Declined, Spec a1: `predict` marks a row as it reads each column, and `settle_notes` needs a
    recipe's `made_from` and fills, so sharing it isn't small. `test_the_toolbox_says_which_rows_are_outside_training_as_the_script_does`
    holds the two together.
  - Spec a2 is the finish phase's. Spec a3: the made Studies' test is marked slow, and this phase may not use `--full`, so it was called directly
    again after these fixes: the 10 kept seeds and 4 more with a link (6 to 9) all match to 1e-9. It still has to pass under pytest, in the nightly.
  - Outside Files: `guide.html` was built again.

- 2026-12-27. **Wording phase, part 2.** The beginner reader's report is
  [reports/26-beginner-reader.md](../reports/26-beginner-reader.md), as given. Part 1's was at that path, and is now
  [reports/26-beginner-reader-first.md](../reports/26-beginner-reader-first.md).
  - Reworded, with the same claims: stops 4, 6, 7 and 10 to 13. In stop 8, only what `only_dates` says. For stop 9, `predict`'s
    docstring now points to the predicting script. For stop 14, the README's linked command is the picked model's, where that reads
    other datasets.
  - Left for the user, since each changes what is said or done: a missing outcome time (stop 1 and claim A, and step 9's comment in 8);
    what `outside_training` = no covers (2 and B); a mistyped dataset name (3); one fill named of several (5); the same prediction on
    every row (15 and D); and the interval's width on filled rows (C).
  - Left as it is: the comment repeated for each dataset (8), since each step has its own.
  - Not done, outside Files: `copilot/10-a-run-s-models-afterwards.md` (16).
  - Outside Files: `predictions.py` (the docstring), and `guide.html` was built again.

- 2026-12-27. **Finish phase, part 2.** The Status is `resolved`. Outside Files: `tests/file_seconds.json` has the time of
  `test_predict_linked.py`. Those of the files that only grew (`test_replay_joined.py`, `test_replay_models.py`,
  `test_replay_made_studies.py`, `test_predict_script.py`) weren't measured again: a nightly's logs give them.
  The made Studies' predicting test is still to pass under pytest, in the nightly.

- 2026-12-27. **The maintainer's answers on the reader's stops, part 2.** Built test-first.
  - **Stop 1, no outcome time.** A new row without one reads every row known before its earlier cutoff, or with none, by now: the
    computer's clock, so a row dated later than now isn't read, and is counted. `AS_OF` at the script's top names an earlier time. It then
    limits every new row, those with an outcome time too, since that is how things stood. A date alone is the end of that day. The time
    since the last row is counted to the same moment, so a model that reads it can predict otherwise than when the time was there. A row
    with an outcome time but no earlier cutoff still reads nothing, as in the run, and now says that this is why.
    `FittedModel.predict` reads no other dataset, so nothing of this is for it.
  - **Stop 2.** `outside_training` is yes for a row that got nothing from a dataset: a missing or never-seen key, no row in time, or only
    empty values. A row that got some values isn't marked. `predict` can't tell, as it is given the values: its docstring says so.
  - **Stop 3.** An unknown name, a path that isn't there, a file that can't be read, and a Study's folder that isn't one are refused, for
    every predicting script. A name changed in `LINKED_ROWS` must be there too. A file with a header alone still gives way to the Study's rows.
  - **Stop 5.** Each row names what was filled on that row. A category read as missing isn't a fill, and isn't in that list.
  - **Claim D.** Said first where every prediction is the same. The cause and the examples are given only where no key is in both.
  - **Claim C.** One note a row, for those that got nothing. The README and the guide say it of any filled value.
  - **Stop 8.** The steps of a second dataset say "The same as step 3, for ..." and only what is new.
  - **Item 9, done:** `data_quality.faulty_rows_of` serves prepare and the script. Five prepare runs (this ticket's four datasets, and one
    with a rule, copies and a repeated key) at e0513017 and here leave the same 828 files, the same but for step times once
    `byte_check.without_noise` is applied (the Dashboard differs in line ends alone, from how the old copy was unpacked).
  - **Tests of the tests phase that changed,** by these answers: `test_a_given_file_that_lacks_something_is_a_warning` no longer has the
    file that isn't there, which is now refused and has its own test. `test_an_argument_it_doesn_t_know_...` gives a file that exists.
  - Outside Files: `steps_prepare.py`, `data_quality.py` and its test (item 9), `replay_script.py` (`sentences_on` out of `comment_on`),
    `predictions.py` (docstring), `copilot/10` (the reader's 16), and `guide.html` built again.
  - Left as it is: a new row with no date has no history of its Unit's earlier rows, where a model reads one. The README now says so.

  | Where | Before | After |
  |---|---|---|
  | A cell | clean-sites-1 has no row of the same site (where `shipped` was missing) | none, as the row now reads it; or "no row of clean-sites-1 is read for a row with no promised" |
  | A cell | clean-bakes-1 has no row of the same order_id known before ... (used for a, b, c and 4 more), so a is filled with 200.353, the Training median | outside Training: clean-bakes-1 has no row of the same order_id known by now, so 3 values are filled: a with 200.353, the Training median; b with ...; c with ... |
  | A cell | nothing | the interval may be too narrow, since it was measured on rows with their values from other datasets |
  | Screen | nothing | 5 of 6 rows have no shipped yet. Each reads the rows of clean-bakes-1 known by now, 2026-12-27 03:57. |
  | Screen | The predictions run from 441 to 441, and half are at or below 441. | Every row got the same prediction. (first) ... The prediction is 441. |
  | Screen | nothing | No new row has the site of a row of clean-sites-1. Unless it holds nothing for these rows yet, the likely cause is that the two files write it in different ways: a new row has site 'S-Hull', and clean-sites-1 has site 'Hull'. |
  | Screen | ... are outside what the Training rows held | ... are outside what the Training rows held, or got nothing from another dataset |
  | Refusal | The file x.csv, given for clean-bakes-1, was not found, so the rows of clean-bakes-1 in the Study are read. | Nothing was predicted: The file x.csv, given for clean-bakes-1, was not found. Correct its name, or leave it out to read the rows of clean-bakes-1 in the Study. |
  | Refusal | The Clean dataset clean-bakes-1 was not found in bakes=newer.csv either. | Nothing was predicted: This script doesn't know the argument bakes=newer.csv. It takes ... |
  | README, `outside_training` | outside what the Training rows held, else `no` | outside what the Training rows held, or the row got nothing from another dataset the model reads, else `no` |
  | README and opening | nothing | the key and time columns of each dataset, what a missing outcome time does, and `AS_OF` |
  | Guide | nothing there that matches the new row | nothing there for the new row. `outside_training` is then yes too |

- 2026-12-27. **How the script's run grows,** as a whole, for the forest that reads all three datasets, from 100,000 new rows and a
  file of 400,000 bakes, read with the Study's. The best of 3 runs of each, starting Python and reading the weights included:

  | New rows | Rows in the file | Time | Peak memory |
  |---|---|---|---|
  | twice | the same | 1.48 times | 1.22 times |
  | the same | twice | 1.26 times | 1.43 times |
  | twice | twice | 1.68 times | 1.52 times |

  Twice of both takes less than twice, partly as some of the run is the same whatever the size. The join alone, which has no such part,
  takes 2.20 times as long at 500,000 new rows as at 250,000 (the bound is 2.5), and its peak grows 1.84 times:
  `tools/run_tests.py scaling -n 0 -rP -k given_file`.

- 2026-12-27. **Tests, part 2.** The made Studies pass under pytest with `--full`: 21 tests, the 10 kept Studies, both ways. The four files of
  the predicting and Replay scripts pass with `--full -m "not scaling"`. `near e0513017` had one failure, `copilot/10` over 9,000 characters with
  Windows line ends, which is fixed: this ticket's own new rule there was made shorter, and no older teaching was cut. After those runs one
  note was reworded ("no row of ... is read for a row with no ..."), and the tests of it were run again. `tests/file_seconds.json` has the times
  of the four that grew, measured here and not on CI, so the next nightly's logs should replace them.

- 2026-12-27. **For ticket 27, what is left now that both scripts are written.** By its lines and 25's list.
  - *A recipe for every model, and both scripts from each:* done. The predicting one is there where the run saved the model's weights.
  - *Recipes and scripts in the packet, with a line each in the trace:* done, and held by `test_replay_script.py` and
    `test_the_packet_s_readme_and_trace_name_the_script`. **Left:** the predicting recipe's own line in that test.
  - *One call builds a script again from a recipe, with no run and no Study:* done, `replay_script.write_script(path)` and
    `predict_script_text.write_predict_script(path)`. **Left:** whether a person gets one public call for the two, by a model's name.
    The predicting recipe can't come from the run log alone, since it holds what was learned from the Training rows.
  - *The Report links each model's scripts and says how to run one, and never that it matched:* done, on each Model card and each model's life.
  - *A step the builder doesn't know stops that model's script alone:* done for what 25 lists, and here for what can't be learned again.
    **Left:** a step that `write_script` or `write_predict_script` itself refuses still stops the whole Report (`_write_recipe` is
    outside the `try`), as does a log that lacks a value.
  - *The numbers stay, marked as having none:* **left** on the Leaderboard and the Model card.
  - *Tests:* **left:** a run stopped and carried on writes the same scripts, and an unknown step costs one model its script alone.
    The byte for byte test of the predicting scripts is `test_one_recipe_gives_the_same_bytes_from_that_file_alone`.
  - *The offline policy finds no process started in `eda_helper/`:* done.
  - *Time and disk space on the example Study:* **left** for the predicting scripts.

- 2026-12-27. **For ticket 30,** beside the list above. `copilot/10` now has `outside_training`, `prediction_interval_level` and R16, on models
  that read another dataset (8,995 characters with its line ends as Windows writes them), so its measured evaluation is of the older text. Still to say in the Copilot files:
  - Leave the outcome time empty for a row whose outcome is still to come. Set `AS_OF` only to predict as things stood at an earlier time.
  - `outside_training` is yes too for a row that got nothing from another dataset. `check_this_row` names what was filled.
  - Where every row gets the same prediction, compare how the two files write the key. The script's first line shows one of each.
  - A dataset is named in full in the command, `clean-bakes-1=newer.csv`. A wrong name or path stops the script.

- 2026-12-27, maintainer. The [byte check](../../byte-check/74f6b4fc-44af6535.md) of part 2 finds 314 of 3,751 files different: the predicting
  scripts and the packet's README. No score, interval or table moved. **The ticket is done.** For 0.7: a new row with no date has no
  history where a model reads a Unit's earlier rows.

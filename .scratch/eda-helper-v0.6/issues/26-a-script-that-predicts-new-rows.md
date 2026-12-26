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
  [reports/26-beginner-reader.md](../reports/26-beginner-reader.md), as given but for one path, written with `<user folder>`.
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
| A predicting script from its recipe | `predict_script.write_predict_script` (0.6's 26) |
| The paragraph naming a model's scripts, on its card and its life | `predict_script.scripts_html` (0.6's 26) |
| Each row's level of a category as text, None where missing | `predict_functions.level_texts_of` (0.6's 26) |

- 2026-12-26. **Test fixes.** Outside Files: `test_report_explore.py`'s byte-for-byte rebuild now copies the run's `models` folder beside
  its log. The predicting scripts read the weights there, so without them the rebuilt cards named no predicting script. No assertion changed.

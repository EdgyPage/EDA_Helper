# 23: Weights open without the Toolbox

Type: task
Status: resolved
Blocked by: -

## What to build

[D04](../decisions.md#d04---what-a-replay-shows). Today's saved model is a pickle that opens only with `eda_helper`.

- Beside it, each model [D06](../decisions.md#d06---which-models) names is written as plain arrays: `.npz`, opened with
  `allow_pickle=False`, and a small JSON file for names, settings and category levels.
- A short numpy function for each kind of model turns them into predictions. It is written so that 24 and 26 can copy
  its text into a script.
- They stay in the Study, with their hash in the packet: a tree's threshold can be a Training value.

## Files

`predictions.py`, a new module for the arrays and the predicting functions, `tools/toolbox_registry.py`, tests,
`CHANGES.md`.

## Done when

- Tests: for every model explore can fit, predictions from the files alone match the Toolbox's within 1 part in
  1,000,000, and classes exactly, at both library ends CI runs.
- File sizes on the example Study are stated.

## Comments

- **Tests phase.** `tests/toolbox/test_model_weights.py` tests the new `eda_helper/model_weights.py` through
  `write_weights(path, fit, rows)` and `predicting_code_of(names)`, whose text runs on the two files in a process with no
  library but numpy; its docstring states both. `test_predictions.py`, `test_predictions_time_text_place.py` and
  `test_run.py` test the run: each saved model has its `.npz` and `.json` beside its `.pkl`, their hashes on its Model card
  as `weights` (hash by file name), and a rerun deletes those of a model it drops.
- **For the builder.** `models/models.json` still lists only the `.pkl` files, and the stub models of `test_run.py`, which
  no model row fits, must still save. kNN often chooses among equally near rows, and which it keeps follows the order
  scikit-learn's k-d tree visits them, so the arrays need the tree's own order. The forest and the shallow tree compare
  32-bit floats. The Bayesian network reads `rows.graph_rows`. A run has to hand the rows to the writer, so `run.py` and
  the steps that make a `ModelToWrite` change as callers.
- **Implement phase.** `model_weights.py` writes the two files and holds the numpy functions; `predicting_code_of` copies
  their source by the JSON file's `form`. The rows reach the writer in a new `ModelToWrite.rows` field, a searched fit's
  with its own settings.
  - Edits outside Files, as callers: `records.py`, `run.py`, `steps_explore_models.py`. Also `tests/file_seconds.json`, the
    new test file's measured time.
  - Tests: the baseline reads no Predictor, so the two comparison helpers now hand its code the rows' other columns, or it
    can't know how many rows to answer for. One test added: kNN's ties where it measures every row.
  - `tests/toolbox/test_model_weights.py` passes at both library ends (scikit-learn 1.5.2 and 1.9.1), on Windows.
  - kNN with over 15 design columns has no tree, and rounding in the matrix library picks between equally near rows. The
    code repeats scikit-learn's arithmetic in single-threaded pieces: no row differed in three designs tried (6,000 to
    29,898 rows each). Another matrix library or processor could still pick another of the tied rows, as it could for the
    Toolbox itself. The code takes about 1 ms a row there.
  - A script gives a rare level the name it was pooled into: an unknown level or a missing number stops the code.
  - **File sizes**, each model fitted once on the example Study's generated orders (50,183, of them 30,124 Training, 8
    Predictors; not a whole run), `.npz` for a number, yes/no and count Target, beside the `.pkl`: random forest 1.8, 1.2
    and 1.3 MB (15 to 16 MB); kNN 0.8, 0.6 and 0.6 MB (10 MB); approximate kernel SVM 0.7 MB each
    (1.1 MB); QDA 63 KB (309 KB); gradient boosting 35, 19 and 9 KB (300 to 500 KB); every other model at most 4 KB. Each `.json` is at most 1.6 KB.
    - A class Target (`channel`, 7 Predictors) and an ordinal one (`priority`, 7): random forest 1.4 MB each (18 MB); kNN
      0.6 MB each (10 MB); QDA 88 KB (334 KB); gradient boosting 29 and 21 KB (435 and 379 KB); linear SVM 7 KB; every other
      model at most 4 KB, the multinomial and ordered Logit's `.pkl` being 15 to 17 MB. The approximate kernel SVM is 0.7 MB
      on the ordinal; it wasn't measured on the class Target.
    - Cox, on made-up durations since the example has none: 2 KB, its `.json` 4 KB (9 KB).
    - The negative binomial has no size: it didn't settle in 100 passes over these orders.
- **Fix phase.** Edits outside Files, for the new `ModelToWrite.rows` field: `tests/toolbox/test_records.py` lists it, and
  `finished_model_curve_run` in `tests/toolbox/test_run.py` hands over its fits' rows, as the models step does.
  - **Waiting on the user:** `tests/repo/test_offline_policy.py::test_the_repo_has_no_findings` fails, since
    `tests/toolbox/test_model_weights.py` starts this same Python on its own script to predict with numpy alone. It needs two
    `ALLOWED` entries in `tools/offline_policy.py`: `<module>`, `subprocess` (`IMPORTS_PYTHON`) and `predicted_alone`,
    `subprocess.run`. A new entry needs the user's OK.
- **Review fixes.** Fixed:
  - Growth is tested by three new `scaling` tests in `test_model_weights.py` (`tools/run_tests.py scaling`, or pytest's
    `--full -n 0 -rP -k "scales"` on that file). Doubling took, on this computer: new rows 250,000 to 500,000 through 4
    trees 2.0 times; 20 to 40 trees 1.8 to 2.1, with a flat peak; new rows for kNN 1.4 to 2.2, with a flat peak; the rows kNN
    keeps, 9,000 to 18,000, 1.3 to 1.4. The kNN tests use fewer rows than the standard's 250,000, as its search is slow.
  - Writing kNN's files took 1.8 times as long as its kept rows doubled, its peak growing from 1.4 to 2.2 MB. kNN keeps at
    most 20,000 rows by default, so from 250,000 to 500,000 rows the time and the 2.4 MB peak stay the same.
  - Renamed: `linked_values_of`, `design_columns_of`, `measure_values_of`, and the JSON file's content is `facts`, as it
    holds more than names. `products_of` says where its 200,000 comes from. The quantile and log regressions have their own
    writers. A design's width comes from `suite_models._terms_of`. `CHANGES.md` says which rows the code predicts.
- **Review findings declined.**
  - kNN's ties over 15 design columns on another computer: [D19](../decisions.md#d19---another-environment-is-a-warning-and-close-enough-is-good-enough-there)
    supersedes D09's "any computer", so a difference there is a warning. On the run's own computer the tests hold it.
    Tickets 24 and 25 should expect that warning for kNN.
  - `FORM_CODE`'s lists stay by hand: every form's text runs alone in the tests, so a missing function fails there. The
    helpers most forms share are now named once.
  - The `ALLOWED` entries stay the user's, as the fix phase's note says.
  - A glossary entry for a model's weights, and `run_summary._terms_of`, which counts the terms `suite_models._terms_of`
    lists: both files are outside this ticket's Files.
- **Wording phase.** The beginner reader's report is [reports/23-beginner-reader.md](../reports/23-beginner-reader.md),
  its one absolute path written as `<user folder>`. Stops 2 to 9, 11 and 12 are reworded, and `model_weights.py`'s docstring
  now has an example. Stop 10 is answered in that docstring; the JSON file is unchanged. `records.py` is an edit outside
  Files, its docstring alone.
  - **Open, a bug:** the runner's `card.data["weights"] = weights` replaces the Model card's own `weights` (`column` and
    `class_balance`), which `report_explore_cards.py` reads, so the Report no longer says that a kNN's rows include those
    class balancing added. A key of its own, such as `weight_files`, fixes it and stop 1. It changes `run.py`, what
    `CHANGES.md` says and the tests phase's expectations in `test_predictions.py` and
    `test_predictions_time_text_place.py`, so this phase left it.
  - **For the user:** the three sentences the report says claim too much, and stop 13's Copilot text.
- **Maintainer's hand** (2026-12-25).
  - The bug above is fixed: the hashes are on the Model card under `weight_files`, and `weights` keeps `column` and
    `class_balance`. Where an earlier Comment says the hashes are under `weights`, read `weight_files`. The tests phase's
    expectations in `test_predictions.py` and `test_predictions_time_text_place.py` named the wrong key and are corrected;
    the first also checks that `weights` keeps its two keys. New test, seen failing before the fix:
    `test_steps_explore_search.py::test_a_saved_knn_s_card_still_says_class_balancing_added_rows`.
  - `run_summary._terms_of` counted the terms `suite_models._terms_of` lists, so it is gone and the count is that list's
    length.
  - Edits outside Files: `run.py`, `run_summary.py`, `CONTEXT.md` (entry **Model weights**) and
    `test_steps_explore_search.py`.
  - The two `ALLOWED` entries still wait on the user. `test_the_repo_has_no_findings` fails on those two findings alone.
- **Checks** (2026-12-25). `run_tests.py standard -n 6`: 11,587 passed, 7 skipped, 2 failed: the offline check on its two
  findings, and ruff's line length on one docstring line of `model_weights.py`. That line was then wrapped, and
  `test_standard.py` and `test_model_weights.py` pass.
- **Sentences changed for a reader** (2026-12-25).

  | Where | Before | After |
  |---|---|---|
  | `CHANGES.md` | Saved models open without the Toolbox. | A model's weights open without the Toolbox. |
  | `CHANGES.md` | (none) | The saved model itself, the `.pkl` file, still needs the Toolbox. |
  | `CHANGES.md` | The `.npz` file holds those numbers [...]. The `.json` file holds its names, settings and category levels. | The `.npz` file holds the weights' numbers [...]. The `.json` file holds the model's names, settings and category levels. |
  | `CHANGES.md` | From the two, numpy alone can give the same predictions as the Toolbox's model, for rows already prepared as the model's were: [...] | From the two, numpy alone can predict what the Toolbox's model predicts: in our tests, numbers agreed within 1 part in 1,000,000 and classes exactly. [...] The rows you predict must already be prepared as the model's were: [...] |
  | `CHANGES.md` | (none) | K-nearest neighbours can differ on another computer when it reads more than 15 columns, counting a category as one for each level after the first: where several rows are equally near, it could pick another of them. |
  | `CHANGES.md` | The two files' hashes are on the Model card, under `weights`. | The two files' hashes are on the Model card, under `weight_files`. |
  | `model_weights.py`, `nearest_of_all` | So the distances are worked out as scikit-learn works them out, on blocks of 256 rows by 256. | So the distances are worked out in scikit-learn's own steps, on blocks of 256 rows by 256. Tested on Windows with scikit-learn 1.5.2 and 1.9.1, the rows picked were the same. Another matrix library or processor could pick another of the rows equally near. |
  | `CONTEXT.md` | (none) | The entry **Model weights**, which says that a row's weight is something else. |

- **For ticket 30** (2026-12-25). `copilot/` is unchanged. It should say:
  - `copilot/10-a-run-s-models-afterwards.md`, rule R3: beside each saved `.pkl` are a `.npz` and a `.json` file, the
    model's weights. Opening the `.npz` with `allow_pickle=False` runs no code. `predicting_code_of` in
    `eda_helper/model_weights.py` gives the numpy code that predicts from the two, for rows already prepared as the Model
    card lists, with no interval and no decision rule. They can hold Training values too, so "Keep `models/` out of
    anything you share" covers them.
  - `copilot/19-a-model-card.md`, rule R1: `weight_files` holds the hash of each of those two files, by file name, as
    `sha256` is the `.pkl` file's. `weights` is something else: `column` is the rows' weight column, and `class_balance`
    how the classes were balanced.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Writing a model's weights beside its saved model file | `model_weights.write_weights` (0.6's 23) |
| The numpy code that predicts from a model's weights, as text | `model_weights.predicting_code_of` (0.6's 23) |
- 2026-12-25, maintainer. The two `ALLOWED` entries are in, for this test file alone. Asked about a separate Python
  process, the user chose checking scripts here over having the Toolbox check its own (D26 on dev), so the entries
  cover the repo's tests and the Toolbox starts no process.
- 2026-12-25, maintainer. The [byte check](../../byte-check/5434479a-59ab0137.md) finds 102 of 3,002 files different, all
  Model cards, each by `weight_files` alone when compared field by field.

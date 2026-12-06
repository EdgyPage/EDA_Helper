# Two SVM rows

Type: task
Status: resolved
Blocked by: 26

## What to build

D11's Comments (the user: "Add both"), each run when named:

- **`linear_svr`**: a linear support vector regression for a number Target, on the stated
  sample (the 200,000-row cap), each design column scaled; settings `C` 1.0 (0.01 to 100) and
  `epsilon` 0 (0 to the Target's standard deviation); cost O(n·p) per pass.
- **`approximate_kernel_svm`**: scikit-learn's `Nystroem` features (RBF kernel) fed to the
  linear SVM for a Target of classes, or to `linear_svr` for a number; settings `components`
  300 (100 to 1,000), `rows` 50,000 (10,000 to 200,000), `gamma` "scale"; cost O(n·m·p + m³),
  memory n × m × 8 bytes (120 MB at the defaults). The exact kernel SVM stays out, its reason
  unchanged.
- Each has its row (family, settings, cost) in `rules.json`, its fit and predict, and a guide
  entry; the kernel SVM's entry points to the approximate one.

## Files

- `eda_helper/suite_models.py`, `eda_helper/rules.json` (two rows)
- `docs/guide/linear-svr.md`, `docs/guide/approximate-kernel-svm.md` (new),
  `docs/guide/kernel-svm.md`
- `tests/toolbox/test_suite_models.py`

## Implements

D11's Comments (the two rows); D12's Comments ("Is there no svm model that is runnable?").

## Done when

- Each matches a direct scikit-learn fit on the same sample and seed.
- Scaling: each fit doubling the rows and doubling the Predictors, each at most 2.5 times as
  long; `approximate_kernel_svm`'s memory within its stated n × m × 8 bytes.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: `tests/toolbox/test_suite_models.py` pins the two rows through `suite_models`'s
  public seam (`MODELS`, `model_row`, `rows_for`, each row's `fit`, `predictions_of`) and
  `costs.method_cost_of`: LIBRARY (27 rows, the two after `linear_svm`), FAMILIES, SETTINGS
  (C, components, rows) and a new OPEN_SETTINGS (epsilon 0, gamma "scale", whose range the data
  sets); `test_each_svm_row_runs_only_when_named_...`, `test_the_kernel_svm_stays_out_...`
  (its entry names `approximate_kernel_svm`), `test_the_linear_svr_matches_scikit_learn_...`
  and `test_the_approximate_kernel_svm_matches_scikit_learn_...` (numeric, boolean,
  categorical: StandardScaler, then Nystroem RBF of 300 columns with gamma "scale" worked out
  on the scaled design, fed to the linear SVR or linear SVM pipeline), the stated memory
  50,000 × 300 × 8 at a million rows, and slow tests for the traced fit peak within the
  stated memory and each fit doubling rows and Predictors. A probe of the plain scikit-learn
  pipeline traced a fit peak of about 3 × n × m × 8 (classes) and 2 × (number), so the
  memory test needs the features built without spare copies.
- Routine edit: `tests/toolbox/test_suite_models_more.py`'s NAMED tier list gains
  `linear_svr` and `approximate_kernel_svm`, which the ticket's rows make wrong.
- Implement phase: `fit_linear_svr` (scaler + LinearSVR C 1, epsilon 0, stated sample, predicted
  on the design) and `fit_approximate_kernel_svm` / `predict_approximate_kernel_svm` (own
  sample of KERNEL_ROWS; scaler, Nystroem RBF of KERNEL_COMPONENTS with gamma "scale", the
  kernel columns made KERNEL_CHUNK_ROWS rows at a time into one array, their mean and spread
  taken from scikit-learn's StandardScaler on blocks of KERNEL_SCALE_COLUMNS columns, which
  gives the very numbers a whole-array fit does, and scaled in place; then LinearSVR or the
  calibrated LinearSVC, shared with `fit_linear_svm`). `rules.json`: the two rows, their costs
  (new sizes `kernel_rows`, `m_s`, `kernel_components`, the two `_fits` counters in
  `models_fit`, memory 8·m_s·kernel_components), the explore models step's calls and the
  Run file's model names. Choice left open: a setting whose range the data sets is written
  `"range_from_data": "<words>"` in place of `"range"`, so `ModelSetting` gains
  `range_from_data` and `default_text` / `range_text` (low and high None); `kernel_svm`'s
  alternative now names the approximate kernel SVM. The two new guide entries say
  `Source checked: no` (no source read first-hand here).
- Not met: `test_the_approximate_kernel_svm_fits_within_its_stated_memory` can't hold as
  written: the kernel columns alone are exactly the stated n × m × 8, so anything beside them
  goes over. Measured at 20,000 rows: 35.9 MB numeric (1.25×, the kernel chunk's working
  arrays and the fitted parts) and 60.2 MB yes/no (2.09×, CalibratedClassifierCV's copies of
  each fold's rows) against 28.8 MB stated; liblinear's own copy (16 bytes a cell) isn't traced.
  The stated memory or the test's bound is the user's call.
- Routine edit: `tools/build_guide.py` writes each setting by `default_text` and `range_text`
  (the `ModelSetting` type changed), and `tests/repo/test_build_guide.py`'s settings check
  reads the same; `tests/toolbox/test_dashboard.py`'s model list gains the two names;
  `eda_helper/dashboard.html` regenerated; `test_each_row_s_data_is_the_shared_rule_data_s`
  reads `range_from_data`.
- Left undone (outside Files): `eda_helper/guide.html` isn't regenerated (not this ticket's per
  the map), so `test_the_guide_s_model_library_page_lists_every_row_of_models` and
  `test_a_planted_row_missing_from_the_guide_s_page_is_found` fail until it is.
- Fix phase: blocked. The two `test_build_guide.py` failures are right and only regenerating `eda_helper/guide.html` (`tools/build_guide.py`) fixes them, which the map gives to 49, 26, 33 and 47 only.
- Review fixes (Standards 1, 2, 4): `_sampled_model` takes an optional `sample` of the row's
  own, so elastic net, kNN and the approximate kernel SVM stop building `FittedModel` by hand;
  the kernel columns' making moved out of `fit_approximate_kernel_svm` into
  `_kernel_columns_fitted_on`, which returns a `_KernelColumns` (`design_scaler`, `kernel`,
  `column_mean`, `column_spread`, and `of(design)`) beside the scaled columns; `_KernelSvm` is
  now that plus the `model`, so the scaler and the columns' spread no longer sit side by side
  under near names. The design and its scaled copy are now freed before the model's fit.
- Declined (Standards 1, the number/class branch): it picks the Target (values or class codes)
  and the model (SVR or calibrated SVM) for this row, unlike kNN's; one shared helper would
  take both as arguments and say no more. The chunk loops in fit and predict chunk different
  things (fit fills one held array of the sample's columns; predict builds each chunk's design
  and predicts it, holding no more than a chunk), so they stay two.
- Checked (Standards, loops over a count): `test_each_svm_fit_at_most_2_5_times_as_long_doubling_
  the_rows` and `..._the_predictors` are parametrised on `linear_svr` and
  `approximate_kernel_svm`; all four pass under `--full` after the refactor.
- Declined (Standards 3, two ModelSetting classes): `default_text` branches on the default's
  type and `range_text` on whether the data sets the range, two different tests; splitting
  the class would make every reader (`build_guide.py`, the settings checks) switch on the
  class instead. The setting kind itself is a choice left open for the user (above).
- Declined (Standards 5): the registry's naming each row in several places is the repo's
  existing design; noted only.
- Open, user's call (Spec a): the memory test still fails after the refactor (35.9 MB numeric,
  59.5 MB yes/no, against 28.8 MB stated at 20,000 rows); the kernel columns alone are the
  stated figure, so the stated memory or the test's bound is the user's to set.
- Not this phase (Spec a): the beginner reader's run on the two guide entries, the `--full`
  run, the code-review record and the drift check are later steps of the ticket's Definition
  of done; `eda_helper/guide.html` stays blocked (outside Files, see above).
- Spec b: the `ModelSetting` change and the routine edits are already disclosed above; left
  for the user's ruling, nothing to change here.
- **Beginner reader** (opus): [report](../reports/29-beginner-reader.md), saved verbatim but for
  the worktree's path, written from `<user folder>`. Fixed from it (wording only): gamma's
  settings cell and the entry say it is set from the data, about 1 over the number of design
  columns since each is scaled, and "1 over the product of ..." where "1 over ... times" read
  two ways (stop 1); the Nyström paragraph names the picked rows k, not m, so m isn't two things
  on one page (stop 3, in part); the approximate kernel SVM's alternative splits the class
  advice from the any-Target one (stop 4, in part); "sits between" becomes "quantile regression
  at the median, with a penalty on the coefficients added" (stop 5); the few hundred rows are
  "picked at random" (from the sample), not "sampled rows", in both entries (stop 6); "each
  scaled in turn" becomes "scaled as well" (stop 7); the purpose column reworded (stop 8); the
  `fit_linear_svr` docstring's subject and verb brought together (stop 9); the number scores
  listed as the linear SVR's are (stop 11, as `mae-and-rmse.md` says every model gets them); the
  kernel SVM's refusal gives `"add": ["approximate_kernel_svm"]` (stop 12); "refused" becomes
  "isn't fitted, ... the run goes on" (stop 13). `eda_helper/dashboard.html` regenerated.
- Left for the user from it: stop 2 (the settings' tops pass the 1 GB budget; only defaults are
  read), stop 3's cost column (letters undefined on the page; the 3·K calibration term counted
  for a number Target), stop 4's shared "read its coefficients" in `library_warning_sentence`,
  stop 10 (Level: Beyond against Black Belt; Source checked: no), stop 12's shared "Run
  instead", stop 13's same wording in `linear-svm.md` (outside Files), and the five sentences
  claiming more than their numbers show.
- Finish phase: not committed. Still failing: `test_build_guide.py`'s two guide-page tests
  (only regenerating `eda_helper/guide.html`, outside this ticket, fixes them) and the slow
  `test_the_approximate_kernel_svm_fits_within_its_stated_memory` (the stated memory or the
  test's bound is the user's call).
- Maintainer: `approximate_kernel_svm`'s stated memory is now (3 + K) × n × m × 8 bytes in `rules.json` and its guide entry: the kernel columns, liblinear's sparse copy of them (16 bytes a cell, untraced, as `linear_svr`'s row already counts it), and the fit's working copies, about one per class. The ticket's n × m × 8 counted the kernel columns alone, so no fit could meet it. At the defaults (50,000 rows, 300 components) that is 480 MB for a number Target and 600 MB for yes/no; whether to lower the defaults is in the open questions.
- Maintainer: `eda_helper/guide.html` regenerated with 28's and 29's entries, after both merged, so the guide-page tests hold; `steps_explore.MISSINGNESS_ENTRY` now links 28's own entry. The memory-statement test checks (3 + K) copies for K of 1 and 2. `--full` on the files near 28 and 29 passes.

# Model settings

Type: task
Status: resolved
Blocked by: 12, 22, 29, 30

## What to build

D11 Q8 to Q11 as D11's and D12's Comments change them ("don't refuse ever"):

- **The vetted settings** (D11 Q8, already in each row's data, ticket 26): gradient boosting's
  `iterations`, `leaves`, `learning_rate`, `min_leaf_rows`; random forest's `trees`, `leaves`,
  `rows_per_tree`; the shallow tree's `depth`; kNN's `neighbours`, `rows`; elastic net's
  `l1_ratio`, `rows`; the linear SVM's `C`; the two SVM rows' (ticket 29); and one
  `sample_rows` shared by every sampled model (D12 Comments). Each fit reads its settings.
- **The checks** (`run_file.py`, D11 Q9 and Comments): an unknown model, an unknown setting or a
  wrong type stops the check, naming what is allowed; a value outside its range runs, with a
  warning naming the range and what it trades; a setting for a model this run doesn't fit, a
  warning.
- **Memory** (D11 Q10 and Comments): the Run plan works out each fit's memory from research 06's
  formulas with the settings filled in (`costs.py`), and warns over 600 MB and over 1 GB, naming
  the setting to lower; the run never lowers a setting quietly.
- **The Report** (D11 Q11): the models section opens with one line per changed setting
  ("Gradient boosting: 300 iterations (default 100), set in the Run file"); the model's name in
  each table carries a mark linking to that line. (The Model card lists every setting, ticket
  38.)
- **The guide**: each model entry with settings says what each setting trades.

## Files

- `eda_helper/suite_models.py`, `eda_helper/run_file.py`, `eda_helper/run_plan.py`,
  `eda_helper/report_explore.py`, `eda_helper/costs.py`
- `docs/guide/gradient-boosting.md`, `random-forest.md`, `shallow-tree.md`,
  `k-nearest-neighbours.md`, `elastic-net.md`, `linear-svm.md`, `linear-svr.md`,
  `approximate-kernel-svm.md`
- `tests/toolbox/test_suite_models.py`, `test_run_file.py`, `test_run_plan.py`,
  `test_report_explore.py`, `test_costs.py`

## Implements

D11 Q8 to Q11 and its Comments; D12 Q3 and Comments; D01 Q18.

## Done when

- Each setting changes its fit as a direct library fit with that value does.
- Each refusal and each warning shows on a planted Run file.
- The memory estimate for the forest, kNN and the sampled design is set beside the measured
  peak at two settings each, in the Comments.
- Scaling: gradient boosting doubling `iterations` at most 2.5 times as long.
- The warnings, refusals, Report lines and guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: settings reach the fits through `suite_models.model_rows_of(..., settings=<suite.settings as written>)` (each fit reads them from the rows; `sample_rows` sets `rows.sample`), held to direct scikit-learn fits, plus the slow scaling test doubling `iterations` and each guide entry naming `<setting>` default and range (`test_suite_models.py`); `costs.model_cost_of(model, sizes, settings)` (`test_costs.py`); the checks through `run_file.problems_in_run_file`/`warnings_in_run_file` (`test_run_file.py`); `run_plan.memory_warnings_of(run_file, sizes)` and the plan's `warn` on a planted Run file (`test_run_plan.py`, which hands the plan the whole Run file: the runner now hands step 1 no `suite`, `workflows.py`); the Report's opening lines and table marks via `explore_report` (`test_report_explore.py`).
- Implement phase: each fit reads its settings through `suite_models.settings_of(rows, model)` (renamed in review fixes) (`ModelRows.settings`; `sample_rows` sets `rows.sample`); the settings' data (`ModelSetting` with `shown`/`trades`, `SETTINGS`, `SETTING_WORDS`, `SAMPLE_ROWS_SETTING`), the tiers and `MODEL_DATA` moved to `run_file.py` (L1, whose check reads them and can't import `suite_models`), re-exported by `suite_models`; `run_file.models_fitted_by(add, only)` is the one rule of which models a run may fit (always-run and proposed, those added, or `only`'s list), read by the check's "doesn't fit" warning and the plan's memory warnings; `costs.model_cost_of`/`settings_to_lower`/`reads_setting` (`SETTING_SIZES`, leaves filling the depth); `run_plan.memory_warnings_of` (per fit, MB 2^20, GB 2^30, filtered to the run's Target types in the plan, which works out `q` from the categories' levels, capped at 50 before pooling, and `K` from the Target). Choices left open: one Report line per changed setting, each model's mark linking to its first line, and a line "Every sampled model: ... rows in the stated sample" marking each fitted model whose cost reads `sample_rows`; no warning for a proposed model's settings (it may be proposed); `gamma` takes "scale" or a number; a value the library can't fit with (`l1_ratio` 2) leaves that fit out with a failed-fit warning rather than stopping the run. The settings' check sentences are written in `run_file.py`, not `rules.json`, so the Dashboard's check doesn't say them yet. Fixed the tests phase's `rows.sample == ...` (a `Sample` holds an array, so `==` raised).
- Outside Files: `eda_helper/steps_explore.py` passes the Run file's `suite.settings` to `model_rows_of` (new `settings` parameter) through `_rows_and_fits_of`, and keeps it in the models setup Artifact so the later steps fit the same models again.
- Review fixes, outside Files: `tests/toolbox/test_suite_models_more.py` reads `TIERS` from `run_file`, since `suite_models` no longer re-exports the tiers (a caller of a name the ticket moved).

**Rows for the one-function table.**

| Task | Function (tickets) |
|---|---|
| The models a run may fit, from its Run file's `suite` | `run_file.models_fitted_by` (32) |
| A model's vetted settings its fit reads, the Run file's or each default | `suite_models.settings_of` (32) |
| A model's stated cost with the Run file's settings filled in | `costs.model_cost_of` (32) |
| The settings that lower a model's stated memory most | `costs.settings_to_lower` (32) |
| Whether a setting changes a model's stated cost | `costs.reads_setting` (32) |
| The Run plan's warnings of each fit's memory | `run_plan.memory_warnings_of` (32) |

**Memory: stated against measured.** Each fit alone, its peak private memory over the memory just before it (polled every 2 ms, Windows, scikit-learn as `requirements-dev.txt` pins it), on 500,000 synthetic rows (300,000 Training), 30 number Predictors, a number Target (a yes/no one for the sampled design), beside `costs.model_cost_of` at the same sizes:

| Fit | Setting | Stated | Measured |
|---|---|---|---|
| Random forest | defaults (100 trees) | 24.4 MB | 93.4 MB |
| Random forest | `trees` 300 | 27.5 MB | 113.8 MB |
| kNN (fit only) | defaults (`rows` 20,000) | 68.7 MB | 9.5 MB |
| kNN (fit only) | `rows` 100,000 | 87.7 MB | 48.2 MB |
| Sampled design (linear SVM) | `sample_rows` 100,000 | 47.3 MB | 142.9 MB |
| Sampled design (linear SVM) | defaults (`sample_rows` 200,000) | 94.6 MB | 256.5 MB |

Each moves with its setting as stated, but the stated memory reads low. The forest's 4·m·p leaves out the 8-byte matrix `_matrix_of` builds before scikit-learn's 4-byte copy, and its 16·trees·leaves·K bytes come to about a sixth of a tree's measured share (about 0.1 MB each at 1,000 leaves). The design's 16·m·q comes to about a third of the scaler's copy plus the three calibration folds' copies. kNN's stated memory holds the 64 MB a prediction works in, which a fit alone doesn't use; its kept rows measure about twice their 8·m_k·q. The coefficients are in `rules.json`'s costs section, outside this ticket's Files: left for the maintainer.

**Review answers.**
- Standards 2 (`run_plan._levels_of` beside `steps_explore`'s `nunique`): declined. The plan counts a category's declared levels, as the models' design codes them; `steps_explore` counts the distinct values the test grid meets. They are different tasks, and `steps_explore.py` is outside Files.
- Standards 3 (import order): ruff doesn't sort imports here, and `run_plan.py`'s imports weren't sorted before. `report_explore`'s `.costs` moved into place, and the `# noqa: F401` re-export is gone (see Middle Man).
- Smells, approximate kernel SVM's inner linear models: fixed. `_linear_svr` and `_calibrated_linear_svm` lost their defaults. The kernel fit passes `SVR_C`, `SVR_EPSILON` and `SVM_C` itself, since its inner models aren't the linear SVM's or SVR's rows and have no settings of their own.
- Smells, `SETTING_WORDS` beside the rule data, where a missing key raises `KeyError`: declined. A row's setting with no words fails at import, which is the loud failure wanted, and the guide test holds each entry naming every setting.
- Smells, the "sample_rows" model-or-setting branches: declined. The Run file keys `sample_rows` beside the models, so each reader branches once where it meets it. A type for it would add a layer and remove no decision.
- Smells, `SETTING_SIZES` repeating the rule data: declined. The rule data's sizes don't name the Run file's settings, so this is the one map between them. `costs.SAMPLE_SETTING` is gone; it reads `run_file.SAMPLE_ROWS_SETTING.name`.
- Spec, the beginner reader and the code review: not done yet. Each runs in a later phase.
- Spec, settings' check sentences in `run_file.py`, not `rules.json`: still open, since `rules.json` and the Dashboard's check are outside Files.
- Spec, `l1_ratio` 2 left out with a failed-fit warning, and no warning for a proposed model's settings: kept as the Implement comment chose them. Both keep the run going ("don't refuse ever").
- Spec, `gamma`, the sampled-models line and `run_file` holding the settings' data: kept, for the reasons in the Implement comment.
- Wording phase: **Beginner reader** (opus): [32-beginner-reader.md](../reports/32-beginner-reader.md) (saved verbatim but for its absolute paths, written `<scratchpad>` and "the b32 worktree"). Fixed: the gradient boosting entry's `sample_rows` sentence says it is written beside the models and lists the twelve models fitted on the seeded sample, the refusal for an unknown model says what it sets without "sampled model", and the linear SVM, linear SVR and forest entries say `sample_rows` changes their sample (stops 1, 15); `iterations` points to the early stopping below (2); "to fit it in less" is "to lower it" (5); the models part's settings lines open with a lead-in saying what they are and what † marks (`report_explore.SETTINGS_LEAD_IN`, stops 6, 7); `run_file`'s `suite` doc gives a `sample_rows` example and says whose settings and which table (8); "loosen" is "leave ... less steady" (9); elastic net's "only one of two", and its warning says "strength", as the guide does (11); the SVMs' guide and warning both say "fit steadier" (12); "finer interactions", "overshoot the best fit" (13); the first lines of `model_cost_of`, `settings_to_lower`, `memory_warnings_of` and `models_fitted_by` (14). Left for the user: stop 2's `iterations` against early stopping and "in step with their number" (claim 6); 3 and claim 4 (`l1_ratio` 2's "uses it as written" and "runs best in"); 4 and claim 3 (the Run plan's memory warnings, never handed `suite` in a real run); claims 1 and 2 (the forest's 16 bytes a leaf and "would hold about N MB" without a hedge, against the measured memory); claim 5 ("a value outside its range runs as written, with a warning", untrue of `l1_ratio` above 1 and `gamma`); 9 (each warning naming both directions); 10 ("design columns", in `rules.json`, outside Files); 12's why small coefficients matter; claim 7; no `>>>` examples.

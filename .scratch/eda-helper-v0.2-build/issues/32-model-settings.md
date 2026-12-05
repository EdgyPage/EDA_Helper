# Model settings

Type: task
Status: open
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

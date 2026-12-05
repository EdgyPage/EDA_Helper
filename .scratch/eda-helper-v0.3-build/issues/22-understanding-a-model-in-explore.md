# Understanding a model in explore

Type: task
Status: open
Blocked by: 06, 14, 16, 18, G2

Blocked by 18 for `suite_models.py`.

## What to build

14's methods in explore's models step and Report.

- **Permutation importance** (D32 Q13) for every fitted model, read in its words; 0.2's Model
  card importance (v02b-38) now comes from 14's function, and the old one goes (one way).
- **Model curves** (D32 Q14), drawn by default for each Target's best model and its top 5
  Predictors by importance, with 06's graph.
- **Learning curves** (D32 Q15) for gradient boosting and the explanatory model (5 more fits
  each), other models when named (G2), with 06's graph and the Report's sentence.

## Files

- `eda_helper/steps_explore.py`, `eda_helper/report_explore.py`,
  `eda_helper/suite_models.py` (the old importance removed), `eda_helper/model_cards.py`
  (importance from 14)
- `tests/toolbox/test_steps_explore.py`, `test_report_explore.py`, `test_suite_models.py`,
  `test_model_cards.py`

## Implements

D32 Q13, Q14, Q15.

## Done when

- On the example, every model has its importances, the best model its 5 model curves, and the
  two learning curves their sentences; the Report passes `report_checks`.
- One function computes permutation importance (a test finds no other).
- Scaling along models; memory flat as models double.
- `--full` (run time and Report size). The new sentences: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

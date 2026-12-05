# Rote features in explore's models step

Type: task
Status: open
Blocked by: 05, 07, 08, 09, G1, G2, G5

## What to build

The catalog (07, 08, 09) at work in explore: the features a person no longer codes by hand.

- **On by default** (D27 Q1): date parts, missing indicators, missing as its own level,
  frequency encoding and a group's count, made after the Split on Training rows (G1) and joined
  to each model's Predictors.
- **Proposed by a check** (D27 Q1 to Q6): clipping, quantile bins, splines, threshold
  indicators, length and prefix, group aggregates, and target encoding past 50 levels, each a
  Proposal in the models step's Decision with its evidence; what the search does with them is
  G5's (38 wires it).
- **Named** (D27 Q2, Q7, G2): days between two dates, holidays, lags and rolling windows.
- **Lineage**: each made feature's entry names the step, its fitted values and its leakage
  rule.
- **The Report** names the features each model used; every n counts real rows.

## Files

- `eda_helper/steps_explore.py`, `eda_helper/report_explore.py`, `eda_helper/suite_models.py`
  (the design reads the made features)
- `tests/toolbox/test_steps_explore.py`, `test_report_explore.py`, `test_suite_models.py`

## Implements

D27 Q1 to Q7; D01 Q34.

## Done when

- On the example, the default features are in each model's design and in Lineage, and the
  proposed ones are Proposals with evidence.
- A level seen only in Validation leaves every fitted value unchanged.
- Scaling along columns; memory flat as columns double.
- `--full` (a whole Workflow's run). The Proposals and Report sentences: the beginner reader
  reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

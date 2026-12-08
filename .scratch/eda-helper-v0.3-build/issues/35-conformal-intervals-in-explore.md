# Conformal intervals in explore

Type: task
Status: open
Blocked by: 25, 34

Blocked by 34 for `steps_explore.py` and `report_explore.py`.

## What to build

25's intervals in explore's models and Confirmation steps.

- **In the models step** (D33 Q16, Q17): each model's conformal quantiles, or its class
  threshold, from Validation errors, Mondrian by Grouping column, kept for the Model card and
  the prediction table (40, 44).
- **In the Confirmation step** (D33 Q18): the coverage achieved per Segment, on the same single
  opening as the scores, with its warning, and the drift sentence where the Split is
  time-blocked.
- **The Report**: these are prediction intervals, not a coefficient's confidence interval, and
  its headers say so.

## Files

- `eda_helper/steps_explore.py`, `eda_helper/report_explore.py`
- `tests/toolbox/test_steps_explore.py`, `tests/toolbox/test_report_explore.py`

## Implements

D33 Q16, Q17, Q18.

## Done when

- On the example, each model's coverage on Confirmation is stated per Segment, and the
  Confirmation part is opened once (a test counts the openings).
- A planted Segment under its promise gets the warning.
- `--full` (Report size). The sentences and headers: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **From 25's beginner reader.** In the Confirmation Report, name the configured coverage
  share as the coverage target and show the uncertainty interval around the measured share.
  Beside the coverage sentence, explain that the target assumes comparable outcomes on
  Validation and new rows.
  Give the reason when an uncertainty interval is unavailable and leave the warning
  undecided in that case. Explain what was resampled in terms of the data's Unit, for
  example all package rows from each sampled shipment. Render a calibrated CQR interval
  whose lower end exceeds its upper end as empty. For CQR, share the Training fits for the
  Target and use the fitted ends for each row.

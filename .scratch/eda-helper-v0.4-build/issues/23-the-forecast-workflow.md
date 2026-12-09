# The forecast Workflow

Type: task
Status: open
Blocked by: 03, 10, 18

## What to build

D38 as a Workflow: its steps read the Clean dataset, build the series, cut the weeks,
compare the methods, score the kept one and forecast forward; its Report shows each series'
forecast, intervals, coverage and the methods compared, and says when seasonal naive was
kept.

## Files

- eda_helper/steps_forecast.py
- eda_helper/report_forecast.py
- tests for each

## Implements

D38 Q13 to Q16.

## Done when

- A forecast run of the Example Study reads end to end within the Workflow's time allowance at size.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Checkpoint 2 (fix/checkpoint-2): `workflows.BUILT_WORKFLOWS` is every Workflow but those whose Report is `_refuse_not_built`; `runtime_growth`, the cost tests (`test_costs.py`'s `WORKFLOW_STEPS`) and the growth measurement (`test_workflow_growth.py`) read it, so forecast joins them on its own once this ticket replaces `_refuse_forecast_run` and the Report stub. Then: add forecast to `test_workflows.py`'s `test_the_built_workflows_are_all_but_the_two_whose_steps_are_still_to_come`, state each new step's cost in rules.json's `costs.steps` (ticket 11's section), add forecast to `RUN_ORDER` in `test_workflow_growth.py` and to the runtime profile, and import `steps_forecast`/`report_forecast` from `workflows.py`.

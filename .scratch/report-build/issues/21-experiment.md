# Publish Experiment and declared tests

Type: task
Status: claimed
Blocked by: 10, 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q41–43

Publish all six Experiment Topics in the ADR. Share Hypothesis testing, Effect estimation and Diagnostics. Preserve design limitations, assignment, compliance and multiple-testing evidence. Remove old assembly.

## Files

- `eda_helper/report_experiment.py`
- `tests/toolbox/test_report_experiment.py`

## Done when

Test aliased factors, unequal groups, a declared effect and an exploratory interaction. Verify adjustment families, warnings at affected estimates, no artificial Split or Confirmation Topic and no conversion of best level into a declared win.

## Comments

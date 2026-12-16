# Publish Forecast by measure and group

Type: task
Status: claimed
Blocked by: 10, 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q44–45

Publish Temporal structure, Model selection, Forecast results and Confirmation. Keep interval types alongside estimates. Route by measure and group to the same series. Retire superseded rendering.

## Files

- `eda_helper/report_forecast.py`
- `tests/toolbox/test_report_forecast.py`

## Done when

Check grouped and ungrouped series, seasonal fallback, Validation comparisons and independent Confirmation weeks. Both routes reach the same evidence. Check every horizon and both 80% and 95% intervals when available.

## Comments

# Summarize findings and navigate by Topic

Type: task
Status: claimed
Blocked by: 04, 06, 07

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q1–4, 13, 24–25, 45, 62–63

Build the new overview with cited principal findings, limitations, warnings and a Topic index. Distinguish completed, excluded, inapplicable and failed analysis. Provide Topic-first navigation, then Targets, and both measure and group routes for forecasts. Surface exposure uncertainty.

## Files

- `eda_helper/report_overview.py` (new)
- `tests/toolbox/test_report_overview.py` (new)

## Done when

Exclude a Topic containing a material warning and show it beside the affected finding and in the overview. Test a missing required page versus a failed analysis, no dead navigation, shared results once and no disclosure of unrelated excluded detail.

## Comments

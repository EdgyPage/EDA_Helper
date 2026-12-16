# Publish Periods without overstating recurrence

Type: task
Status: claimed
Blocked by: 10, 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q39–40

Implement the five Periods Topics from the ADR. Separate change points from drift, accepted Period comparisons from discovery and recurrence from formal Confirmation. Preserve restrictions on Leads and retire old rendering.

## Files

- `eda_helper/report_periods.py`
- `tests/toolbox/test_report_periods.py`

## Done when

Exercise one Period, short exploratory history and a later-year check. Verify correct population labels, no Confirmation opening, no unsupported Lead and full access to timeline evidence.

## Comments

# Forecast and periods: findings, Headlines and graphs

Type: task
Status: open
Blocked by: 02

## What to build

As 07, for forecast and periods. All four forecast Topics draw no graph today; each gets
its essential one. A claim that applies a rule states its result, the count and the base
("the 1% most unusual: 197 of 19,665 scored", 12's round 2 rule).

## Files

- eda_helper/report_forecast.py
- eda_helper/report_periods.py
- eda_helper/report_periods_*.py
- tests for each, its Workflow's Report tests among them (`tests/toolbox/test_report_<workflow>.py`), where it adds
  `report_checks.principal_findings_problems_in` on its overview, passing

## Implements

D04, D06, D41, D43 ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- The shared check passes on forecast's and periods' Reports, in a test this ticket adds to its own Report tests.
- The beginner reader reads the new sentences; its report is linked here.
- The Definition of done.

## Comments

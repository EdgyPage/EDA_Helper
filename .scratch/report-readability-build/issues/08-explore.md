# Explore: findings, Headlines and graphs

Type: task
Status: claimed
Blocked by: 02

## What to build

As 07, for explore. Its row-count leads ("EDA for order_value used 20,787 eligible Training
rows") and bare ranks ("gradient_boosting ranked first") go under How we know; a Lead found on
Validation rows is "not checked" with its reason. Feature engineering and its other Topics
without a graph get one.

## Files

- eda_helper/report_explore.py
- eda_helper/report_explore_*.py
- tests for each, its Workflow's Report tests among them (`tests/toolbox/test_report_<workflow>.py`), where it adds
  `report_checks.principal_findings_problems_in` on its overview, passing

## Implements

D04, D06, D41, D43 ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- The shared check passes on explore's Reports, in a test this ticket adds to its own Report tests.
- The beginner reader reads the new sentences; its report is linked here.
- The Definition of done.

## Comments

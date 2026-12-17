# Describe and prepare: findings, Headlines and graphs

Type: task
Status: claimed
Blocked by: 02

## What to build

Describe's and both prepare runs' Report code writes, through `report_claims`:

- 3 to 5 Principal findings, or the one line saying there are none (prepare has none today);
- a Headline or plain label on every section;
- each section's essential graph (D41), starting from the prototypes' choice. Preparation
  impact draws the Raw and Clean comparison, which today has no graph on the page.
Lists each section's graph choice in the Comments, against D41's rule.

## Files

- eda_helper/report_describe.py
- eda_helper/report_prepare.py
- eda_helper/report_prepare_cards.py
- eda_helper/report_shared_topics.py
- tests for each, its Workflow's Report tests among them (`tests/toolbox/test_report_<workflow>.py`), where it adds
  `report_checks.principal_findings_problems_in` on its overview, passing

## Implements

D04, D06, D41, D43 ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- The shared check passes on describe's and prepare's Reports, in a test this ticket adds to its own Report tests.
- The beginner reader reads the new sentences; its report is linked here.
- The Definition of done.

## Comments

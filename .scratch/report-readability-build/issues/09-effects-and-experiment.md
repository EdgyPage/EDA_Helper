# Effects and experiment: findings, Headlines and graphs

Type: task
Status: claimed
Blocked by: 02

## What to build

As 07, for effects and experiment, which open on Prior exposure today with no findings.
An estimate checked on the rows set aside states both figures: "Robustness 17.9%" carries
the estimate on Training and on the rows set aside (12's round 2 rule). A pointer to a result
on the rows set aside names that result, never the Training estimate (12's `c` stated +55.2
where the rows set aside gave 48.2; a template from the numbers can't).

## Files

- eda_helper/report_effects.py
- eda_helper/report_effects_*.py
- eda_helper/report_experiment.py
- tests for each, its Workflow's Report tests among them (`tests/toolbox/test_report_<workflow>.py`), where it adds
  `report_checks.principal_findings_problems_in` on its overview, passing

## Implements

D04, D06, D41, D43 ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- The shared check passes on effects' and experiment's Reports, in a test this ticket adds to its own Report tests.
- The beginner reader reads the new sentences; its report is linked here.
- The Definition of done.

## Comments

- 2026-12-17, maintainer: the Toolbox faults fix (`9197a66` and the four before it, on dev) found in passing that the Effects Report's causal-graph figures read "drawn from 0 rows; none left out". Fix it with this ticket's section rewrite: a figure's Source line states its rows as `report_claims` does.

- 2026-12-17, maintainer: D45 makes what leads a Report one seam. Pick this Workflow's
  Principal findings in one function named `_principal_findings` in its Report code, and read
  the count rule from `report_claims.FEWEST_FINDINGS` and `MOST_FINDINGS`, never a number of
  its own. D44: 1 or 2 findings are shown; the overview writes the line saying why.

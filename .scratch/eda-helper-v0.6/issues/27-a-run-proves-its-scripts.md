# 27: A run proves its scripts before it publishes

Type: task
Status: open
Blocked by: 25, 26

## What to build

[D20](../decisions.md#d20---every-run-proves-its-scripts-before-it-publishes).

- Before publishing, the run executes each script in its own environment, one at a time, in a process of its own.
- The run reads each script's result file. The script only reports (D21); the run is what refuses.
- A script that doesn't match keeps that model's numbers out of the Report, which says so and names the number.
- The Report links each model's scripts and states the largest difference found.
- The Run plan counts the time.

**Measure the cost** on the example Study, for the models published and for every model. If proving takes more than a
quarter of the run, bring the user the numbers before merging.

## Files

`run.py`, `report_publish.py`, `report_explore_cards.py`, `run_plan.py`, `run_summary.py`, tests, `CHANGES.md`.

## Done when

- Tests: a script made to fail keeps its model out and the others in; a stopped run doesn't prove a script twice.
- Peak memory stays within the standard's budget, and the cost is in this ticket.

## Comments

# 63: Segment tables for the Leaderboard's top 5 models

Type: task
Status: open
Blocked by: 25

## What to build

[D29](../decisions.md#d29---06s-choices-importance-segment-tables-the-budget-convergence).
`segments_and_leads` makes Segment tables for the Leaderboard's top 5 models, not every compared
model; the Report says which models have tables. 05: the tables are most of the step's time. A
result change (D07): fewer tables, and Leads from fewer models.

## Files

- `eda_helper/steps_explore_segments.py` (`_segments_of`), `eda_helper/segments.py` if the
  count is its constant, the Report sentence naming the models with tables.
- `tests/toolbox/test_segments.py`, `test_steps_explore.py`.
- `CHANGES.md` (0.5.0), this ticket.

## Done when

- Tables exist for exactly the top 5 (fewer where fewer are compared), stated in the Report.
- The byte check lists every difference; the scaling test for the step runs.

## Comments

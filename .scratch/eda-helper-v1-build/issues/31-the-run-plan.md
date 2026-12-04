# The Run plan

Type: task
Status: open
Blocked by: 04, 05

## What to build

`eda_helper/run_plan.py`: the first step's work in explore, periods and effects. It builds the
Run plan as a Proposal (`records.Proposal`, with its checks) and an Artifact:

- the Report's own contents by Target, then each Grouping column and Period, each section
  listing the Artifacts it will make; from the header alone (no Clean dataset yet), the shape
  with no counts; after prepare, rows, Units and distinct values per group from `profile.json`,
  and how many test-grid cells and models each section will run;
- **Refuse:** a Grouping column that is an identifier (distinct values near the row count) or the
  Unit key; a Grouping column that is the Target or that prepare marked as made from it; a Period
  column that is neither a date nor a Period set;
- **Warn:** a number column used as a category; more than 50 levels (top-N plus "Other"
  offered); groups below the floors of 100 rows and 5 Units (they use the overall model); one
  level holding over 95% of the rows.

`accept_all` accepts a plan whose checks all pass, never one with a Refuse; a Warn takes a
Decision with a reason, recorded in the test ledger. (The gate itself, no suite step before the
plan's Decision, is the runner's, ticket 37.)

## Files

- `eda_helper/run_plan.py`
- `tests/toolbox/test_run_plan.py`

## Implements

v1-31 Q126-Q131 (all of it: the words, the plan's contents, the checks, the Toolbox computes
them, the plan is an Artifact and a Proposal, `accept_all` never takes a Refuse); v1-25 Q75 and
v1-26 (the floors).

## Done when

- Tests hold every Refuse and Warn on a planted case, the shape-only plan from a header, the
  counted plan from a synthetic profile, and that `accept_all`'s rule refuses a plan with a
  Refuse.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The checks' messages and the
  plan's section names are what a user sees: the beginner reader reads them.

2026-12-03, from build 03 (`910974d`): call `column_types.is_identifier` for the "identifier as
a Grouping column" refusal, not a check of your own.

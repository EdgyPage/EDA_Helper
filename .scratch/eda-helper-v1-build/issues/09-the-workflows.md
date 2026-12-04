# The Workflows and their overview

Type: task
Status: open
Blocked by: 01

## What to build

`eda_helper/workflows.py`, the one place the four Workflows are defined, as SQL-Composer's
`workflows.py` is (`../SQL-Composer/docs/workflows.md`): each one's start materials, end goal,
and ordered steps, each step a plain table row naming its function (the stubs ticket 01 left in
`steps_*.py` and `report_*.py`), the Run file sections it reads, and whether it is a Decision
(◆). It draws the overview, written to `docs/workflows.md` and held current by a test.

- prepare: read Raw data as strings and profile it; run the Cleaning scripts; propose types ◆;
  propose missing markers, drops, constant and identifier columns ◆; propose transforms ◆;
  propose the Split ◆; export the Clean dataset and its Report.
- explore: the Run plan ◆; read the Clean dataset and Objective; each Predictor's whole
  distribution and fits before and after transforms; each Predictor against each Target;
  collinearity and VIF pruning ◆; naive and pruned models; Segments and Leads; confirm; Report.
- effects: the Run plan ◆; read the Causal graphs and their datasets; check each graph (time
  order, Unit keys, coverage, implied independences); the graph search; each Node's adjustment
  set; one total-effect model per Node; robustness; confirm; Report on the graph.
- periods: the Run plan ◆; read a dated Clean dataset; week-by-week distribution distances;
  find Periods; test on held-out time; propose a Period column ◆; Report.

A Workflow always runs its full list; nothing here switches a step off.

## Files

- `eda_helper/workflows.py`
- `docs/workflows.md` (generated)
- `tests/toolbox/test_workflows.py`

## Implements

v1-23 Q44 (each Workflow's steps and Decisions, defined in one place with a generated
overview), Q26 (a Workflow always runs its full list); v1-31 Q130, Q131 (the Run plan is the
first step of explore, periods and effects, and the suite waits on its Decision); v1-21 Q79,
Q108 (the graph check always runs; the search on every effects run); v1-16 Q102 (steps are
plain functions); the v1 map's standing preference on Workflows.

## Done when

- Tests hold: every step names a function that exists; every Decision step is marked; the
  committed `docs/workflows.md` equals what `workflows.py` draws; the Run plan comes before any
  suite step.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The step names appear in the
  Report and notebook: the beginner reader reads them.

# periods' steps

Type: task
Status: open
Blocked by: 04, 16, 28, 29, 31, 36, 37

## What to build

The step functions ticket 01 stubbed in `eda_helper/steps_periods.py`, in ticket 09's order,
without renaming or adding steps:

1. the Run plan ◆ (ticket 31);
2. read a dated Clean dataset (a list of them, and of named Segments: periods searches per
   named Segment only);
3. week-by-week distribution distances (ticket 16), days when the Run file asks;
4. find Periods: timeline first, recurring and day-of-week groups as ticket 16 finds them;
5. test on held-out time (ticket 29);
6. propose a Period column ◆, written on acceptance as a Derived set (`periods-<name>-<n>/`,
   ticket 04) row-aligned with its Clean dataset, timeline Periods labelling only the dates
   searched;
plus the naive Grouping column × week grid with each group's size and its Leads (tickets 28,
36) for the Report; the Report step is ticket 46's. By default a dataset is one Period: a run
that finds no Period says so.

## Files

- `eda_helper/steps_periods.py`
- `tests/toolbox/test_steps_periods.py`

## Implements

v1-23 Q44 (periods' steps), Q47 (a Period column as its own versioned set); v1-20 Q63-Q67 and
Q111; v1-25 Q78 (only named Segments reach periods); v1-20 Q25 comment (the naive location ×
week grid with sizes and Leads); the v1 map ("Found, not imposed": by default one Period).

## Done when

- Tests hold, through the runner on a synthetic dated Clean dataset with planted Periods: the
  Periods found; a null dataset gives one Period; the accepted Period column lands as a Derived
  set a later explore run can name; a named Segment is searched apart and an unnamed one is not.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Claim and Proposal wording is
  what a user sees: the beginner reader reads it.

## Comments

- **From build 19 (the control charts table, `8b97831`):** with hundreds of rows a week, X̄ limits from within-week spread are narrow and many weeks fall outside them. Whether the step charts each week's mean on an I-MR chart instead is open on the whiteboard; the build's lead leans to it.

- **From build 32 (the Study, `12adef7`):** the Study's overview traces a Clean dataset to its run because it keeps a copy of its Run file; Derived sets and Causal graphs show "traced to no run". If they should be traced, keep a copy of the Run file beside each one this ticket writes.

- **From build 31 (the Run plan, `af03a56`):** call `run_plan_result(inputs, "<workflow>")` as the Workflow's first step.

- **From the build's lead:** a Derived set is handed to the runner through the `StepResult` field ticket 40 adds (build 37's open question, decided as option (a)); keep a copy of the Run file beside it (build 32).

- **From build 36 (Leads, `636ab67`):** the same call for the Grouping column × week grid's Segments.

- **From build 29 (testing Periods, `e943d37`):**
  after `timeline_periods`, call `period_tests.timeline_test(table, found, seed)` and use its `count` (1 unless `kept`) and `sentence`; when `count` is 1, propose no timeline Period column ("the data are one Period"). `recurring_test(table, seed)` on the weekly table; `day_groups_test(day_table, seed)` only when the Run file asks for day grain. `in_sample_effects(table, found.starts[count], seed)` only for kept Periods; `targets_by_period(targets, period_column)` after the column is written. Day grain over two years takes about 20 s.

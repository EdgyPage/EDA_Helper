# periods' steps

Type: task
Status: resolved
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

## Answer

Built 2026-12-04. periods' six steps are in `eda_helper/steps_periods.py`, in 09's order under
their stub names, with 14 tests through the runner in `tests/toolbox/test_steps_periods.py`:
planted Periods at one site of a two-year synthetic shift dataset, a null dataset, day grain,
a refusal, the wording check, and the example Study end to end within the memory budget.

- **Searches.** A search is one Clean dataset, along one date column of
  `columns.period_columns`, from one Target's Predictors (never the Target, Q64): on every
  row, then on each named Segment apart, each group of a Grouping column the Run file names
  (Q78). Step 2 lists them in `plan:period-searches`, which later steps read. An unnamed
  Segment is never searched. A search with fewer than 9 weeks (63 days) is "not searched" and
  taken as one Period.
- **Steps 3 to 5.** Distances and quantile bands per search; a control chart of each measured,
  counted or yes/no Predictor week by week; `timeline_periods`, `recurring_periods` and, at day
  grain, `day_of_week_groups`; then build 29's tests. `timeline_test` is the gate: unless it
  keeps the Periods, the search is one Period and no timeline column is proposed (the summary,
  `table:period-columns`, says "one Period"). In-sample effects only for kept Periods. Each
  test is a claim (never primary) and a Test ledger entry.
- **Step 6.** One Proposal per column (`period_column:<kind>_<target>[_<group column>_<group>]`,
  kinds `period`, `recurring_period`, `day_group`). Once accepted it goes into
  `inputs.columns` with a change record, the Target is shown per Period
  (`table:targets-by-period-<column>`, only now), and a `DerivedSetToWrite` named
  `periods-<dataset>-<n>` (`study.next_version_name`) holds every accepted column of that
  Clean dataset, row for row. A Segment's column labels only its rows; every other row, and
  a timeline column's unsearched dates, are "outside". With two full years a recurring column
  is proposed as exploratory only (v1-20 Q111). "change" on a Period column is refused.
- **Build 19's choice.** `MANY_ROWS_A_WEEK_CHART = "i_mr"`: a measured Predictor whose
  weeks hold over 10 rows is charted as each week's mean on an I-MR chart; c, u, np and p
  charts stay as `charts_for` picks them.
- **The grid and Leads (step 2).** `table:grid-<dataset>-<date>-<column>`: each group's rows,
  Validation rows and Units week by week. Leads come from `leads.leads_of` over the Grouping
  column's groups (named Segments only) on the Validation part, from the always-run models of
  each number or yes/no Target fitted here (`table:leads-...`, `table:segment-misses-...`).
  With 3 or more years of history no Lead is raised: persistence is tested on the
  Confirmation part, which periods never opens; the caption says so (user decision below).
- **Time on the example (50,183 rows, site as Grouping column):** about 4 minutes, most of it
  the Leads' segment tables (six models, Unit-resampled intervals). Planted data: step 2
  75 s, step 5 40 s.

## Comments

- **From build 19 (the control charts table, `8b97831`):** with hundreds of rows a week, X̄ limits from within-week spread are narrow and many weeks fall outside them. Whether the step charts each week's mean on an I-MR chart instead is open on the whiteboard; the build's lead leans to it.

- **From build 32 (the Study, `12adef7`):** the Study's overview traces a Clean dataset to its run because it keeps a copy of its Run file; Derived sets and Causal graphs show "traced to no run". If they should be traced, keep a copy of the Run file beside each one this ticket writes.

- **From build 31 (the Run plan, `af03a56`):** call `run_plan_result(inputs, "<workflow>")` as the Workflow's first step.

- **From the build's lead:** a Derived set is handed to the runner through the `StepResult` field ticket 40 adds (build 37's open question, decided as option (a)); keep a copy of the Run file beside it (build 32).

- **From build 36 (Leads, `636ab67`):** the same call for the Grouping column × week grid's Segments.

- **From build 29 (testing Periods, `e943d37`):**
  after `timeline_periods`, call `period_tests.timeline_test(table, found, seed)` and use its `count` (1 unless `kept`) and `sentence`; when `count` is 1, propose no timeline Period column ("the data are one Period"). `recurring_test(table, seed)` on the weekly table; `day_groups_test(day_table, seed)` only when the Run file asks for day grain. `in_sample_effects(table, found.starts[count], seed)` only for kept Periods; `targets_by_period(targets, period_column)` after the column is written. Day grain over two years takes about 20 s.

- **From build 42 (this ticket), 2026-12-04.**
  - *Files outside `## Files`, and why:* `eda_helper/workflows.py` (unmodified before; one
    line): periods' last step reads `("decisions",)` instead of nothing, so it re-runs after
    its Decisions and hands the runner the Derived set; `docs/workflows.md` regenerated from
    it.
  - *Needed changes I couldn't make:* the runner (`run._write_study_items`, or
    `clean_dataset.write_derived_set`) keeps no copy of the Run file beside a Derived set, so
    the Study overview still shows a periods set as "traced to no run" (build 32). An Artifact
    id's name may hold a `.`, but `artifacts` names its file with `with_suffix`, so everything
    after the last dot is lost and two ids can write one file; ids here use `-` instead.
    `steps_periods` imports `run_plan.unit_keys_of`, made public by ticket 41's uncommitted
    change to `run_plan.py`.
  - *Review (Standards):* fixed: a search is now a `_Search` dataclass (it was a dict typed
    `dict[str, object]`); the Proposal wording per kind is one table, `KIND_WORDS`; the nested
    f-string ids, a dead assignment and a conditional inside an f-string are gone. Answered:
    `_day_numbers` repeats `period_search._days_of` and `_json_number`/`_mondays_of` repeat
    helpers in `steps_explore.py` (another agent's uncommitted file), so folding them is
    handed on. Step 6 re-runs the search and tests to rebuild a column, since a Decision
    step reads only `decisions` and columns live in memory; it is seeded, so the same. The
    `xbar_s` branch of `MANY_ROWS_A_WEEK_CHART` is the other side of build 19's one constant.
    A rejected column's "left as it was" entry is the runner's (`proposal.columns`). Leads stay
    in this file: they are the grid's, and `leads` holds the method.
  - *Review (Spec):* the Run file copy and the 3-year Leads are recorded here and asked of the
    user; the control charts and quantile bands are build 19's note and v1-20 Q67's "each
    Predictor's quantile bands"; refusing "change" is kept (a Period column has no value to
    change to). A two-year recurring column is proposed as exploratory only (Q111). A test
    that a Target with no Predictor is refused was dropped: the Run file refuses it first.
  - *Beginner reader (Opus), on a planted run's prints, Proposals, claims and captions:*
    fixed here: the effects caption now says rows and weeks count both Periods compared; the
    Target-per-Period caption no longer implies its differences are unbiased; the distances,
    bands and control chart captions are plainer (the limits span every Period); the
    misses caption says the models are fitted only to find Leads; "Period set" is gone from a
    refusal. Handed on (other tickets' wording): the Run plan says "A periods run fits no
    models" while Leads show model results; `timeline_test`'s "take 61% off one Period's
    cost" and its unexplained block length and p-value; "exploratory only, never a primary
    finding" without saying what accepting means; step 5's title "on held-out time" for a
    permutation test; Lead sentences' "Something here may not be measured"; the Run plan's
    memory note and `test_grid_cells` line in a periods run; `gap_closed_by_columns` below 0;
    the modified BIC unexplained.
  - *For the user:* (1) with 3+ years of history periods raises no Lead (`leads_of` needs the
    Confirmation part): keep, or open the Confirmation part for Leads only? (2) Should the
    runner keep a Run file copy beside each Derived set (needs `run.py`)?

## For other tickets

- **31 (the Run plan):** periods fits the always-run models of each number or yes/no Target
  when the Run file names a Grouping column (for Leads); the plan's "A periods run fits no
  models, so model_fits is 0" is then untrue, and its `test_grid_cells` line and memory note
  read as noise in a periods run (beginner reader).
- **37 (the runner):** write a copy of the Run file beside each Derived set it writes, as it
  does for a Clean dataset, so the Study overview traces it (build 32).
- **06 (lineage and artifacts):** an Artifact id whose name holds a `.` loses everything after
  the last dot in its file name (`Path.with_suffix`), so `table:a.b` and `table:a.c` write one
  file; refuse a dot in a name, or name files without `with_suffix`.
- **16 (finding Periods):** make `period_search._days_of` public; `steps_periods._day_numbers`
  repeats it. Fold `_json_number` and `_mondays_of` with `steps_explore.py`'s copies.
- **29 (testing Periods):** the beginner reader stopped at "take 61% off one Period's cost,
  how far apart the weeks within Periods are", at a block length that differs by Segment with
  no reason given, and at "exploratory only, never a primary finding" with no word on what
  accepting the column means.
- **36 (Leads):** "Something here may not be measured" leans causal for a gap from one model
  family with persistence untested; `gap_closed_by_columns` can be negative, unexplained.
- **46 (periods Report):** Artifacts: `plan:period-searches` (`{"searches": [...]}`, each with
  `key`), `table:dated-data`, `table:grid-<dataset>-<date>-<column>`,
  `table:leads-<dataset>-<target>-<column>`, `table:segment-misses-...`,
  `table:distances-<key>`, `table:bands-<key>`, `table:control-chart-<dataset>-<date>-<predictor>-<chart>`,
  `table:period-search-<key>`, `test:recurring-<key>`, `test:day-groups-found-<key>`,
  `test:timeline-<key>` (with `periods`, the kept labels), `table:in-sample-effects-<key>`,
  `test:recurring-test-<key>`, `table:held-out-effects-<key>`, `test:day-groups-<key>`,
  `table:period-columns` (one row per search, its sentence and columns proposed) and
  `table:targets-by-period-<column>`.
- **54 (end to end and memory):** periods on the example with site as Grouping column takes
  about 4 minutes, most in the Leads' segment tables (Unit-resampled intervals for six models).

- **From build 41 (explore steps, `c89cb95`):**
  `_mondays_of`, `_json_number`, `_artifact_of` and
  `_add_result` are written in both `steps_explore.py` and `steps_periods.py`; one of each in a
  shared module (and a row in `docs/agents/standards.md`) once both steps have landed.

- **From build 46 (periods Report, `09b0f43`):**
  (1) `period_tests.recurring_test`'s `holds` is a numpy bool, and step
  5 writes `"proposed": test.proposed` to JSON: a three-year Study with recurring Periods
  crashes `held_out_tests` with "Object of type bool is not JSON serializable" (29 too); the
  three-year test here uses non-recurring Periods to avoid it. (2) Put each search's fragile
  boundaries and the weeks cut short into the Artifacts' data: 46 parses them out of the
  period-search and bands captions. (3) The Period column Lineage says "kept by their test"
  for a recurring Period not tested on a held-out year (the beginner reader's costliest stop).
  (4) Recurring Periods are proposed even where every search's timeline test kept none (the
  example Study). (5) The control charts table has no `rows_missing` or `notes`; its I-MR chart
  plots week means of many rows, which the I-MR guide entry says the Toolbox refuses. (6) The
  in-sample effects caption's n sums the rows column; `interval_method` counts both Periods'
  weeks as "within each Period". (7) Day grain still says "weeks" in its sentences.

- **Done in cleanup sweep 2 (`331eb72`):** helpers folded; build 46's (1) plain bools, tested on three years, (2) fragile steps and cut-short weeks in the data, (3) the Lineage wording, (6) the effects n and interval wording, (7) days at day grain. (4) and (5) are left.

- **Done in the fix wave (`600c6f8`):** (4) no recurring Period proposed where no search kept a Period by its test; (5) the control charts table has `rows_missing` and `notes`, and the I-MR guide entries say week means of many rows are charted.

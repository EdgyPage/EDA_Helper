# The Run plan

Type: task
Status: resolved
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

## Answer

Done, 2026-12-04, with `tdd` (the tests written first and red on the stub, then green; each
review finding that changed behaviour changed a test first). 28 tests in
`tests/toolbox/test_run_plan.py`, each on a small synthetic Study written through the column
cache, `write_clean_dataset`, `write_derived_set` and `write_run_file`.

- **`run_plan.run_plan_result(inputs, workflow)`**, the one function the first step of explore,
  effects and periods calls (prepare refused). It returns one Proposal, `run-plan` (step
  `run_plan_proposal`; `change` = the Clean datasets, Derived sets, Targets, Grouping and
  Period columns, so editing any of them makes its Decision stale), with `refuse` and `warn`
  sentences, and the Artifacts `table:run-plan` and, with a Grouping column and data,
  `table:run-plan-groups`.
- **Sections** in the Report's order: each Target, then by each Grouping column, each Period
  column, and each Grouping column within each Period column ("revenue by site within
  period"), each saying what it makes in that Workflow (`MAKES`). Counted: rows and Units where
  the Target is present, groups, groups meeting the floors, test-grid cells (explore's Target
  sections: the Predictors offered), model fits (1 for a Target; one per group meeting the
  floors; 0 in periods; empty for a date Period column, whose Periods the run finds). Counts are
  whole numbers or empty (`Int64`), and the captions say what each empty means.
- **Shape-only:** with no Clean dataset named, the sections from the Run file, every count
  empty; its header is `columns.kinds`. Checks it can make: a Target to group (Refuse); a Period
  column tagged category or number (Refuse); a number tag (Warn); a name marking an identifier
  (Warn only).
- **Counted checks.** Refuse: a role column no named dataset holds; a Grouping column that is a
  Target; one sharing a Raw data column with a Target by `lineage.raw_columns_of`; the Unit key
  (accepted `unit_key:` Decisions and `split.unit_key` in the Clean dataset's `run.json`); an
  identifier (prepare's type, or `column_types.is_identifier` on its values); a Period column
  neither a date nor a column of a `periods-…` Derived set. Warn: a numeric or integer
  Grouping column; more than 50 levels (`top_levels:` named); groups below 100 rows and 5
  Units **in the Validation part** (ticket 28 ranks there), named with their counts; a level
  over 95% of the rows. A refused Grouping column gets no warnings.
- **The Decision:** `check_run_plan_decision(proposal, decision)` refuses going ahead (accept or
  change) while the plan refuses, any bulk Decision while it warns, and any Decision without a
  reason while it warns; rejecting is always allowed. `warning_ledger_entries(proposal,
  decision)` gives one Test ledger entry per warning with the answer and reason.
- **Memory:** columns stay mapped; per-group counts are `bincount` over codes, and Units per
  group `unique` over group-and-Unit pairs (8 bytes a row each).

### Readings this ticket took (confirm or correct)

- **Counts from the Clean dataset, not `profile.json`.** Prepare's profile is its string pass,
  capped at 1,000 distinct values and 20 top levels and written before any Grouping column is
  named, so it can't hold every group's rows or its Units. The plan opens the Clean dataset's
  columns mapped, with `columns.json`, `lineage.json` and `run.json`; "a synthetic profile" is
  read as a synthetic Clean dataset.
- **Floors on the Validation part** (v1-25 Q75 "held-out rows", ticket 28 "Validation rows"):
  rows and Units columns are over every row, the floors over the `part` column's validation
  rows.
- **A name alone never refuses.** `site_id` typed categorical in prepare may group; prepare's
  type Decision settles the name. So the counted refusal asks `is_identifier("", share,
  values)` (values only) and the shape-only warning `is_identifier(column, 0.0, 0)` (name
  only), each commented.
- **"Made from a Target"** = sharing a Raw data column with a Target by the Lineage, which also
  catches the Target's own raw source.
- **One extra Refuse**, a role column no named dataset holds, so a misspelling stops here.
- **A reject on a warned plan needs a reason too** ("a Warn takes a Decision with a reason").
- **Not warned:** a crossed section (Grouping column within a Period set) whose groups fall
  below the floors; its counts show it, and the caption says `model_fits` 0 means every group
  uses the overall model. A warning per crossed section would repeat the Grouping column's.

### For other tickets

- **37 (runner):** call `run_plan.check_run_plan_decision` from `decide` and `accept_all` for
  the `run-plan` Proposal (`accept_all` passes `made_in_bulk=True` and skips a refused plan),
  and add `warning_ledger_entries` to the ledger once it is decided.
- **39 (Dashboard):** draw `table:run-plan` with its section names and captions; its own
  shape-only plan should list the same sections ("by X within Y") and the same checks the Run
  file alone allows.
- **40 (prepare):** the plan reads the Clean dataset's `part` column, `lineage.json` (as
  `lineage.write_lineage` writes it), and the accepted `unit_key:<column>` Decisions in its
  `run.json`; it doesn't read `profile.json`.
- **41, 42, 43:** call `run_plan_result(inputs, "<workflow>")`. **43:** list each Node's Clean
  dataset in `inputs.clean_datasets`, or the plan stays shape-only.
- **column_types (03's file) and R5:** `is_identifier` mixes the name rule with the
  near-unique rule; a values-only and a name-only function would remove the two calls above
  that pass a dummy argument. A recurring-task row for the next ticket blocked by 31 (39):
  "A Decision on the Run plan: `run_plan.check_run_plan_decision` (31)".

## Comments

**Code review** (2026-12-04, `review-standards` and `review-spec` on Sonnet, fixed point
`8a9d5b6`, the change uncommitted).

Spec axis, fixed: the floors counted every row, though Q75 and ticket 28 count held-out
(Validation) rows: now the Validation part, with `validation_rows` and `validation_units` in
the groups table. Readings 1 to 7 accepted (above); `test_grid_cells` and `model_fits` are now
defined in the caption; the extra Refuse and the reject-with-a-reason rule are recorded above.

Standards axis, fixed: captions built from the floor constants (`_floors_words`); the Unit
codes worked out once per dataset instead of rebound per section; `_target_made_from` renamed
`_made_from_target_refusal`; `_period_refusals` now `_period_column_refusal -> str | None`; an
all-missing Grouping column no longer divides by zero; sections listed once; the test helper
`counted_plan` renamed `counted_proposal`. Answered: the `is_identifier` calls (see Readings
and the hand-on); `dict[str, object]` hints follow `run_file`'s own; Benjamini-Hochberg in
`MAKES` is glossed in plain words, and the Report section links its guide entry (11);
`check_run_plan_decision` and `warning_ledger_entries` are module functions, not public names
(the eleven are unchanged); the row they may need is handed on above.

**Beginner reader** (2026-12-03, Opus): [report](../reports/31-beginner-reader.md). Done:
stop 1 (the evidence counts the table's rows), 2 (captions say what each empty count means;
counts are `Int64`), 4 (captions define both counts, and a periods plan's says it fits no
models), 5 (why several Units; a Unit in two groups counts in each), 6, 8 (change and reject in
the docstring), 9 ("Every check the Run file allows passed."), 10 ("typed integer"; one group
"uses", several "use"), 11, 12, 13 (lower-case "other"), 14 (95% stated), 15 ("within"), 18;
the four overclaims reworded, and effects' text now says "affects … if the drawn graph is right
and complete", held by a new test that runs every sentence and `MAKES` text through
`wording.banned_phrases_in`. Left: stop 3 (see Readings), 7 (the caption says a refused
section doesn't run), 16 (in a periods run the Period column is the date searched), 17 (minor).

- **From build 43 (effects steps, `94a0a35`):**
  don't mention `test_grid_cells` in an effects run's caption, and name
  "reached the end" as an added Target.

- **From build 42 (periods steps, `95910ab`):**
  periods fits the always-run models of each number or yes/no Target
  when the Run file names a Grouping column (for Leads); the plan's "A periods run fits no
  models, so model_fits is 0" is then untrue, and its `test_grid_cells` line and memory note
  read as noise in a periods run (beginner reader).

- **From build 47 (effects Report, `84de1ae`):**
  an effects run's plan says "2 sections for 2 Targets" (the Report has
  reached the end too) and its table's columns and caption are explore's.

- **Done in cleanup sweep 2 (`331eb72`):** periods counts its model fits for Leads; `test_grid_cells` only in explore's caption; "reached the end" named as an added Target. Build 47's effects-plan items are not done.

- **Done in the fix wave (`170bc68`):** an effects run's plan names "reached the end" as an added section and has its own caption.

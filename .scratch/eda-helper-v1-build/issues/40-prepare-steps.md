# prepare's steps

Type: task
Status: open
Blocked by: 02, 03, 04, 12, 20, 33, 37

Gap G6 (where "was missing" indicators are proposed) decides whether they are a prepare step's
Proposal here; gap G3 decides how the exported Clean dataset is handed to the notebook.

## What to build

The step functions ticket 01 stubbed in `eda_helper/steps_prepare.py`, in ticket 09's order,
without renaming or adding steps, each a plain function from `StepInputs` to `StepResult`:

1. read Raw data as strings and profile it (tickets 02, 03), every input a list of sources;
2. run the Cleaning scripts (ticket 33);
3. propose types ◆ (ticket 03), and write the Types form Artifact: one row per column with its
   proposed type, share that parses, missing markers, distinct count and a few example values;
4. propose missing markers, drops, constant and identifier columns ◆, identifiers offered as
   Unit keys, high-cardinality categoricals offered as Grouping column candidates;
5. propose transforms ◆ (ticket 20), Target-blind, each a new column beside its raw one, plus
   the dates' two Predictors and the user's combination Predictors, each with a change record;
6. propose the Split ◆ (ticket 12);
7. export the Clean dataset (ticket 04) with its `part` column, `lineage.json`, `profile.json`
   and the Run file copy; the Report step is ticket 44's.

## Files

- `eda_helper/steps_prepare.py`
- `tests/toolbox/test_steps_prepare.py`

## Implements

v1-23 Q43 (transforms proposed in prepare, Target-blind, beside the raw column), Q44 (prepare's
steps and Decisions); v1-15 (types, markers, identifiers, high-cardinality); v1-28 Q112 (the
Types form, an Artifact); v1-30 Q121 (date Predictors); v1-17 Q85 (combinations made in
prepare); v1-14 Q100 (the export); v1-13 Q48 and v1-14 Q88-Q95 (the Split proposed in prepare);
v1-16 Q38 (Split folders processed as batches).

## Done when

- Tests hold, through the runner (ticket 37) on synthetic Raw data: `go` stops at each Decision
  in order; `accept_all` then `go` exports a Clean dataset whose every column's Lineage runs back
  to Raw data columns; re-running after changing one Decision redoes only the steps after it; the
  Types form holds no data rows beyond its examples; nothing reads a Target before the Split.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Proposal wording is what a
  user sees: the beginner reader reads it.

2026-12-03, from build 03 (`910974d`):
- Merge an accepted `missing:` marker into that column's type Decision before the cache reads it.
- An ambiguous date's type Proposal carries `format_choices` and no `format`. Today the cache
  (04) would read every value as failed: refuse it with a plain message until a format is
  chosen. `cache.py` is 04's file, and this ticket is blocked by 04, so change it here.
- Add the standards-table row for `column_types.is_identifier`, which ticket 31 calls.
- Build 03 put the `missing:` Proposal in the type step, not step 4, and added `unit_key:`,
  `grouping:` and `top_levels:` Proposals.

## Comments

- **From build 12 (the Split, `2b9f09c`):** buffer rows and held-out-Unit rows keep their part and are marked in `Split.left_out`, with stratum weights beside them. The Clean dataset's `part` column takes only the three parts, so it can't carry `left_out` or the weights, and a later run would then fit on buffer rows. Prepare must keep them: a fourth level of `part`, or a second column. Open on the whiteboard for the user. Also, `split_proposal` should read the Run file's `columns`, since the strata default to the Grouping columns (09's step wiring).

- **From build 20 (the transforms table, `4b42631`):** `suite_transforms.py` imports the private `cache._measure_values` so it reads numbers exactly as the column cache does. Make that reader public here (a recurring-task row: reading a value as a number the cache's way), and fold the duplicated `_listed` and `_is_number` helpers into it.

- **From build 31 (the Run plan, `af03a56`):** the plan reads the Clean dataset's `part` column, `lineage.json` (as `lineage.write_lineage` writes it), and the accepted `unit_key:<column>` Decisions in its `run.json`; it doesn't read `profile.json`.

- **From the build's lead, deciding build 37's open question:** steps write nothing (Q102), and `StepResult` had no way to hand the runner a column cache, Clean dataset or Derived set to write. Decided: option (a). This ticket adds a field to `records.StepResult` naming the Study items to write, and the runner's code in `run.py` that writes them (through `clean_dataset` and `cache`'s writers) and then calls `study.write_overview`; `records.py` and `run.py` join this ticket's Files for that only. Ticket 42 uses the same field for a Derived set. Also from 37: new columns live in memory only, so a finished step that made columns runs again whenever a later step runs; confirm or improve.

- **From build 27:** `_listed` now exists in five files; fold them with the public number reader (build 20's note).

- **From build 39 (Dashboard graph and Run plan, `9539842`):** the Run plan panel reads a Clean dataset's `columns.json` for types; if the Dashboard should read the Types form's CSV instead, name its headers. The page copies `column_types._has_identifier_name`'s two patterns as `dashboard.IDENTIFIER_NAME_PATTERNS`; if this ticket touches `column_types.py`, expose them as a public constant.

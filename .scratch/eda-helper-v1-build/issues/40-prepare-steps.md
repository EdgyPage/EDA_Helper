# prepare's steps

Type: task
Status: resolved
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

## Answer

Built 2026-12-04. prepare's seven steps are in `eda_helper/steps_prepare.py`, in 09's order
and under their stub names, with 25 tests through the runner on the example Study (50,183 rows)
and small synthetic data in `tests/toolbox/test_steps_prepare.py`.

- **Study items (the lead's option (a)).** `records.StepResult` gains `study_items`, a list of
  three new records: `ColumnCacheToWrite(name, chunks, column_types)`,
  `CleanDatasetToWrite(name, cache_name, cached_columns, new_columns, part, profile)` and
  `DerivedSetToWrite(name, clean_dataset, columns)`. A step puts the columns it made in
  `inputs.columns` with their change records, as before, and names them in the item. As the
  step finishes, `run._write_study_items` writes each (`cache.write_column_cache`,
  `clean_dataset.write_clean_dataset` with the run's Lineage and a copy of its Run file,
  `clean_dataset.write_derived_set`), prints what it wrote, and calls `study.write_overview`;
  then the Proposals and the Checkpoint. A Checkpoint keeps every field but `study_items`.
- **Ticket 42** returns `StepResult(change_records=..., study_items=[DerivedSetToWrite(
  name=study.next_version_name(study_folder, "periods-weekly"), clean_dataset="clean-orders-3",
  columns=[...])])`, the named columns in `inputs.columns`; a test here holds that with a stub
  periods Workflow.
- **37's note (new columns live in memory only).** Confirmed, and it costs prepare nothing:
  only the export, the last step, makes columns. Steps 4 to 6 hand the typed columns to the
  runner (`typed-columns-<dataset>-<12 hex digits>`, named for the fingerprint of the sources,
  each Cleaning script's hash, the decided types and the Toolbox version), so a later step
  reopens them from the Study rather than re-running.
- **The data.** Raw data sources stack into one Clean dataset, so their columns must match
  (refused at step 3 otherwise). With Split folders, steps 1 and 2 run once a folder and the
  export holds every batch. Its name is the first source's without its ending and a trailing
  number: `orders.zip` gives `clean-orders-1`.
- **Step 4** reads each type Decision (accept; reject keeps the text as "free text" with a
  "left as it was" entry; a changed name, an ordinal's level list, or a whole type dict),
  merges the accepted `missing:` markers into it, and proposes `drop:` (constant or empty),
  `was_missing:` (1% or more of rows missing once read: gap G6 answered here) and 03's role
  Proposals, kept only where the decided type fits.
- **Split (build 12).** `part` keeps three levels; `split_left_out` (bool) and
  `split_stratum_weight` (float) sit beside it, each with a change record from the `split`
  Proposal; `part` has its Lineage entry. The seed, where the Run file leaves it empty, comes
  from the typed columns' name, so step 6 and the export draw the same Split. The Split reads
  only the date, the Unit key (the Run file's, or the one accepted `unit_key:` Decision) and
  the strata, never a Target; the export refuses a rejected or changed Split.
- **For 39:** the Types form is `packet/table/types-form.csv` with headers `column,
  proposed_type, share_parsed, missing_markers, distinct, examples` (share a percent rounded
  down; markers and examples joined by "; "; distinct "1000 or more" when capped). The
  Dashboard's Run plan panel can keep reading the Clean dataset's `columns.json`: its types are
  the decided ones, the Types form's only the proposed.
- **Gap G3:** the run prints `Wrote the Clean dataset clean-orders-1: <folder>`; ticket 48's
  notebook reads that folder with `open_clean_dataset`.

## Comments

- **From build 12 (the Split, `2b9f09c`):** buffer rows and held-out-Unit rows keep their part and are marked in `Split.left_out`, with stratum weights beside them. The Clean dataset's `part` column takes only the three parts, so it can't carry `left_out` or the weights, and a later run would then fit on buffer rows. Prepare must keep them: a fourth level of `part`, or a second column. Open on the whiteboard for the user. Also, `split_proposal` should read the Run file's `columns`, since the strata default to the Grouping columns (09's step wiring).

- **From build 20 (the transforms table, `4b42631`):** `suite_transforms.py` imports the private `cache._measure_values` so it reads numbers exactly as the column cache does. Make that reader public here (a recurring-task row: reading a value as a number the cache's way), and fold the duplicated `_listed` and `_is_number` helpers into it.

- **From build 31 (the Run plan, `af03a56`):** the plan reads the Clean dataset's `part` column, `lineage.json` (as `lineage.write_lineage` writes it), and the accepted `unit_key:<column>` Decisions in its `run.json`; it doesn't read `profile.json`.

- **From the build's lead, deciding build 37's open question:** steps write nothing (Q102), and `StepResult` had no way to hand the runner a column cache, Clean dataset or Derived set to write. Decided: option (a). This ticket adds a field to `records.StepResult` naming the Study items to write, and the runner's code in `run.py` that writes them (through `clean_dataset` and `cache`'s writers) and then calls `study.write_overview`; `records.py` and `run.py` join this ticket's Files for that only. Ticket 42 uses the same field for a Derived set. Also from 37: new columns live in memory only, so a finished step that made columns runs again whenever a later step runs; confirm or improve.

- **From build 27:** `_listed` now exists in five files; fold them with the public number reader (build 20's note).

- **From build 39 (Dashboard graph and Run plan, `9539842`):** the Run plan panel reads a Clean dataset's `columns.json` for types; if the Dashboard should read the Types form's CSV instead, name its headers. The page copies `column_types._has_identifier_name`'s two patterns as `dashboard.IDENTIFIER_NAME_PATTERNS`; if this ticket touches `column_types.py`, expose them as a public constant.

- **From build 40 (this ticket), 2026-12-04.**
  - *Files outside `## Files`, and why:* `records.py` and `run.py` (the lead's decision);
    `cache.py` (`measure_values` public, the ambiguous-date refusal); `suite_transforms.py`
    (imports `measure_values`); `clean_dataset.py` (`open_clean_dataset(folder, columns=None)`
    also opens a column cache, and only the columns named, so steps 5 to 7 read a few typed
    columns, never an identifier's levels); `workflows.py` and the generated
    `docs/workflows.md` (step 5 reads `combinations`, step 6 `columns`, step 7 `columns` and
    `split`, not `inputs`, so the export is one piece); `tests/toolbox/test_records.py`,
    `test_cache.py`, and `test_workflows.py` (a steps file's helpers start with `_` and
    aren't steps). My three `docs/agents/standards.md` rows (`open_clean_dataset` widened,
    `cache.measure_values`, `column_types.is_identifier`) went into `0280d7a` with the cleanup
    sweep, which staged the whole file.
  - *Review (Standards):* `lineage.json`'s shape is built in `run.py` as well as
    `lineage.write_lineage` (hand-on below; `lineage.py` is 06's). The "is a column folder
    written" check (`columns.json` exists) appears in four places (hand-on below). The
    duplicated Clean dataset name is now `_clean_name_of`, and the Cleaning record helpers
    take `CleaningScriptRecord`. `_cast_entries` assumes every type Proposal has a Decision.
    That holds because the runner never runs step 4 while step 3 waits. `GOING_AHEAD` is kept.
  - *Review (Spec):* a Split on no column can't reach the export: `split_of` refuses it at
    step 6 ("The Split names no column at all"), now tested. `part` now has a Lineage entry,
    and the test no longer skips it. The kind-tag sentence (`columns.kinds` from the
    Dashboard), the picked seed, the date warning, the refused Split change and λ 1's "left
    as it was" entry each answer a refusal or Lineage rule rather than add scope.
  - *Beginner reader:* fixed the captions' "more rows than that" (now names the 200,000-row
    sample), the percent and fraction units, "column cards", the date warning's
    `run.decide("split", "accept", reason=...)`, the balance rule now named (floors and
    rebalance) with what to do, an example of a changed transform's dict, the was-missing
    wording and its 1%, "rejecting keeps it" on the empty-column drop, and the runner's
    "kept" (now "reused it"). Left for the user: "Split folder" reads as one of the Split's
    parts (a glossary word?); "stratum", "buffer" and "held-out span" aren't in the glossary;
    the Split evidence prints the method's code name (`blocked_season`); the Split checks give
    SMD and KS with no rule of thumb or guide link; "top levels" (03's Proposal) is unexplained;
    cache.py's other refusals say "in the Run file" rather than `run.decide(...)`.
  - *Memory:* with 2,000-row chunks, the streaming steps stay flat from 8,000 to 32,000 rows
    (1.5x + 1 MiB). Steps 5 to 7 read whole typed columns, under 256 bytes for each added row
    (170 to 220 measured). The runner's write of the typed columns isn't in any step's record;
    `test_cache` holds it flat.
  - *For 39:* `column_types.py` isn't touched, so `_has_identifier_name`'s patterns stay
    private. Hand-on to 03's owner: expose them as one public constant for
    `dashboard.IDENTIFIER_NAME_PATTERNS` to copy.
  - *For other tickets:*
    - Fold `_listed` (five files) and `_is_number` (collinearity, run_file, study,
      suite_transforms) into one function with a standards row. None of those files is this
      ticket's.
    - 06: one `lineage_json_of(entries, cleaning_scripts)` that `write_lineage` and
      `run._write_study_items` both call.
    - 04: one public "is this column folder written" check (`columns.json` exists) for
      `run.py`, `steps_prepare.py`, `clean_dataset.py` and `cache.py`.
    - 41: fit and score without `split_left_out` rows, weight by `split_stratum_weight`, read
      the `top_levels:` Decisions, and check the Split's balance again once Targets are known.
      (Prepare's checks compare the strata only, Target-blind.)
    - 44: the Report reads `profile:raw-data` (with `-<folder>` per Split folder),
      `table:cleaning-scripts`, `table:types-form`, `profile:columns`,
      `table:column-summary`, the transform tables and `table:split-coverage`, `-checks` and
      `-merges`.
    - Housekeeping: each new set of type Decisions leaves a `typed-columns-*` folder in the
      Study; nothing deletes the old ones yet.
  - *Readings for the user to confirm:* the 1% was-missing threshold; a rejected type kept as
    free text; the seed taken from the typed columns' name; the Split's checks on the strata
    only; sources stacked into one Clean dataset.

- **From build 43 (effects steps, `94a0a35`):**
  make one id-name helper for `steps_effects`, `steps_explore`
  and `steps_periods`.

- **From build 44 (prepare Report, `6dc2183`):**
  - Add a graph Artifact per number and date column, or histogram bins in `profile:columns`,
    so the Report can draw the whole distribution.
  - Give the Split's Confirmation sentence its own field (such as
    `change["confirmation_sentence"]`). The Report cuts it from the evidence at
    `AFTER_THE_SENTENCE`.
  - Give the Confirmation sentence a size, and don't repeat it as the evidence.
  - Wording the beginner reader stopped on:
    - "blocked_season";
    - "the balance rule", which doesn't say which check failed (split-checks doesn't mark the
      row);
    - "with 1 distinct values";
    - the Box–Cox Proposal's "it";
    - the power-transforms caption;
    - the seed printed with separators;
    - "standard_inside".

- **From build 47 (effects Report, `84de1ae`):**
  once `artifacts.id_name_of` is committed, 47 should import it in
  place of `steps_effects._id_name_of`.

- **Done in cleanup sweep 2 (`95f09aa`):** `table:histograms` drawn by prepare's Report; `change["confirmation_sentence"]`; `cache.is_column_folder`; `column_types.IDENTIFIER_NAME_PATTERNS`; one id-name helper, `artifacts.id_name_of` (`d922640`, `2536f5a`). The Split's wording items in `split.py` are left.

- **Done in the fix wave (`170bc68`):** the Split's Proposal explains its shape (`split.method_text`) and names each failed check (`Split.rule_failures`); a seed is written with no commas; standard_inside explained in the caption.

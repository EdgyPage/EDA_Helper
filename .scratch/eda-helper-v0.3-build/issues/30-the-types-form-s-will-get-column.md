# The Types form's "will get" column and the Run plan's count

Type: task
Status: resolved
Blocked by: 07, 08, 09, G1

## What to build

D27 Q8: a person sees what each column type will get before a run.

- **The Types form** gains a "will get" column listing each column's features from 07's
  catalog, marked on, proposed by a check, or when named.
- **The Run plan** counts each Target's features before anything runs.

## Files

- `eda_helper/steps_prepare.py`, `eda_helper/report_prepare.py`, `eda_helper/run_plan.py`
- `tests/toolbox/test_steps_prepare.py`, `test_report_prepare.py`, `test_run_plan.py`

## Implements

D27 Q8.

## Done when

- On the example, each column's "will get" matches the catalog for its confirmed type, and the
  Run plan's count matches what 15 makes.
- The Types form still pastes into Copilot as one row per column.
- The column and the count are what a user reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests first. Three Prepare and Report cases failed for the missing Types form
  column. Two Run plan cases failed for the missing feature-count Artifact. The plan
  tests read the registered Explore step's inputs and compare its planned count with
  the actual model feature columns for default and named requests.
- The Run plan's existing CSV header is shared with the Dashboard. The feature
  counts get a separate table and are included in the Proposal evidence.
- The Types form uses the catalog to show one preview cell per column. When a type
  changes, the Report uses the confirmed type for the preview and keeps the original
  profiling counts. [Beginner-reader report](../reports/30-beginner-reader.md).
- The Run plan estimates the new model columns from defaults and named requests for
  each Target's first suitable Clean dataset. It caches the Prepare Run file per
  dataset, leaves out Derived sources without Raw Lineage, and skips named history
  when no Training Unit has an earlier dated row. Date and history checks and later
  Decisions can change the count. The existing Proposal Artifact list test gained
  the new table ID. The tests-first assertions were preserved.
- Independent growth checks used numeric columns loaded before measurement. With
  eight Predictors, doubling Training rows from 250,000 to 500,000 took 2.17 times
  as long. At 250,000 Training rows, doubling Predictors from eight to 16 took
  1.60 times as long and moved the Python-traced peak from 2.39 to 2.40 MiB
  (1.00 times at the reported precision). The existing Prepare Workflow memory
  guard also passed from 8,000 to 32,000 rows.
  Run `pytest --full -n 0 -rP -p no:cacheprovider tests/toolbox/test_run_plan.py -m scaling`
  with the repository venv for the feature-count checks.
- The Explore-only caller in `workflows.py` now reads `columns.features` at the
  Run plan step. Regenerated its matching line in `docs/workflows.md`, as required
  by the overview consistency check. Ticket 16 also changes the Run plan import hunk and adds
  `_Dataset.prepare` and `prepared_split_unit`. During integration, reuse that
  saved Prepare record and helper. Factoring the planned and fitted output names
  together is deferred across the two ticket scopes.
- A read-only patch check against ticket 16's recovery worktree identified overlapping
  context in the import blocks of `run_plan.py` and `steps_prepare.py` and the Explore
  step registration in `workflows.py`. Keep ticket 16's relocated Split constant and
  whole-Objective profile read alongside this ticket's catalog imports and
  `columns.features` Run plan read.
- Example reconciliation. The Explore Run plan estimated nine feature columns for
  each of `late` and `order_value`. Each set matched the nine default columns in the
  saved model features table. Decisions accepted later added four columns for
  `late` and 22 columns for `order_value`.
- Final verification. The broad focused batch had 352 passes and identified two dense
  comprehensions in the tree check. Rewrote the date-pair scan and regenerated the
  Workflow overview. The affected Run plan, Workflow, row-loop and standards rerun passed
  all 174 cases. The 12 Prepare and Explore end-to-end checks passed, including Report
  honesty, size, evidence links and checkpoint rebuilding. The end-to-end Reports used
  357,870 bytes for Prepare and 3,003,477 bytes for Explore, approximately 7% and 57% of
  the 5 MiB limit respectively.

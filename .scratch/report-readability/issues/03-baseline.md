# The baseline Reports and their tasks

Type: task
Status: open
Blocked by: 02

## What to build

The fixed inputs every round reads ([D08](../decisions.md#d08---the-baseline-reports)).

- **The runs.** describe on orders (no Target); the full explore run on order_value and late;
  effects on staffing, with the prepare runs they need. From the example Study, at the
  Toolbox's normal settings, answering each stop as `tests/toolbox/test_end_to_end.py` does.
  A committed `review_output.py study <folder>` makes them, so the baseline can be made again
  after the build map; the git-ignored `Prototype/run_example_sweep.py` shows the way, and is
  deleted once `study` replaces it.
- **Frozen.** `mark` the Study into `Prototype/report-readability/baseline/`; no round
  regenerates it. Add a `baseline` row per Report to the log's Prototype pages table, and
  record the commit it was made at.
- **The tasks.** In `tools/report_tasks/`, three or four for each persona on each of the three
  Reports, written for the role (ops manager on effects: "Does more staff on shift mean fewer
  late orders, and by about how much?"), each graded from the frozen run's `publication.json`
  or packet. Some answers are on the Report overview, some deep in a Topic; at least one per
  Report sits on a page that draws no figure today. A task has one right answer a reader could
  reach from the page; one that needs the packet's files is the analyst's alone.

## Files

- `tools/review_output.py`, `tests/repo/test_review_output.py` (`study`)
- `tools/report_tasks/` (describe, explore, effects)
- delete `Prototype/run_example_sweep.py` (git-ignored)

## Done when

- `study` makes the runs; a test makes a small Study with it (not the explore run, which
  CI's walks already cover).
- Every task grades right against its own frozen run.
- The `code-review` skill has run with this ticket as its spec.

## Answer

## Comments

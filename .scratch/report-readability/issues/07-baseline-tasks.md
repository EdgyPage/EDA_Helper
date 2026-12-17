# The baseline's tasks

Type: task
Status: open
Blocked by: 03, and the maintainer's run of `study` into the main checkout's
`Prototype/report-readability/baseline/`

## What to build

The persona tasks every round grades ([D08](../decisions.md#d08---the-baseline-reports),
[D11](../decisions.md#d11---personas-do-tasks-not-open-review)), written against the frozen
baseline 03's `study` made ([D25](../decisions.md#d25---the-baseline-is-made-between-two-tickets)).

- **The tasks.** In `tools/report_tasks/`, one file per baseline Report (describe, explore,
  effects), in 02's format: three or four for each persona on each Report, written for the
  role (ops manager on effects: "Does more staff on shift mean fewer late orders, and by about
  how much?"), each graded from the frozen run's `publication.json` or packet. Some answers are
  on the Report overview, some deep in a Topic; at least one per Report sits on a page that
  draws no figure today. A task has one right answer a reader could reach from the page; one
  that needs the packet's files is the analyst's alone.
- **Frozen.** Add a `baseline` row per Report to the log's Prototype pages table, with the
  commit `made.json` records.

## Files

- `tools/report_tasks/` (describe, explore, effects)
- `.scratch/report-readability/decisions.md` (the Prototype pages rows)

## Done when

- Every task grades right against its own frozen run: a check run on this computer, since the
  frozen runs are git-ignored; its output is quoted in the Answer.
- A repo test reads every task file in 02's format.
- The `code-review` skill has run with this ticket as its spec.

## Answer

## Comments

# prepare's Report

Type: task
Status: open
Blocked by: 23, 38, 40

## What to build

The Report function ticket 01 stubbed in `eda_helper/report_prepare.py`, built in ticket 38's
shell: one card per column, those needing a Decision first, each with its proposed against
decided type, parse failures with examples, missing values by marker, distinct count, the whole
distribution or top levels with "other" (ticket 23), and its Lineage so far; each Proposal inline
with its evidence and Decision; the Split's parts with their sizes per Segment, its match checks,
buffers' cost and the sentence on what the Confirmation score means; the Types form; rows dropped
at each step and why.

## Files

- `eda_helper/report_prepare.py`
- `tests/toolbox/test_report_prepare.py`

## Implements

v1-15 Q56 (one card per column, Decisions first, and its contents); v1-14 Q99 (Proposals
read-only with evidence, id and Decision); v1-14 Q88-Q91 and v1-26 (what the Split's part of the
Report says); v1-13 Q49 (always shown); v1-18 (the Article).

## Done when

- Tests hold, on a Report from ticket 40's steps over synthetic Raw data: `report_checks.py`
  passes; the cards needing a Decision come first; each failure example is escaped; the Split's
  sentence matches its shape.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The Report is what a user
  sees: the beginner reader reads it.

## Comments

- **From build 38 (the Report shell, `fef9fa3`):** Lineage evidence from the prepare run's own packet shows as plain id text, since only this run's Artifacts are linked.

- **From build 40 (prepare steps, `3fc6145`):** the Report reads `profile:raw-data` (with `-<folder>` per Split folder), `table:cleaning-scripts`, `table:types-form`, `profile:columns`, `table:column-summary`, the transform tables and `table:split-coverage`, `-checks` and `-merges`.

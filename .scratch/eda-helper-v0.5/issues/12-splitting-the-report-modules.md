# 12: Splitting report.py and report_describe.py

Type: task
Status: open
Blocked by: 09, 10, 11

## What to build

[D17](../decisions.md#d17---the-05-notes-drain-into-this-map), from the 0.5 notes: after the
Report consolidation, `report.py` (1,086 lines) and `report_describe.py` (674) are still
larger than the largest `report_explore_*` sibling. Split each along its section dividers,
once 09, 10 and 11 have settled what they hold.

- Split at the existing section dividers. Keep tightly coupled sections together where they
  share inputs and helpers. List each new module in `tools/toolbox_registry.py` with what
  it may import. Names follow `docs/agents/standards.md`.
- A pure move: no behavior or wording changes.

## Files

- `eda_helper/report.py`, `report_describe.py` and the sibling modules extracted from them.
  Keep assembly in the two original modules. Separate reading step results and Lineage,
  rendering claims and Proposals, and rendering evidence from assembling the page. Group
  Describe's sections by the Topics they serve. Give each moved function one home and
  update its callers directly. Reuse an existing sibling where it already owns the job.
- `tools/toolbox_registry.py` and the one-place table in `docs/agents/standards.md`.
- Imports and references at the actual callers, including the Report tests and tools.
  Preserve the offline page contract, public notebook API and existing checks.
- `tests/repo/test_standard.py` or the existing module-size check's file, solely to remove
  the two exceptions once the modules pass the same bound as their peers. This ticket.

## Done when

- Neither file is the largest of its siblings, and the registry and standards table name the
  new modules.
- The byte check passes.

## Comments

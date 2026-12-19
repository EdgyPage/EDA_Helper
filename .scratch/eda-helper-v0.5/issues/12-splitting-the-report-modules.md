# 12: Splitting report.py and report_describe.py

Type: task
Status: open
Blocked by: 09, 10, 11

## What to build

[D17](../decisions.md#d17---the-05-notes-drain-into-this-map), from the 0.5 notes: after the
Report consolidation, `report.py` (1,086 lines) and `report_describe.py` (674) are still
larger than the largest `report_explore_*` sibling. Split each along its section dividers,
once 09, 10 and 11 have settled what they hold.

- One module for each concern the dividers name, each listed in `tools/toolbox_registry.py`
  with what it may import; names follow `docs/agents/standards.md`.
- A pure move: no behavior or wording changes.

## Done when

- Neither file is the largest of its siblings, and the registry and standards table name the
  new modules.
- The byte check passes.

## Comments

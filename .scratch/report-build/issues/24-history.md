# Preserve snapshots and explicitly rebuild older runs

Type: task
Status: claimed
Blocked by: 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q50, 65–70

Keep the latest successful generation by default and allow named snapshots that preserve pages, notes and evidence. Rebuild historical Reports only on request using compatible saved results. Leave originals intact. Avoid legacy aliases and a parallel renderer.

## Files

- `eda_helper/report_history.py` (new)
- `tests/toolbox/test_report_history.py` (new)

## Done when

Test replacement with and without a snapshot, duplicate names, missing older evidence, unknown exposure and a moved historical folder. Verify contents after subsequent edits, no refits and no silent migration.

## Comments

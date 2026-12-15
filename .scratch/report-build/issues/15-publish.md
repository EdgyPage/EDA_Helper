# Verify and publish a complete generation

Type: task
Status: open
Blocked by: 09, 11, 12, 13, 14

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q13, 16, 46–49, 62–63, 65–69

Connect a shared publisher to the runner. Build a candidate set, verify required pages, anchors, notes and evidence, then switch the entry point to the complete set. Preserve the previous pages and their evidence until success. Record potential exposure for findings made available, including previews. Introduce a transition path only while Workflows move.

## Files

- `eda_helper/run.py`
- `eda_helper/report.py`
- `eda_helper/records.py`
- `tests/toolbox/test_run.py`

## Done when

Inject interruption, bad link, missing evidence and failed render. Reopening the last successful generation still resolves its own evidence. Retry publishes one consistent set. A note-only rebuild runs no analytical step. Tests distinguish unavailable history from a clean history.

## Comments

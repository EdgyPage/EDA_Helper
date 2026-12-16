# Verify and publish a complete generation

Type: task
Status: claimed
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

- From 04, pass `replacing=True` to `record_exposure` when replacing a Report.
  Keep missing older records visible. Resolve the dependency on `run.runs_of` and
  `run.REPORT_FILE` before importing `report_exposure` in the runner. Verify that
  interrupted publication cannot erase earlier exposure history.
- From 09, scope changes invalidate checkpoints. Test replacing full Explore with
  EDA-only Explore and population Describe with Training-only Describe. After
  publication, the current packet must contain no leftover files from the wider
  scope. A failed replacement must leave the prior generation intact.

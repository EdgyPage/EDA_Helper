# Keep Analyst notes attached to sections

Type: task
Status: claimed
Blocked by: 02

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q48

Keep one editable notes file per run. Collect headings from structured section identities across pages. Associate notes with the analytical section, including Target or graph identity where necessary. Preserve unmatched notes for recovery.

## Files

- `eda_helper/notes.py`
- `tests/toolbox/test_notes.py`

## Done when

Rename, reorder, paginate and temporarily omit a section. Restore it and confirm its note appears once. Test duplicate headings, escaping and repeated rebuilds. An Analyst note never becomes a Citation.

## Comments

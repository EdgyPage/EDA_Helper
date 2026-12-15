# Keep Analyst notes attached to sections

Type: task
Status: resolved
Blocked by: 02

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q48

Keep one editable notes file per run. Collect headings from structured section identities across pages. Associate notes with the analytical section, including Target or graph identity where necessary. Preserve unmatched notes for recovery.

## Files

- `eda_helper/notes.py`
- `tests/toolbox/test_notes.py`

## Done when

Rename, reorder, paginate and temporarily omit a section. Restore it and confirm its note appears once. Test duplicate headings, escaping and repeated rebuilds. An Analyst note never becomes a Citation.

## Answer

The page planner attaches each Analyst note once, at the first appearance of its
section. Stable keys distinguish Targets and graphs across pages. Omitted sections
keep their notes in the run's editable file until they return. The renderer escapes
note text and keeps it separate from Citations. The publisher will supply the page plan.

The standard check passed. The near check passed 5,464 cases and both remaining
checks passed after fixes. All 14 focused cases passed, including the scaling checks.

## Comments

- Tests. `test_notes_follow_sections_across_pages_and_reappear_once` and `test_graph_notes_keep_duplicate_entries_as_text_and_never_cite_them` exercise `notes.page_notes(path, pages)` with pages of `NoteSection` records and matching pages of Analyst note HTML. Both fail on the missing record.
- Implementation. Topic and section keys come from the registry. Target names use quoted text to preserve spaces and line breaks. Graph requests keep their run-wide Artifact id across placements. The first appearance owns the note or placeholder. Later appearances get empty slots.
- Moved the single renderer to `notes.note_html` and updated both callers in `eda_helper/report.py`. The Report still exposes `NOTES_FILE`. Moved notes to L3 in `tools/toolbox_registry.py` so it can use `page.escaped_text`. The publisher will supply the complete page plan.

- Near fix. Collected section ids one page at a time and wrapped the restoration test call. Both tree and Ruff checks and all 12 Notes tests passed.

- Review fix. Spec found no issues. Standards requested a verb for the file update, removal of unused display text and growth evidence. Renamed the writer to `attach_page_notes` and updated all callers. Display headings stay with the renderer. The record only carries stable identity, so duplicate or renamed headings cannot affect the lookup.
- Ran `.venv/Scripts/python -m pytest tests/toolbox/test_notes.py --full -n 0 -q -rP`. All 14 cases passed, as did Ruff. Rebuilding existing empty headings at 32 placements per page, doubling one section's placements from 2,048 to 4,096 took 1.61 times as long and peak Python allocations rose from 150,712 to 299,968 bytes. Doubling distinct sections from 2,048 to 4,096 at 4,096 placements took 1.62 times as long and peak allocations rose from 1,214,790 to 2,095,433 bytes. Each plan produced one slot per placement and one heading and placeholder per distinct section. These measurements cover fixed-length keys and empty notes only.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Showing an Analyst note in a Report | `notes.note_html` (08) |
| Attaching Analyst notes across Report pages | `notes.attach_page_notes` (08) |

# The best level across explore's Segments

Type: task
Status: open
Blocked by: 03, 06 (widened by the user, 2026-12-08)

## What to build

D48 in explore: each Target's Segments compared with the best Segment by
`best_level.py`, with spread and the four readings, adjusted by the Target's explanatory
model, in words with no causal clause ("ran 3.3 points above the best Segment's").

## Files

- eda_helper/segments_best_level.py (stubbed by 02, whose calls in `segments.py`, explore's
  Segments step and its Report section reach it)
- tests for each

## Implements

D48.

## Done when

- A planted best Segment is named; ties keep noise from being flagged.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


- 2026-12-09, maintainer: explore's Segments Report section now calls `segments.reading_lines_of` after each view's gaps chart (02's held-back call); the step side already gets the columns through `segment_table_of`. Fill your reading's `columns_of` and `report_lines_of` only.

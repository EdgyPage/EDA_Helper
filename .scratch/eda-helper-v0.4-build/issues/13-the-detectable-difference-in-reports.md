# The detectable difference in Reports

Type: task
Status: open
Blocked by: 03, 05

## What to build

D36 Q5 to Q7 wired through the Reports that make claims:

- every not-detected claim takes `not_detected_sentence`'s clauses;
- every Segment row carries its detectable difference beside its estimate, and a Segment past
  twice the every-row one, or past `smallest_difference`, is marked "few rows: could only
  detect ..."; never hidden;
- the Run plan shows each Target's detectable difference over every row and for its smallest
  Segment, from Training's spread;
- the two `FLOOR_ROWS` (and the two `FLOOR_UNITS`) fold into one constant each.

## Files

- eda_helper/run_plan.py
- eda_helper/segments_detectable.py (stubbed and called by 02)
- explore's grid and claims modules (from 01)
- eda_helper/report.py (if the shared claim table lives there)
- tests for each

## Implements

D36 Q5 to Q7.

## Done when

- The Example Report's not-detected claims carry the clause; a planted small Segment is marked.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


- 2026-12-09, maintainer: explore's Segments Report section now calls `segments.reading_lines_of` after each view's gaps chart (02's held-back call); the step side already gets the columns through `segment_table_of`. Fill your reading's `columns_of` and `report_lines_of` only.

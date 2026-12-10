# Time to event in explore's grid and Segments

Type: task
Status: open
Blocked by: 03, 07, 13, 18 (widened by the user, 2026-12-08)

## What to build

D39 Q18 and Q19 in explore, for a time-to-event Target:

- the grid's rows: Kaplan-Meier by level with the log-rank test for a category Predictor, a
  one-term Cox for a number Predictor, each with RMST's difference and the hazard ratio;
- the Segments and Confirmation read it; the views (curves, medians, shares at horizons) and
  the censoring sentence in the Report;
- the Target-kind dispatch 03 stubbed, filled.

## Files

- explore's grid and shared modules and their Report sections (from 01)
- eda_helper/segments_survival.py (stubbed and called by 02)
- tests for each

## Implements

D39 Q17 to Q19.

## Done when

- A synthetic churn run reads end to end, with censoring stated and the curves drawn.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


- 2026-12-09, maintainer: explore's Segments Report section now calls `segments.reading_lines_of` after each view's gaps chart (02's held-back call); the step side already gets the columns through `segment_table_of`. Fill your reading's `columns_of` and `report_lines_of` only.

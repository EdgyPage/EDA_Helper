# 16: Segments side by side in the Report

Type: task
Status: open
Blocked by: 11, 15

## What to build

[D22](../decisions.md#d22---the-report-compares-segments-provisional), as a main finding: "Stores 1 to 6: back orders. Stores 7 to 12: order volume."

- For each Segment: its top Predictors, their takeoff points and breaks, its rows, its model's number and full name, and its scores beside the all-rows model's.
- Every route, those not taken included, with why. Which rows had no Segment of their own.
- A difference between Segments is claimed only where it was tested. Two lists that merely look different aren't a finding.
- With `routing: "off"` the page isn't there, and the Report says that Segments weren't looked for.

## Files

`report_explore_models.py`, `report_explore_leaderboards.py`, `report_explore_opening.py`, `report_explore_segments.py`, `charts_findings.py`, tests, the
guide, `CHANGES.md`.

## Done when

- Tests: no split, a flat one, a nested one, and 300 categories, which must stay readable.
- The beginner reader has read it.

## Comments

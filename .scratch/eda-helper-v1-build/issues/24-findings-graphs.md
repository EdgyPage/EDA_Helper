# Graphs of findings

Type: task
Status: open
Blocked by: 08

## What to build

`eda_helper/charts_findings.py`: SVG drawn in Python, each kind with its CSS piece, accessible
name and data for its Data packet file, as ticket 23's are:

- dots with intervals (Segment gaps sorted by the 90th-percentile gap; effects side by side
  per graph; effect sizes), never bars;
- the spread of a model's errors (median and 90th percentile), never one averaged score;
- calibration curves for classifiers;
- control charts with their limits and rule-1 points;
- the Periods' timeline strip, and the week-by-week distance heatmap;
- the Causal graph drawn in the Dashboard's layout (Nodes left to right in time order), each
  Node carrying its findings, using `page.py`'s graph CSS;
- the effects chart in business units (the coefficient chart's units question v1-18 left to the
  build).

## Files

- `eda_helper/charts_findings.py`
- `tests/toolbox/test_charts_findings.py`

## Implements

v1-25 Q76 (gaps as dots with intervals, sorted by the 90th-percentile gap, never bars, never a
mean alone); the v1 map's "No washing out by the mean"; v1-17 Accept B (calibration curves),
Q86 (control charts); v1-20 Q67 (timeline strip, distance heatmap); v1-19 Q60 (the Report draws
the same layout with each Node's findings); v1-21 Q68 (each Node's effect under each graph side
by side); v1-18 build note (effects in business units for the coefficient chart).

## Done when

- Tests hold for each kind: interval ends drawn where the data puts them (lie factor within
  0.95-1.05 on positions); no bar marks in the dots kinds; the graph layout keeps time order left
  to right; text escaped; no `style=`; colours only from tokens.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Captions and accessible names
  are what a user sees: the beginner reader reads them.

## Comments

- **From build 28 (Segments, `b70409c`):** a Segment table's dots are `<measure>`, `<measure>_low`, `<measure>_high`, in the table's order, with the overall row as the reference line.

- **From build 23 (distribution graphs, `2aa8d98`):** the shared `FRAME_CSS` lives in `charts_distributions.py`; import it from there (this ticket may not edit `page.py`). Follow 23's `Chart` shape.

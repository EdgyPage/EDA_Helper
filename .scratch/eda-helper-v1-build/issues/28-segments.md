# Segments

Type: task
Status: open
Blocked by: 10, 11

## What to build

`eda_helper/segments.py`:

- **Naive Segments:** each Grouping column × time, every group shown with its rows, Units and
  periods;
- **Supervised Segments**, always built: a shallow tree on the Validation part's errors, plus an
  exhaustive scan of single columns and pairs in pandas;
- **Clusters on the Predictors**, as description only, never to find failures;
- **A Segment's error measures**, the one function for them: rows and Units, median absolute
  error, 90th-percentile error, the share missing by more than the overall 90th percentile,
  signed median residual as bias, skill against the Segment's own median; for a yes/no Target,
  AUC and calibration; each with an interval resampling whole Units; never a mean alone;
- ranked only where the Segment has at least 100 Validation rows and 5 Units; smaller ones use
  the overall model, and say so; Benjamini–Hochberg across Segments; a winner's-curse caution on
  the worst-looking one;
- the best model per rankable Segment and overall, chosen on the Validation part.

## Files

- `eda_helper/segments.py`
- `tests/toolbox/test_segments.py`
- `docs/guide/` entries for the tree-on-errors scan and the error measures (the Leads Idea is
  ticket 25's)

## Implements

v1-24 (honest scoring; metrics that don't wash out; naive, tree-on-errors and scan; clusters as
description; BH and Unit-resampled intervals; winner's curse); v1-25 Q74 (kinds), Q75 (best per
Segment and overall; floors), Q76 (one row per Segment, intervals resampling Units); v1-26
(floors of 100 rows and 5 Units); v1-31 Q126 (Grouping column).

## Done when

- Tests hold, on synthetic data with a planted poorly-predicted site: the scan and the tree find
  it on the Validation part; measures match hand-computed values; a Segment under the floors is
  not ranked; clusters are never used to rank failures.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries are what a
  user sees: the beginner reader reads them.

# Capability and Pareto charts

Type: task
Status: open
Blocked by: 02, 04

## What to build

The fixed charts of D35, in `charts_quality.py`:

- capability: the histogram with the spec limits, the target and the fitted shape;
- the Pareto: levels by count or by a weight's sum, largest first, up to 20 bars with "Other"
  always last, a cumulative-share line; each bar's share and its interval in the table, not on
  the chart;
- each through the chart contract and the shared palette.

## Files

- eda_helper/charts_quality.py
- tests/toolbox/test_charts_quality.py (new)
- (the contract test finds this module by itself: 02)

## Implements

D35 Q4.

## Done when

- Both charts pass the chart contract; the Pareto keeps "Other" last.
- The Definition of done; nothing that ships names a planning record.

## Comments


# Experiment charts

Type: task
Status: open
Blocked by: 15 (widened by the user, 2026-12-08)

## What to build

D37 Q10's graphs, in `charts_experiment.py`: the main effects plot, the interaction plot,
a Pareto of standardized effects, the half-normal plot with Lenth's PSE for an unreplicated
design, and the residuals' Q-Q and against-fitted plots.

## Files

- eda_helper/charts_experiment.py
- tests/toolbox/test_charts_experiment.py (new)
- (the contract test finds this module by itself: 02)

## Implements

D37 Q10, Q11.

## Done when

- Each chart passes the chart contract.
- The Definition of done; nothing that ships names a planning record.

## Comments


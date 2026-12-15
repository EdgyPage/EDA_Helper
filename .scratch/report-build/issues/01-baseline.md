# Capture Report behavior and cost before replacement

Type: task
Status: claimed
Blocked by: -

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q51–55, 59

Build a reusable inventory from saved synthetic runs of all seven Workflows. Record claims, warnings, evidence identities, notes, graphs, methods and model counts independently of HTML layout. Isolate graph, rendering and verification costs from data creation and fits.

## Files

- `tests/toolbox/test_report.py`
- `tests/toolbox/scaling.py`
- existing Workflow walk fixtures

## Done when

Compare two identical rebuilds and detect a planted missing claim and dangling citation. Record workload dimensions, operation counts, peak allocations and measured ratios with their range. Keep volatile timings out of assertions.

## Comments

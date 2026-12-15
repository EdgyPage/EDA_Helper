# Build reusable analytical sections

Type: task
Status: claimed
Blocked by: 06, 07

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q5, 8, 10, 14, 29, 32, 35, 38, 42–43

Provide common rendering for EDA, Data quality, Data stability, Process performance and repeated statistical sections. Share layout and meaning across Workflows while retaining Workflow-specific evidence. Distinguish observed collinearity from pruning, drift from control charts and declared hypotheses from held-out checks.

## Files

- `eda_helper/report_shared_topics.py` (new)
- `tests/toolbox/test_report_shared_topics.py` (new)

## Done when

Render the same evidence in two Workflow contexts. Show shared results once, label the population, show derived origins and carry diagnostics warnings beside affected claims. Test absent evidence and a capability result with no control chart.

## Comments

# Publish Effects with assumptions beside scenarios

Type: task
Status: claimed
Blocked by: 10, 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q36–38

Separate Causal structure, Graph evaluation, Effect estimation, Robustness and sensitivity, What-if analysis and Confirmation. Retain graph versions, adjustment assumptions and uncertainty. Remove superseded assembly.

## Files

- `eda_helper/report_effects.py`
- `tests/toolbox/test_report_effects.py`

## Done when

Exercise competing graphs, a contradicted assumption and a requested scenario. Verify that passing graph checks never proves causation, intervals follow their estimates and absent scenarios are explained.

## Comments

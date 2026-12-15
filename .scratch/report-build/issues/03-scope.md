# Separate analysis choices from Topic selection

Type: task
Status: claimed
Blocked by: -

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q5–9, 12, 23, 51, 56, 58, 61–62

Define validated settings for full Explore or EDA alone, Training or explicit whole-population Describe, optional preparation comparison, Topic selection and configurable page and working-memory budgets. Keep export selection independent. Document the contract for downstream tickets.

## Files

- `eda_helper/run_file.py`
- `eda_helper/rules.json`
- `tests/toolbox/test_run_file.py`

## Done when

Absent settings choose full Explore, Training Describe, all applicable Topics and 5/10 MiB page thresholds. Test invalid combinations, unknown Topics and budget boundaries. A presentation-only edit leaves analytical inputs identical.

## Comments

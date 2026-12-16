# Expose research and reporting choices in the Dashboard

Type: task
Status: claimed
Blocked by: 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q6, 12, 23, 51, 56, 58, 61–62

Expose scope, population, comparison, Topic and budget choices through the same validated configuration as the Run file. Explain implications before a researcher chooses wider access. Generate the Dashboard from its source.

## Files

- `eda_helper/dashboard.py`
- `eda_helper/dashboard.html`
- Dashboard and Run file parity tests

## Done when

Round-trip defaults and explicit settings offline. Invalid choices are refused consistently. Omitting a Topic cannot disable computation. Verify changes survive saving and reopening.

## Comments

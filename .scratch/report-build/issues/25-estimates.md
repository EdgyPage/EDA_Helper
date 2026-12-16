# Measure and estimate Report costs separately

Type: task
Status: claimed
Blocked by: 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q54–55, 59–60

Record applicable and generated Topics, pages, unique and reused Artifacts, HTML totals, largest page, packet bytes and generation costs. Distinguish analysis, graphs, assembly and verification in estimates. Supply named baseline, workload, measured range and uncertainty where available.

## Files

- `eda_helper/run_summary.py`
- `eda_helper/runtime_growth.py`
- `eda_helper/run_plan.py`
- corresponding tests

## Done when

Check known weighted totals, concurrent overlap, restricted and incremental rebuilds, missing history and mismatched workloads. No invented ratio or unsupported total. Show theoretical costs separately. Keep generation measurements consistent with published files.

## Comments

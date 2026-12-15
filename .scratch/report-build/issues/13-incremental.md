# Bound rendering work and invalidate affected pages

Type: task
Status: open
Blocked by: 06, 07, 08

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q47–48, 51–54

Track page inputs including evidence, presentation settings, notes, templates and outgoing links. Rebuild changed pages and dependents. Bound working batches by measured width and available memory. Start sequentially and allow concurrency only where the combined footprint fits and measured benefit supports it.

## Files

- `eda_helper/report_build.py` (new)
- `tests/toolbox/test_report_build.py` (new)

## Done when

Compare incremental and fresh outputs after a note edit, changed evidence, pagination, removed Topic and missing cache. Count render and analytical calls. Test tight and ample memory, deterministic order and bounded active work.

## Comments

# Export selected Topics with verifiable evidence

Type: task
Status: claimed
Blocked by: 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q19–22, 60–64

Provide selective offline sharing using the dependency index. Rebuild the selected overview, links, notes and library for the included material. Preserve material warnings and disclose exclusions. Inspect whole shared files for unrelated evidence before inclusion.

## Files

- `eda_helper/report_share.py` (new)
- `tests/toolbox/test_report_share.py` (new)

## Done when

Move a partial export away from the Study. Verify indirect inputs, local links and citations, no unrelated notes or model files and one copy per shared Artifact. Refuse unverifiable exports and explain missing dependencies. No analytical calls.

## Comments

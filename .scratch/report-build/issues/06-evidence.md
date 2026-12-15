# Resolve citations and evidence dependencies

Type: task
Status: claimed
Blocked by: 02

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q19–21, 46, 53, 64

Build one index linking claims, section IDs, Artifacts, chart data, methods, Lineage and indirect dependencies. Resolve relative destinations from each page and compute the evidence closure for selected roots. Store each underlying Artifact once.

## Files

- `eda_helper/artifacts.py`
- `eda_helper/report_evidence.py` (new)
- `tests/toolbox/test_report_evidence.py` (new)

## Done when

A diamond of shared dependencies yields one copy. Test moved pages, missing required evidence, cycles, external and escaping paths, duplicate labels and independent runs. A broken required link prevents publication.

## Comments

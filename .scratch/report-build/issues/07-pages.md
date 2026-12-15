# Render standalone pages and paginate by section

Type: task
Status: claimed
Blocked by: 01, 02, 03

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q17–21, 23, 52–53, 56–57

Use the shared Article layout. Embed essential context, warnings, previews, methods and styles for offline reading. Size final UTF-8 pages including navigation. Summarize and link detail first, then paginate between coherent sections. Keep stable destinations across page breaks.

## Files

- `eda_helper/page.py`
- `eda_helper/report_pages.py` (new)
- `tests/toolbox/test_report_pages.py` (new)

## Done when

Exercise exact thresholds and one byte above with multibyte labels, a single oversized finding and 100 candidates. Identify indivisible exceptions, warn above 10 MiB by default and preserve every result. Opening a page alone keeps essential content readable.

## Comments

# Render standalone pages and paginate by section

Type: task
Status: resolved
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

- Standard check fix. Extracted duplicate section key validation into `_check_section_keys` to shorten `render_topic`. The tree rule and all 11 page tests passed. Ruff passed on both modules and the test file with `--no-cache`.

- Spec review. Each TopicPage exposes its ordered section_keys. The evidence index test resolves candidate-1 to its finding on model_selection.html at 2 MiB and model_selection-2.html at 1 MiB.
- Standards review. Annotated the test functions and helper, used explicit style selection and f-strings, and checked that a numeric table adds CSS once at exactly 1 MiB and a single extra byte moves the second section.
- Performance review. Run `.venv/Scripts/python -m pytest tests/toolbox/test_report_pages.py --full -n 0 -rP`. With synthetic inputs built before timing, each section has a preview and 24,000 padding characters. The preferred size is 1 MiB. Doubling 200 sections (5 pages) to 400 (10 pages) took 1.88 times as long. Traced peak bytes rose from 8,421,155 to 13,680,676. With returned pages still held, retained bytes rose from 4,870,558 to 9,741,665. Peak above retained rose from 3,550,597 to 3,939,011 bytes. This difference estimates temporary space for these page sizes and excludes input construction. The test checks all keys in order.

- Verification. The initial parallel pytest run measured the 1.88 time ratio above. The single-process command above passed all 11 checks with a 2.16 time ratio (bound 2.5) and identical memory counts. Ruff passed on both modules and the test file.

### Rows for the one-function table

| Task | The one function |
| --- | --- |
| Conditional CSS for numeric tables when sizing and writing a page | `page.extra_styles` (07) |

### Earlier phases

- [Beginner reader](../reports/07-beginner-reader.md). Split pages show their number in the measured navigation. Duplicate sections name the key and Topic and direct the reader to the maintainer without editing the Run file.
- Added explicit imports for report_pages and report_exposure in tests/toolbox/test_public_names.py and wrapped the pages layer in tools/toolbox_registry.py to satisfy the near checks.

- Implementation. `render_topic` repeats trusted context HTML and keeps essential evidence in each Section body. Callers supply stable keys and local detail links. Each compact section is measured once with its contents link. Navigation and conditional table styles count toward the limit. Optional detail returns only when the whole Topic fits. The page and registry tests passed (54 checks, including 100 candidates and exact UTF-8 limits).
- Registered `report_pages` in the Toolbox file list and pages layer in `tools/toolbox_registry.py`.

- Tests phase. `test_report_pages.py` exercises `report_pages.render_topic` with synthetic `Section` records, checking standalone HTML and links for 100 candidates, detail links before pagination, stable anchors, UTF-8 byte boundaries, oversized section identities and page warnings.

## Answer

`render_topic` repeats context and navigation on each standalone Article. It links
optional detail before splitting at section boundaries. Each page records its
section keys so the evidence index can locate findings after a size change.
An indivisible section stays intact even above the preferred 5 MiB. The default
warning applies when the finished HTML exceeds 10 MiB.

All 11 page checks passed, including the multibyte boundaries, 100 candidates
and the growth check. Scaling passed. The failing near and standard checks
passed on focused reruns after the fixes recorded above.

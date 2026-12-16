# Assemble the Evidence library and Model cards

Type: task
Status: resolved
Blocked by: 06, 07

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q20, 28, 53, 64

Provide shared destinations for the Test ledger, methods, Lineage, inputs, Model cards and Run summary. Link from the relevant Topics and retain local interpretive context. Index all tests, including undisplayed results in the full Report.

## Files

- `eda_helper/report_library.py` (new)
- `eda_helper/report_explore_cards.py`
- `tests/toolbox/test_report_library.py` (new)

## Done when

Cross-check ledger counts, methods and card identities against saved evidence. Navigate from model selection and evaluation to one card. Test repeated names across Targets, empty sections and paginated ledgers.

## Comments

- Spec review for 15. Pass the Topics' required Evidence keys as
  `guide_keys=("guide-hedges-g",)` before pagination. This replaces `linked_html`.
  The regression test failed on the missing argument and now follows the Topic-only
  key through the index to its single entry on the last page.
- Standards review. In `report.py`, the Methods renderer takes names directly,
  eliminating HTML concatenation. The ledger assigns every row its anchor once.
  The library slices these anchors by page, formats displayed row numbers with
  `number_text` and checks explicitly for missing drop counts.
- Updated `tests/toolbox/test_report.py` to expect the anonymous row's ID while
  checking one-sided test directions. Ruff passed and 105 checks passed with
  `--full -n 0` on both Report test files and the tree rules check.

- The [beginner reader](../reports/11-beginner-reader.md) wanted to know whether
  Lineage traced rows or columns. The heading now says “Where each column came from.”
- Ticket 15 can pass `warning_page_mib` as well as `preferred_page_mib`. The library
  renders again when a destination moves, so the page renderer measures complete
  UTF-8 links. A test reproduced the single-page overflow by one byte before this
  fix and checks the configured warning for a row that cannot split.
- Replaced three nested comprehensions with loops. Ruff and all seven checks
  passed with `.venv/Scripts/python -m pytest tests/toolbox/test_report_library.py
  tests/repo/test_standard.py::test_the_tree_rules_hold --full -n 0 -q -p no:cacheprovider -rP`.
  Across five paired runs at 1 MiB with fixed-width synthetic notes, doubling
  1,024 saved results to 2,048 took 1.29 to 1.95 times as long. Traced peak grew
  from 5,322,650 to 6,529,933 bytes. Inputs and links were prepared before
  measurement. Each result produced one row and one ordered anchor. These
  measurements cover only this range and note width.

- Tests phase for 15. Call `report_library.library_pages(inputs, links, method_entries=...,
  preferred_page_mib=...)` with StepInputs and ReportLinks. Return a pair of lists,
  TopicPages rendered from Sections and Evidence entries for the publisher to combine
  with packet entries. Resolve `lineage`, `inputs`, `run-summary`, `methods`, one-based
  `ledger-1` and following rows in saved order, and `card:<artifact id>` through
  EvidenceIndex.href from each Topic. A card requires its packet Artifact. Use the saved
  Target type in design where available. Preserve local links after page breaks.
- Focused pytest on `tests/toolbox/test_report_library.py -n 0 -q -p no:cacheprovider`
  stopped at collection because `eda_helper.report_library` is missing. The tests use
  saved synthetic step results and packet files without fitting models. Pagination uses
  100 distinct undisplayed rows with 12,000 padding characters each at 1 MiB.
- Implementation for 15. Pass the Workflow's complete `lineage`, extra `rows_dropped`
  and Topic guide links as `linked_html`. Without overrides the library uses the
  steps' Lineage entries and the guide links in the library itself. Each ledger
  batch starts with at most 256 rows and shrinks to fit half the preferred size
  where possible. A single long row stays intact. The index uses the finished
  pages to resolve guide, column, card and row anchors and their dependencies.
  Cards use the saved design or the Target profile. With neither, the baseline
  makes no claim about which statistic it predicts.
- Registered the new Workflow Report module in `tools/toolbox_registry.py`.
- Added its explicit import in `tests/toolbox/test_public_names.py`.
- Focused pytest passed all 207 cases across `test_report_library.py`,
  `test_public_names.py` and `test_toolbox_registry.py` with `-n 0 -p no:cacheprovider`.
  Ruff passed on the library, cards, registry and public names files.

### Rows for the one-function table

| Task | The one function |
| --- | --- |
| Assemble and index the Evidence library from saved results | `report_library.library_pages` (11) |
| Describe the baseline prediction from the saved Target type | `report_explore_cards._baseline_prediction` (11) |

## Answer

`library_pages` builds the Test ledger, methods, column Lineage, inputs, Model
cards and Run summary from saved evidence. Each saved test has a numbered
destination, including tests omitted from Topic previews. Model selection and
evaluation can cite the same card by packet Artifact ID even when two Targets
share a model name. Ticket 15 can combine the returned index entries with the
Data packet entries and supply Topic guide keys before pagination.

The standard suite and focused growth check passed. The near run passed 5,472
tests and the remaining test passed on rerun after the fix.

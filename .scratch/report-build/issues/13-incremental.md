# Bound rendering work and invalidate affected pages

Type: task
Status: resolved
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

- The user's clarification on 03 takes precedence over automatic concurrency.
  Render sequentially by default, including on a multicore machine. Support a
  single-core environment without worker creation. Any concurrent rendering must
  be explicitly enabled, tested for parity and bounded across all active pages.
  Exercise the default with worker creation disabled and ample available memory.
- Tests phase. Publisher 15 supplies ordered `PageJob(filename, inputs, links,
  estimated_bytes, render)` records by keyword. Inputs are ordered strings covering
  saved evidence, notes, template and presentation. Links are resolved hrefs.
  Each callback returns HTML. `build_batches(jobs, previous=..., available_bytes=...,
  memory_share=...)` yields batches in order. Use the Run file default share.
  Each result has filename, fingerprint and html (None means reuse). Pass only
  available previous filenames mapped to fingerprints. Changes propagate to
  referring pages, including forward references. The publisher owns file reuse,
  removal and publication. A single page wider than budget should travel alone.
- Focused pytest with `tests/toolbox/test_report_build.py -n 0 --full -q` stopped
  at the missing report_build module on c338111. The scaling check consumes 32
  and 64 pages of 256 KiB under a 512 KiB batch budget. Thread creation is
  disabled in the order test. The offline policy forbids process pools.
  The analytical count covers synthetic saved inputs. Runner coverage belongs to 15.
- Implementation. Each file has a SHA-256 fingerprint of its ordered, length-prefixed
  inputs and hrefs. A reverse link index propagates changes and missing files once
  per affected page, even through cycles. The plan and index grow with pages and
  links. Rendering follows plan order on the calling thread. Release each batch
  before requesting the next. The Run file share bounds estimated bytes per batch
  except for a single oversized page. Ticket 15 supplies estimates and available
  memory, reuses files and publishes only the current plan.
- Registered report_build in tools/toolbox_registry.py and imported it explicitly in
  tests/toolbox/test_public_names.py for the module check.
- Ran `.venv/Scripts/python -m pytest tests/toolbox/test_report_build.py tests/toolbox/test_public_names.py tests/repo/test_toolbox_registry.py -n 0 --full -rP -p no:cacheprovider`.
  All 207 passed including scaling. Ruff passed on the four changed Python files.
  A separate tracemalloc run with plans built before tracing and each batch released
  after checking its two pages measured 532,450 and 536,394 peak bytes at 32 and 64
  pages respectively (256 KiB ASCII each, 512 KiB budget, empty cache, no links).
  A manual three-page cycle across folders rebuilt all three after one input edit
  and reused a fourth unrelated page. An unchanged plan reused all four.

- Standards review fix. The scaling consumer now releases each batch before
  requesting the next. It checked 16 and 32 batches of two 256 KiB pages each
  under the 512 KiB budget above. Recording the scaling helper's tracemalloc
  peaks for the same 32 and 64 page workloads gave 532,374 and 536,030 bytes,
  down from 1,057,356 and 1,060,588 when the consumer retained the prior batch.
  The order test checks the same filenames and HTML across two-page and
  four-page batches and confirms no render calls ahead of the current batch.
  All four focused tests passed with `--full -n 0`. Ruff passed on all four
  changed Python files. Spec review had no findings.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Rebuilding affected Report pages in memory-bounded batches | `report_build.build_batches` (13) |

## Answer

`build_batches` renders changed or missing pages and their direct and indirect
referrers in plan order. Unchanged pages carry a reuse marker for publisher 15.
Rendering stays sequential. The memory share limits estimated bytes per batch,
with a page that exceeds the budget rendered alone.

Near passed 4,416 tests and standard passed. The focused growth check measured
532,374 to 536,030 peak bytes as the plan grew from 32 to 64 synthetic pages
under a 512 KiB batch budget. The review fixes and workload are recorded above.
This internal change has no reader-facing output.

# The test inventory

Type: task
Status: resolved
Blocked by: -

## Question

What does each test file cost and hold? A script (kept, deterministic) writes one table: each
file's seconds and the walks it reads, its test count, the module and promise it holds, and the
files that check the same thing (the same run read for the same claim, the same function with
the same inputs). The table is the evidence the growth rule and the removal list are decided
from; nothing is removed here.

## Answer

Done 2026-12-13. The script is [inventory.py](../inventory.py), and its table is
[inventory.md](../inventory.md): `.venv/Scripts/python .scratch/testing/inventory.py`, which
collects (runs no test) and writes the same bytes from the same tree and `tests/file_seconds.json`.
It reuses `tools/ci_shards.py`'s measured seconds and its `walks_read`, so it reads walks the
same way CI's shards do.

Facts the later tickets decide from:

- **163 test files, 8,868 collected tests** (`--full`), 8,478 s of their own on CI's slowest
  job, plus the walks.
- **The full-size walks buy few tests.** The searched walk (1,150 s wait) is read by 1 test;
  `explored-example-99` (627 s) by 2; `narrowed-example` (384 s) by 5; `report-fills-models`
  (334 s) by 6; `filled-models` and `planted-models` (520 s) by 14. All the full-size explore
  walks together serve 43 tests. The small example's walks (160 s) serve 205: the shape the
  growth rule asks for already exists, at the small size.
- **The largest files without walks:** `test_end_to_end` (1,082 s, 58 tests), `test_readme`
  (711 s), `test_memory_budget` (659 s, now nightly), `test_comparing` (494 s),
  `test_report_periods` (366 s), `test_suite_models` (359 s).
- **Same body, 15 groups**, mostly one contract copied per module: the chart contract and
  palette per chart module, the honesty and chart-contract checks per Workflow's Report, "each
  method has a guide entry", "names no planning record" per Copilot file. These are candidates to
  parametrize over one list, not to remove. A few look like true duplicates (the dashboard's
  committed-page and page-rules tests in two files, two `test_text.py` tests).
- **Same calls, 17 groups**: mostly `test_run_file.py`'s validation tests, which share the call
  and assert while their Run files differ. The heuristic is weak there; read them as noise unless
  ticket 08 confirms one.
- **Same claim, 1 group** in `test_steps_describe.py`.

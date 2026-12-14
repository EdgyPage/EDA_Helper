# tools/run_tests.py: three levels, the shard planner, and the test map retired

Type: task
Status: open
Blocked by: 01

## What to build

From [T06](../../testing/issues/06-the-test-architecture.md), with
[research 03](../../testing/issues/03-plugins-and-selection-against-custom-code.md).

One script, deterministic, with an entry for each use:

- `near`: the test files the import graph reaches from the changed Toolbox and test modules
  (`git diff` against a base, and untracked files), the registry's tests for changed non-Python
  files, and the cheap repo checks; no walk.
- `standard`: everything but the full-size walks' readers, `test_end_to_end`, `test_readme`, the
  scaling tests and the memory test. The small-example walks stay in.
- `full`: everything a push's CI runs.
- `plan` and `measure`: `tools/ci_shards.py`'s shard planner and log reader, moved here, reading
  each file's walks from the registry instead of tracing them. An unmeasured file counts as the
  median; the repo test demanding a measurement before a commit goes.
- A repo test plans the shards at `dev.yml`'s count and fails when the slowest job's estimate
  passes 15 minutes, saying to raise the count.

`tools/test_map.py`, `.test-map/` and `tests/repo/test_test_map.py` go; `tools/ci_shards.py` and
`tests/repo/test_ci_shards.py` fold into `run_tests.py` and its test. `tests/conftest.py`'s
`--shard I/K` keeps its interface (03 owns CI) and reads the planner here.

## Files

- `tools/run_tests.py` (new), `tests/repo/test_run_tests.py` (new)
- `tools/ci_shards.py`, `tools/test_map.py`, `tests/repo/test_ci_shards.py`,
  `tests/repo/test_test_map.py` (removed)
- `tests/conftest.py`, `tests/file_seconds.json`
- `.gitignore`: `.test-map/` dropped

## Done when

- Each level runs, and `near` picks, for a replay of three 0.4 build merges, at least the files
  research 03's import graph picked.
- `plan` gives the same shards as `ci_shards.py plan` did for the same seconds and walks, or the
  difference is explained in the Answer.
- The 15-minute guard fails on a plan that passes it, with a test.
- No file names `test_map.py` or `ci_shards.py` but the change notes of this ticket.
- The `code-review` skill has run with this ticket as its spec.

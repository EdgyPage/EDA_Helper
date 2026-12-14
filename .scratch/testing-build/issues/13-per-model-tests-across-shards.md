# Per-model tests across shards

Type: task
Status: open
Blocked by: 02, 09

## What to build

The user, 2026-12-13: "If the ci builds out every model, splitting along the model fits is a
natural fit", then "Add the tickets". The growth rule ([T06](../../testing/issues/06-the-test-architecture.md),
the testing map's Notes) gives a new model tests against a small shared fixture; here those
tests become one case per Model library row and are dealt across shards by test id, so each
model added spreads one case's time over the shards instead of lengthening one file.

- **Per-model tests parametrized over `eda_helper.suite_models.MODELS`** (the Toolbox's own list
  of rows; no copy in the test registry): the tests in `test_suite_models.py` and
  `test_suite_models_more.py` that fit or check one row at a time, on a small shared fixture
  running the same fit code. A test already parametrized over a subset (`QUANTILE_ROWS`,
  `OUT_GRAPHICAL_MODELS`) keeps its subset.
- **A mark, `per_model`**, registered in `tests/conftest.py`, names the tests the planner deals by
  test id; every other test still goes to a shard with its whole file.
- **`run_tests.py plan` and `measure`** read per-test seconds for marked tests from the logs'
  `--durations=0` lines, and deal their cases slowest first to the shard whose estimate is least;
  `--shard I/K` keeps a marked test's cases by test id.
- No assertion is weakened; a test whose check reads across rows (a ranking, a table of every
  row) stays whole.

## Files

- `tests/toolbox/test_suite_models.py`, `tests/toolbox/test_suite_models_more.py`
- `tools/run_tests.py`, `tests/repo/test_run_tests.py`
- `tests/conftest.py`
- `tests/file_seconds.json`: per-test seconds for the marked tests

## Done when

- Every fittable row has its per-model cases, and a row added to `MODELS` gets them with no test
  edit, shown by a test.
- `plan` deals the marked cases across shards; the shard estimates before and after in the Answer.
- The collected count changes only by the new per-row cases, listed in the Answer.
- The `code-review` skill has run with this ticket as its spec.

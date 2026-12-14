# Per-model tests across shards

Type: task
Status: resolved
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

## Answer

- **The per-model cases** (all marked `per_model`, over the Toolbox's `suite_models.MODELS`, 32
  rows; 24 of them fittable, every row not out reading a Target type other than time-to-event):
  in `test_suite_models.py`, 32 cases each of `test_every_row_has_a_function_pair_target_types_a_tier_and_a_guide_entry`,
  `test_each_row_names_its_family`, `test_each_row_holds_its_vetted_settings_with_default_and_range`,
  `test_each_row_says_what_it_is_for_in_one_line`, `test_each_row_has_a_stated_cost_under_its_own_name`
  and `test_only_an_out_row_states_why_it_is_out_and_its_refusal_says_so` (each one test before),
  and 24 of the new `test_each_fittable_row_fits_and_predicts_each_target_type_it_reads`; in
  `test_suite_models_more.py`, 32 of `test_each_row_has_its_functions_a_guide_entry_and_an_alternative`,
  split out of the tier test (`test_every_tier_holds_its_rows`, still one test).
- **Collected count**: `test_suite_models.py` 145 to 355 (6 x 31 more, plus 24), and
  `test_suite_models_more.py` 60 to 92 (plus 32): 205 to 447, the 242 new per-row cases and
  nothing else.
- **`plan 4` estimates** (local `file_seconds.json`, not CI's): 21.1/19.5/15.0/15.0 min before,
  21.1/19.5/14.7/14.7 after; shard 1 was over 15 at the base already, by files no case touches.

## Comments

- Tests phase: in `tests/toolbox/test_suite_models.py`, the per-row loops (function pair, family, settings, purpose, cost, out reason) became `per_model` cases parametrized over `ROW_NAMES` from `suite_models.MODELS`, plus a new `test_each_fittable_row_fits_and_predicts_each_target_type_it_reads` over `FITTABLE` (every row not out reading a non-time-to-event type) on `shared_rows` (the planted rows, a number Target above zero, a baseline graph regression); in `test_suite_models_more.py` the tier test's per-row loop became `test_each_row_has_its_functions_a_guide_entry_and_an_alternative`. `tests/repo/test_run_tests.py` pins the seams: `conftest.pytest_configure` registers `per_model`; a row added to `MODELS` gets the per-model cases of the row it copies (modules loaded afresh); `run_tests.Measured(tests=...)`, `seconds_in(..., marked=frozenset({"file::test"}))`, `measure` writing a `"tests"` key, `timed_groups(times, walks, cases)` (each case its own group, an unmeasured one the median case), `plan_of` dealing cases, `conftest.keep_one_shard` keeping marked items by test id, and `plan 2` listing `test_suite_models.py::` cases on both shards. Until conftest registers the mark, `--strict-markers` stops both suite-model files at collection.
- Implement phase: `tests/conftest.py` registers `per_model`; `keep_one_shard` deals marked items by test id and `ShardScheduling._split_scope` makes each marked case its own xdist work unit, so a shard's cases spread over its workers as the plan assumes. `tools/run_tests.py`: `PER_MODEL`, `per_model_tests()` (the marked tests found by AST, so `measure` and the controller-side scheduler need no collection), `test_of`, `Measured.tests`, `seconds_in`/`measured_from` with `marked` (a case no log reached kept while its test is marked), `timed_groups(..., cases)` and `repo_plan(..., cases)`. Choice left open: `plan` deals the cases `file_seconds.json` times (a job collects its cases only when it runs; no subprocess, which would need an offline `ALLOWED` entry), and prints each shard's case count. `tests/file_seconds.json` measured locally (`--full --durations=0 -n 4` of the two suite-model files): their own seconds fell 359.2 to 211.0 and 27.1 to 20.1 (local, not CI), 14 cases timed (the rest under pytest's 0.005 s line, so counted the median case). `plan 4` before/after: 21.1/19.5/15.0/15.0 min to 21.1/19.5/14.7/14.7 (shard 1 over 15 already at the base).
- Fix phase: `tools/run_tests.py`'s `per_model_tests()` comprehension (two `for`s) became a loop, for the standards' dense-comprehension rule; `tests/repo/test_run_tests.py`'s fresh load of the per-model modules no longer uses `importlib.util`'s file loader (a dynamic-code finding of the offline policy): `fresh_per_model_modules` drops them from `sys.modules` with monkeypatch and imports them by name, with the same assertions; `LEFT_FOR_THEIR_TICKETS` dropped `.claude/workflows/phased-build.js`, which 4db8e72 cleared of the retired names.
- Review fixes: `run_tests.is_case` now names the file-or-case test `plan_lines` and `keep_one_shard` made by `"::"` (standards 2, 3); `fresh_per_model_modules` returns its dict directly, and the median-case test has a shorter name (5, 8); the Answer above gives the new cases, the collected count and the estimates (spec a).
- Declined, standards 1: the rows come from the Toolbox's `MODELS` in each file, the one source the ticket asks for; the repo test states the fittable rule on its own on purpose, as the expectation the parametrization is checked against, and one test module importing another's list would tie them.
- Declined, standards 2 (a `Group.kind` field) and 3: one `is_case` reads the id's form; the `test_of(case) in marked` checks are the one rule (a case is a marked test's), not a switch repeated.
- Declined, standards 4: `Measured.tests` defaults so the walk-only callers and tests stay as they were; `file_seconds.json` is the repo's own and always holds `"tests"`, so no older file reaches `read_measured`.
- Declined, standards 5 (a loop): importing by a name not written out is `importlib.import_module`, a dynamic-code finding of the offline policy; the two imports are written out.
- Declined, standards 6: the defaults have callers, the earlier tests of `timed_groups`, `repo_plan` and `seconds_in`, which deal no cases.
- Declined, standards 7: the fake `Item` holds only the three attributes `keep_one_shard` reads; running a pytest inside pytest to get real items would cost a collection of the suite-model files.
- Declined, standards 8 (`test_of`): its docstring says it is a case's test id, and the name reads as "the test of" a case.
- Declined, spec a (`QUANTILE_ROWS` near line 1507): that loop is a scaling test's timed workload, the whole quantile path, not a per-row check; `ROWS_WITH_SETTINGS` and the `QUANTILE_ROWS` tests keep their subsets as the ticket says, unmarked, as each is a quick read with no fit worth dealing apart.
- Declined, spec a (`plan` reading logs): `plan` reads the per-test seconds `measure` wrote from the logs' `--durations=0` lines into `file_seconds.json`, as it does each file's; reading logs at `plan` time would need them downloaded for every shard's collection.

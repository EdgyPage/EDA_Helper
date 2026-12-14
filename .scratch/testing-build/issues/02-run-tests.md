# tools/run_tests.py: three levels, the shard planner, and the test map retired

Type: task
Status: resolved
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

## Answer

`tools/run_tests.py` is the one test script: `near [base]`, `standard`, `full`, `plan [shards]`
and `measure <log>...`. The levels run in-process through `pytest.main` and git through
`drift_list.git`, so no new offline `ALLOWED` site was needed. `plan` gives the same shards as
`ci_shards.py plan` at counts 4, 6 and 8 for the same seconds (checked against f89874f): walks
are still traced from the code, but only the registry's `WALKS` names count. `near` is research
03's import graph, widened to `tools/`, and picks at least research 03's files for 0.4-build
merges 13, 26 and 41, less the walk readers and `LEFT_OUT_OF_STANDARD_FILES`. The 15-minute
guard is tested on a plan that passes it; the repo's own plan is an `xfail(strict=True)` until
05 and 03, as `test_report_explore_searched.py` alone is about 19.5 minutes. Two files still
name the retired scripts, each left to its ticket: `.github/workflows/dev.yml` (03) and
`.claude/workflows/phased-build.js` (11).

## Comments

- Tests phase: `tests/repo/test_run_tests.py` pins `tools/run_tests.py`'s public seam: the planner moved from the old shard script with its tests and expectations unchanged (`Measured`, `Group`, `Plan`, `timed_groups`, `plan_of`, `job_minutes`, `repo_plan`, `seconds_in`, `measured_from`, `JOB_START_MINUTES`, `WORKERS`, `SECONDS_FILE`, `test_files`, `main(["plan", n])`, `main(["measure", log...])`), `walks_read(files)` naming only registry walks, `shard_count()` read from dev.yml, `too_slow(plan) -> str` (empty, or a message naming 15 minutes, "raise" and `.github/workflows/dev.yml`), `changed_since(base, root)` (diff plus untracked, run on a temporary git repo), `near(changed)`, `files_at(level, changed=())`, `command(level, changed=())` (argv from `sys.executable -m pytest`; `-m` with "not scaling"/"not memory" at standard, `--full` at full) and `CHEAP_CHECKS`; `near` is replayed over 0.4-build merges 13, 26 and 41 against an import-graph oracle in the test (research 03's method, less walk readers and `LEFT_OUT_OF_STANDARD_FILES`). The repo guard test is `xfail(strict=True)`: today `test_report_explore_searched.py` alone is about 19.5 minutes, which no count fixes until 05 and 03. The retired-names test leaves `.github/workflows/dev.yml` (03) and `.claude/workflows/phased-build.js` (11) in its `LEFT_FOR_THEIR_TICKETS`. For the implementer: the offline policy refuses `subprocess` outside ALLOWED, so run git through `drift_list.git` and pytest in-process (`pytest.main`), or ask the user for an ALLOWED site; `tests/repo/test_test_registry.py` imports the old shard script's `walks_read` and needs its caller update.
- Implement phase: built `tools/run_tests.py` (entries `near [base]`, `standard`, `full`, `plan [shards]`, `measure <log>...`; the levels run in-process through `pytest.main`, git through `drift_list.git`), with the planner and walk tracer moved whole from the old shard script; removed the test map, the old shard script and their tests, `.test-map/` from `.gitignore`, and their two entries from `tests/file_seconds.json`; `tests/conftest.py`'s `--shard` reads `run_tests.repo_plan`. Choices the ticket left open: (1) walks are still traced from the code, but only registry `WALKS` names count, since the registry holds each walk's builder but no per-file readers list (adding one is 01's file, not this ticket's); `walks_read` and `repo_plan` give the same walks and the same shards as the old script at counts 4, 6 and 8, checked against f89874f. (2) `near` is research 03's import graph, widened to resolve imports in `tools/` too, so a changed tool reaches its tests; it diffs with `--merge-base`, HEAD by default. (3) `standard` runs `--full -m "not scaling and not memory"` over its listed files, so the `three_years` and other `slow` tests the ticket doesn't leave out run. (4) `CHEAP_CHECKS` is the repo checks of local paths, planning references, the offline policy, one way, the standard and both registries. (5) `too_slow` also says when the slowest group alone passes 15 minutes, which no count fixes. Fixed two contradictions in the tests phase's file: the standard command's marks are read from the `-m` after `-m pytest` (`index("-m", 3)`) and `full` has no `-m` after `[:3]`; and the retired-names match needs no word character after the name, so `test_mapped_model_count...` in `tests/toolbox/test_winner_checks.py` isn't one.
- Outside Files: `tests/repo/test_test_registry.py` imports `run_tests` for `walks_read` and `test_files` (caller update). Its `built - WALKS` half is now always empty, since `walks_read` counts only registered names; `copied_build`'s refusal, tested beside it, holds that rule.
- Review fixes: inlined the `Values` and `Bound` aliases; `or`-defaults and the conditionals in `main`, `_built_in` and `_built_by_call` are `if`s (the builder's branch is `_walks_named`); renamed `too_slow` to `slow_plan_message`, `near` to `near_files`, `measured` to `read_measured`, `_module` to `_parsed`, `_function` to `_function_def`, `_called` to `_built_by_call`, `_callee` to `_callee_of`; the closure `wait` is the top-level `_wait_of`; `command` is `pytest_arguments` (no interpreter, so `main` slices nothing), run by `run_level`, and this ticket's test reads it unsliced (its `sys.executable` prefix line dropped with the seam); `files_at` refuses an unknown level itself; one module lookup (`_module_path`: its folder, tests/, tools/) and one import reader (`toolbox_registry.imported` on the cached `_parsed` tree) serve the walk tracer, `_may_build` and the near graph, the `IMPORT` regex gone; the module globals sit above their users. `walks_read` over every test file, `repo_plan(…, 6)` and three `near_files` picks are unchanged by these edits; reading every file's imports by AST costs `walks_read` about 1 s more (about 2.3 s over every test file), which `near` already paid.
- Declined (Standards smells): splitting the module, as the ticket asks for one script with an entry for each use and its sections are marked; a record for `(bound, assigned)`, as the two live apart (a call's bound constants are its cache key; the assignments are per function body, and `_value` reads an assigned name with none); the repeated `level` switch, as `files_at` and `pytest_arguments` answer different questions for three fixed levels and a shared dispatch would be a layer for two `if`s.
- Spec: `.claude/workflows/phased-build.js` (lines 47, 98-111) and `.github/workflows/dev.yml` (lines 15, 17) still name the retired scripts, outside this ticket's Files: dev.yml is 03's (CI), phased-build.js is 11's; the Answer states both exceptions to "No file names...", and that `near` is held to research 03's picks less walk readers and `LEFT_OUT_OF_STANDARD_FILES`. Until 11 lands, the build workflow's `measure-log` and test-map steps break; the maintainer decides whether to patch it sooner.

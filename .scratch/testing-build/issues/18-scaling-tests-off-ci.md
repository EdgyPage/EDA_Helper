# The scaling tests off CI

Type: task
Status: resolved
Blocked by: none

## What to build

The user, 2026-12-14: "I'm ok with shifting the scaling tests to non-CI style tests. That just
adds runtime for no usable information."

The scaling tests (`tests/toolbox/test_scaling.py` and every test marked `scaling`) leave CI: a
push's 3.13 floor job stops running `standard --scaling`, and the nightly stops running them.
They stay in the repo, whole, run on request: `tools/run_tests.py` gains one way to run them
(a `scaling` level, or `full` keeping them), named in AGENTS.md's Checks and in
`tests/toolbox/performance.md` beside its existing command, for a ticket that changes a step's
cost or memory. No test is removed.

`full` stays every test; the claim that a push and the nightly together run every test `full`
runs becomes: together with the scaling level, which runs on request.

## Files

- `.github/workflows/dev.yml`, `.github/workflows/nightly.yml` and their header comments
- `tools/run_tests.py`, its docstring and `tests/repo/test_run_tests.py`
- `tests/conftest.py` where it names the scaling job
- `AGENTS.md` Checks, `tests/toolbox/performance.md`
- `.claude/workflows/phased-build.js`, if a phase runs the scaling tests
- `tests/file_seconds.json` only if the planner must stop counting them

## Done when

- No CI job runs a scaling test; the plan's shards no longer carry them; the push's slowest shard
  estimate before and after is in the Answer.
- The scaling level runs every scaling test locally, and a test holds that CI plus it is `full`.

## Answer

No CI job runs a scaling test: dev.yml's push step is `standard --shard I/4 --durations=0` on
all four configurations, and the nightly leaves out `test_scaling.py` and every `scaling`-marked
test. The push's slowest shard estimate (`run_tests.py plan`) is 12.0 min before and 12.0 min
after (shard 1, walk-bound; no scaling time sat on it). `tools/run_tests.py scaling` runs every
scaling test on request, as one `--full -m scaling` run: `test_scaling.py` now carries
`pytestmark = pytest.mark.scaling`. It collects 185 tests, the same tests per file as
`pytest --collect-only --full -m scaling` without `test_scaling.py` (176) plus that file (9).
`test_ci_runs_no_scaling_test_and_ci_with_the_scaling_level_is_full_s` holds that CI plus it is
`full`.

## Comments

- Tests phase: `tests/repo/test_run_tests.py` pins this through `run_tests.main` (pytest.main stubbed) and `run_tests.SCALING_FILE`: `test_the_scaling_level_runs_every_scaling_test_and_nothing_else` (a `scaling` entry runs every `scaling`-marked test and `test_scaling.py` whole, passing pytest options on; it may start more than one pytest run, since `test_scaling.py`'s tests carry no `scaling` mark, and the `-m` reader now takes `or`), `test_the_push_runs_no_scaling_test_and_keeps_no_scaling_option` (no `--scaling` in `main`'s docstring), `test_the_push_s_plan_carries_no_scaling_test` (dev.yml's jobs and `plan` name no scaling), `test_ci_runs_no_scaling_test_and_ci_with_the_scaling_level_is_full_s` (replaces the push-or-nightly-is-full test), the nightly test now leaving out `test_scaling.py` and the `scaling` kind, and `test_agents_md_and_performance_md_name_the_scaling_level`. The old test that split the scaling tests across the push's shards is removed. Outside Files: `tests/repo/test_scaling_marks.py`'s docstring (lines 3-4) still says CI runs the `scaling` tests on one job.
- Implement phase: `tools/run_tests.py` drops `--scaling`, `push_arguments` and `_keeping_scaling`; `pytest_arguments_for` became `pytest_runs_for` (a list of runs) and gains a `scaling` entry of two runs, `--full tests/toolbox/test_scaling.py` whole and `--full -m scaling` over every other test file, each passing pytest options on; `main` returns the first failing run's code. `nightly_arguments` leaves out `test_scaling.py` and every `LEFT_OUT_OF_STANDARD_MARKS` mark. dev.yml's step loses its 3.13-floor `--scaling -rP`; dev.yml, nightly.yml, conftest.py, AGENTS.md Checks and performance.md (a `run_tests.py scaling -n 0 -rP` command beside the existing one) now say no CI job runs them. `tests/file_seconds.json` left as is: the plan no longer names `test_scaling.py`, and the scaling-marked tests' seconds inside standard files leave at the next `measure`. Push's slowest shard estimate (`run_tests.py plan`): 12.0 min before, 12.0 min after (shard 1, walk-bound; no scaling time sat on it). phased-build.js runs no scaling test, left unchanged.
- Outside Files (routine): `tests/repo/test_requirements.py`'s push-step expectation (`PUSH_SCALING`, the one-configuration scaling test) made wrong by this ticket, now `test_a_push_runs_the_standard_level_and_no_scaling_test`.
- Left open: `test_ci_runs_no_scaling_test_and_ci_with_the_scaling_level_is_full_s` still fails on `('tests/toolbox/test_scaling.py', 'memory')`: the test's model gives an unmarked file every kind, so nightly.yml's memory job (`pytest --full -m memory`, no files) counts as running `test_scaling.py`. Naming the memory file there would drop every other unmarked file's `memory` kind from the equality. The fix outside Files: `pytestmark = pytest.mark.scaling` in `tests/toolbox/test_scaling.py` (its tests are the scaling bounds' own; the scaling level could then be one `-m scaling` run), or the test reading marks per test.
- Fix phase: `main` in `tools/run_tests.py` returns the first failing run's code with a plain filter, not `next(...)` with a default (standards). `test_ci_runs_no_scaling_test_and_ci_with_the_scaling_level_is_full_s` is still blocked on the edit outside Files named above. Naming the memory job's file in nightly.yml drops every other unmarked file's `memory` kind from the full equality (I tried it and reverted it), and `--ignore` would only hide the file from the test's `.py` reader. The fix is to add `pytestmark = pytest.mark.scaling` in `tests/toolbox/test_scaling.py`, then update `scaling_arguments`' docstring in `tools/run_tests.py`, which says that file's tests carry no mark.
- Review-fix phase: `main` names its runs `runs` and each `run`; `plan_lines`' docstring rewrapped; conftest.py's SLOW_FILES comment rewritten; dev.yml cites this ticket, not a person and date, and with nightly.yml points to `tools/run_tests.py`'s docstring rather than restating why; an `## Answer` gives the before and after shard estimate.
- Declined (standards 1, spec a): `scaling_arguments`' docstring ("whose tests carry no mark") is true of the tree as it stands; it changes with the outside edit still needed, `pytestmark = pytest.mark.scaling` in `tests/toolbox/test_scaling.py`, which is not a routine edit and is left to the maintainer. `test_ci_runs_no_scaling_test_and_ci_with_the_scaling_level_is_full_s` stays red on it.
- Declined (standards b, runs as `list[list[str]]`; spec b, `pytest_runs_for`): the two-run `scaling` level is forced by that same missing mark; once it lands, `scaling` becomes one `--full -m scaling` run and `pytest_runs_for` can go back to one run.
- Declined (standards 4, spec a): `tests/repo/test_scaling_marks.py`'s docstring (lines 3-4) is outside Files and not a routine edit; left to the maintainer.
- Declined (standards b, prose repeated): AGENTS.md and performance.md must name the command (Done when), and conftest's mark help is what `pytest --markers` shows; dev.yml and nightly.yml now point to the docstring instead of restating it.
- Declined (standards b, tests' `keeps_expression`, `ran_with`/`ran_each`): the tests phase's code; it reads the `-m` expressions this repo writes, and changing it here would rework a tests-phase test.
- Finish phase, outside Files with the maintainer's OK: `tests/toolbox/test_scaling.py` gains `pytestmark = pytest.mark.scaling`, which turns `test_ci_runs_no_scaling_test_and_ci_with_the_scaling_level_is_full_s` green. With it, one way: `scaling` is one `--full -m scaling` run, `pytest_runs_for` is `pytest_arguments_for` again returning one run, `scaling_arguments` is gone, and `nightly_arguments` drops its `name != SCALING_FILE` filter (the mark leaves the file out, as the memory test's mark does). `run_tests.SCALING_FILE` had no other use in the tool, so the constant moved to `tests/repo/test_run_tests.py`, its only reader. performance.md's second command (`pytest --full -m scaling`, "without `test_scaling.py`") was now the same run as `run_tests.py scaling`, so it went. `test_registry.LEFT_OUT_OF_STANDARD_FILES` keeps `test_scaling.py`, as it keeps the marked memory test file (its own test pins both).
- Finish phase, outside Files with the maintainer's OK: `tests/repo/test_scaling_marks.py`'s docstring now says no CI job runs the `scaling` tests and `tools/run_tests.py scaling` runs them on request.

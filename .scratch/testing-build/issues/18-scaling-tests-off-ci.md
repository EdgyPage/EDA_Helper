# The scaling tests off CI

Type: task
Status: open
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

## Comments

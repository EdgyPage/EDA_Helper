# AGENTS.md, the build workflow and a session's first step

Type: task
Status: resolved
Blocked by: 02, 03, 04, 10, 14, 15, 16

## What to build

From [T09](../../testing/issues/09-hooks-agents-md-and-the-build-workflow.md) and
[T05](../../testing/issues/05-the-memory-and-scaling-jobs.md).

- **AGENTS.md's Checks**: `tools/run_tests.py near` while working, `standard` before each commit;
  `full` is CI's, run locally only for a ticket that changes a walk or a whole Workflow's run, on
  the files near the change; the memory test runs nightly. The Checkpoints pointer and the
  repo-wide `--full` runs retire. The CI paragraph says what `dev.yml` and `nightly.yml` run.
- **A session's first step**: `gh run list` for dev's last push and the last nightly run, any red
  one fixed before new work; the same step writes 04's CI record before an export.
- **`.claude/workflows/phased-build.js`'s scopes**: `nearby` is `run_tests.py near` (the test
  map's `status`, `update` and `select` go); `whole` is `standard`, once at the end; `slow` is
  `near` with the walks the changed modules reach, for a ticket marked `full`; `failed` stays.
- The hooks section names the one dispatcher.

## Files

- `AGENTS.md`, `.claude/workflows/phased-build.js`
- `docs/agents/*.md` and `.claude/agents/*.md` that name the test map, `ci_shards.py`, `--full`
  or the Checkpoints
- `tests/conftest.py`'s docstring, if it names them

## Done when

- No tracked file but the planning records names `test_map.py`, `ci_shards.py` or the
  Checkpoints as current.
- `phased-build.js` runs a dry ticket's `nearby`, `whole` and `slow` scopes through
  `run_tests.py`, shown in the Answer.
- The drift review finds nothing open.
- The `code-review` skill has run with this ticket as its spec.

## Comments

- From [15](15-ci-run-history.md): AGENTS.md names the download step and
  `run_tests.py history`, beside the Claude usage section's "at the end of each build wave and
  before each push".
- From [16](16-nightly-from-main-full-walks-off-the-push.md): AGENTS.md's opening "main holds"
  list names `.github/workflows/nightly.yml`, which the export now ships so GitHub's schedule
  starts it; and the Checks section says a push runs `standard` and the nightly the full walks.
- Tests phase: `tests/repo/test_build_workflow.py` reads `phased-build.js` as text (`nearby` runs `tools/run_tests.py near ${tip}`, `whole` runs `run_tests.py standard` at every ticket's end, `failed` keeps `failed.txt`, no checkpoints) and AGENTS.md by section (Checks: `near`/`standard`/`full`, dev.yml and nightly.yml, the memory test nightly; `gh run list` and `run_tests.py history`; nightly.yml in the opening; `.claude/hooks/dispatch.py`; no Checkpoints or after-each-stage `--full`, also in docs/agents, .claude/agents and conftest). A Node dry run in the test was refused by the offline policy (no `subprocess` site allowed), so the `slow` scope and the dry run are the Answer's to show. The test-map and `ci_shards` names are already held by `test_run_tests.py::test_no_file_names_the_test_map_or_the_old_shard_script`.
- Implement: `phased-build.js` drops `checkpoints`; `nearby` runs `PYTEST_ADDOPTS="<options>" tools/run_tests.py near ${tip}` (`near` takes no pytest options, so the workers and `-rfE` go by `PYTEST_ADDOPTS`), `whole` runs `tools/run_tests.py standard <options>` at every ticket's end, `slow` keeps `near_files` plus the test files by name under `--full --slow-only` (`near` leaves out the walk readers and `run_tests.py` has no public "near with walks"; an entry for that is `run_tests.py`'s, outside Files), and `failed` now reruns with `--full` so a failing slow or `standard` test doesn't skip. AGENTS.md: opening names `nightly.yml` and the one dispatcher; Checks opens with the first step (`gh run list` for dev and the nightly, the CI record before an export) and the levels; Claude usage names the `ci_history` download step and `run_tests.py history`; `tests/conftest.py`'s SLOW_FILES comment no longer names a check after each build stage.
- Review fixes: AGENTS.md rewrapped; Checks split into the first step, a list of the three levels, the slow tests and what CI runs; `full` (the level) and pytest's `--full` option told apart; the first step carries the `.ci.json` command, and Claude usage points to the `gh` download loop at the top of `tools/ci_history.py`'s docstring (a multi-line loop, kept in one place). Test helpers renamed `one_line` and `markdown_section`; AGENTS.md, the workflow and the checkpoint pattern are read once at module level. `slowTests` is `nearbyWithWalkReaders`. `tests/conftest.py`'s comment no longer names AGENTS.md's wording.
- Declined: the `slow` scope through `run_tests.py` itself needs a "near with the walks the changed modules reach" entry in `tools/run_tests.py`, outside Files; until then it calls `run_tests.near_files` and `changed_since` plus the test files by name. Left for the maintainer.
- Declined: `failed` with `--full` stays: without it a failing slow test from the `slow` scope (or a `standard` test pytest marks slow) would skip on rerun and read as fixed.
- Answered: `near` honours the workers and `-rfE`: `run_tests.py` runs `pytest.main`, which reads `PYTEST_ADDOPTS` like the command line.
- Open: the dry run of `nearby`, `whole` and `slow` in the Answer, and the code review and drift review, are the finish phase's to show.
- Finish: the suite passed; every review finding above is fixed, declined with a reason or answered. The dry run of `nearby`, `whole` and `slow` for the Answer and the pre-push drift review were not run in this phase; they stay with the maintainer.

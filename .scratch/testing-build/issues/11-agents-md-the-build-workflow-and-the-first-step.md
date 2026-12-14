# AGENTS.md, the build workflow and a session's first step

Type: task
Status: open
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

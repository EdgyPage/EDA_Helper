# Hooks, AGENTS.md and the build workflow

Type: grilling
Status: resolved
Blocked by: 06

## Question

How the hooks get faster (the offline and local-paths checks on every edit), whether the drift
gate checks the pushed commit's CI, and how AGENTS.md's Checks section and
`.claude/workflows/phased-build.js` name the three levels and `tools/run_tests.py` in place
of the test map and the Checkpoints.

## Answer

Settled with the user, 2026-12-13. At charting each Claude Code hook took 150 to 220 ms, about
100 ms of it Python starting; every Bash call started three (protect-main, local paths, the drift
gate) and every Edit two, while Codex already ran the same checks through one `codex_hook.py`.

- **One hook dispatcher**: Claude Code registers one hook, `.claude/hooks/dispatch.py`, which
  reads the call once and runs each check that applies, sharing its code with `codex_hook.py`. One
  Python start a tool call, one place each check is registered.
- **CI is read by a step, not a hook**: AGENTS.md has a session's first step run `gh run list` for
  dev's last push and the last nightly run and fix any red one before new work; the same step
  writes the CI record the export reads ([The memory and scaling jobs](05-the-memory-and-scaling-jobs.md)).
  No repo code reaches the network, and no `ALLOWED` entry is added.
- **AGENTS.md's Checks**: `tools/run_tests.py near` while working, `standard` before each commit;
  `full` is CI's, run locally only for a ticket that changes a walk or a whole Workflow's run, on
  the files near the change. The Checkpoints and their repo-wide `--full` runs retire. The memory
  test stays CI's, at night.
- **The build workflow's scopes**: `nearby` is `run_tests.py near` (the test map's `status`,
  `update` and `select` go); `whole` is `standard`, once at the end; `slow` is `near` with the walks
  the changed modules reach, for a ticket marked `full`; `failed` stays, by node id.
- **No memory of passed runs**: `run_tests.py` keeps no record of which tree a level passed on;
  the workflow's scope order runs each test once per state of the code, and the walk cache skips
  rebuilding walks.

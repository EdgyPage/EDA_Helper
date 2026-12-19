# 02: The Runtime profile as the one benchmark

Type: task
Status: open
Blocked by: -

## What to build

[D04](../decisions.md#d04---the-runtime-profile-is-the-dev-side-benchmark). The benchmark
exists: `tests/toolbox/test_workflow_growth.py` (`--workflow-growth-*` options in
`tests/conftest.py`), `eda_helper/runtime_growth.py` and `docs/runtime-growth.md`. Extend it,
don't add a second one.

- **Every model named.** A mode that names every model whose tier isn't "always run" or out
  (14 in 0.4.0) and gives explore one Target of each type: a number, a count, yes/no, an
  ordinal, a category and a time-to-event Target, as the full build of 2026-12-19 did
  (`Prototype/full-build-2026-12-19/make.py`, git-ignored). It accepts the models step's
  Proposals, so the second pass is measured too.
- **What it records.** Beside today's per-step times: each model's fit and predict seconds
  and calls, by step and Target, and the search's total, as the full build's timers did; each
  run's sittings; Report time apart from analysis.
- **Its report.** The comparison the user asked for: Workflows against each other, the steps
  within each, and the models within explore, at each row count, with how each grows between
  counts (`performance.md`'s tables are the model).
- **The history.** A committed, dev-only folder of profiles and their reports, one per
  measured commit, as `ci-history/` keeps CI's runs; never exported. AGENTS.md's Claude usage
  section names when it runs.
- Retire the full build's `make.py` and `timings.py` into it: nothing the prototype measured
  is lost.

## Done when

- One profile at the default scale, every model named, is committed with its report, measured
  on an idle machine at this ticket's commit; it is the baseline later tickets compare with.
- `docs/runtime-growth.md` says how to run the mode and where its output goes.
- The repo's checks (local paths, offline, export) pass with the new folder.

## Comments

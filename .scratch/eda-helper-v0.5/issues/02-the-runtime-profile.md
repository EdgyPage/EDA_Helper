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

## Files

- `tests/toolbox/test_workflow_growth.py`, `tests/conftest.py` (its `--workflow-growth-*`
  options): the every-model mode and what it records.
- `eda_helper/runtime_growth.py`, `tests/toolbox/test_runtime_growth.py`: the profile's
  reader and its report.
- `docs/runtime-growth.md`: how to run the mode and where its output goes.
- `runtime-history/` (new, dev only): the committed profiles and reports.
- `AGENTS.md`'s Claude usage section: when the profile runs.
- `tools/export_main.py`, `tests/repo/test_export_main.py`: only if the export needs telling
  the new folder stays off `main`.
- This ticket.

## Done when

- One profile, every model named, is committed with its report, measured on an idle machine
  at this ticket's commit, at a scale whose largest point is about 10,000 Raw orders
  (mechanically sufficient: every model and Target type runs); it is the baseline later
  tickets compare with.
- `docs/runtime-growth.md` says how to run the mode and where its output goes.
- The repo's checks (local paths, offline, export) pass with the new folder.

## Comments

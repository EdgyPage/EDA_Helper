# Preserve snapshots and explicitly rebuild older runs

Type: task
Status: resolved
Blocked by: 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q50, 65–70

Keep the latest successful generation by default and allow named snapshots that preserve pages, notes and evidence. Rebuild historical Reports only on request using compatible saved results. Leave originals intact. Avoid legacy aliases and a parallel renderer.

## Files

- `eda_helper/report_history.py` (new)
- `tests/toolbox/test_report_history.py` (new)

## Done when

Test replacement with and without a snapshot, duplicate names, missing older evidence, unknown exposure and a moved historical folder. Verify contents after subsequent edits, no refits and no silent migration.

## Comments

- Tests phase at `233d5ee`. Proposed public methods on Run in `eda_helper/run.py`
  are `snapshot_report(name) -> Path` and `rebuild_report() -> Path`. Each returns
  the published overview path. Use a named snapshot folder. Raise ValueError
  identifying a duplicate name or the missing step when saved results cannot
  support a rebuild. Preserve the original files and show unknown earlier
  exposure. Reuse ticket 15's publisher and synthetic Workflow.
- Focused pytest on `tests/toolbox/test_report_history.py` with `-n 0` reached
  three expected AttributeErrors for those missing methods. The tests cover
  replacement, edits, duplicate names and a moved Study with and without a
  saved step. The tests diff is in `.pytest_cache/t24/tests-phase.diff`.
- Implementation. `run.py` exposes both methods. `paths.py` names the snapshots
  folder and numbered rebuilds. `report_publish.py` accepts a separate output
  folder while reading and recording exposure in the original Study. Ticket 23
  can call `published_generation(run_folder)` there to find the current folder.
- Registered `report_history.py` in `tools/toolbox_registry.py` and updated the
  explicit import, signatures and public count in `tests/toolbox/test_public_names.py`.
- Added both methods to the public calls and methods in `tools/copilot_eval.py`.
- Snapshots copy the published generation and overview. Rebuilds require matching
  completed Checkpoints and a Workflow returning ReportPlan. They leave original
  pages, notes and packets in place. Held-out previews add an exposure record.
- Ruff passed. The 265 focused runner, publisher, history and public names
  cases passed. After sharing the generation lookup, the focused rerun with
  registry, one-way and standards checks passed 268 cases with 86 deselected.

- Fixes brought forward Copilot file 01 and its paired notebook cases from ticket
  30. W3 shows how to snapshot or rebuild instead of continuing a run. The new
  held-out cases were written before instruction edits. Updated the counts in
  `docs/copilot-eval.md` to 10 for file 01 and 187 overall. No proxy rounds or
  evaluation session changes in this phase.
- Near had 7,939 passes and three skips. All four failures passed in isolation
  with `-n 0` and unchanged thresholds. These covered both public signatures,
  network fit growth with rows and nodes and rendering twice as many sections.
  Copilot evaluation checks passed. File 01 initially exceeded the character
  limit. After sharing W3, all 272 Copilot file checks passed.

- Spec review. Before any edits or steps, go() now refuses a historical report.html
  when the Workflow has Topic contributions. The moved Study tests exercise this
  with and without a saved step and compare the originals byte for byte. Workflows
  still producing single pages retain their reruns, covered by the graph edit test.
- Spec review. Before rename the staged snapshot checks the overview, manifest,
  Topic hashes, evidence, links and published notes. Tests remove a Topic page,
  a table and the notes in turn. No incomplete snapshot takes the requested name.
- Standards review. Public history errors now use refuse with recovery instructions.
  Tests expect Refused, superseding the tests phase's proposed ValueError.
  [Beginner reader](../reports/24-beginner-reader.md) stops addressed. File 01
  defines Report and distinguishes run overview.html from historical report.html.
  Messages identify the files to restore and call out trailing spaces.
- Growth check with `-m pytest tests/toolbox/test_report_history.py --full -n 0 -rP`.
  At fixed Topic count, adding 32 then 64 synthetic 4,098-byte CSV files to the
  published packet gave 1.52× elapsed time for snapshot creation (bound 2.5×).
  Setup excluded. Verified both copied counts. This measures file count only.
- Ruff passed on the changed history, publisher, runner and history test modules.
  Focused pytest with `--full -n 0` passed 380 runner, publisher, history and
  Copilot file cases.

- Standard fixes. Added `Workflow.publishes_overview` in `workflows.py` because
  every Workflow declares Topics before migration. Set it to True with each
  switch to ReportPlan. Ticket 28 removes it and makes the historical file
  guard unconditional. In `test_run.py` the single-page stub declares Topics
  and the publication fixture opts into the overview. This reproduced the
  false refusal on the rerun that restores columns from a step.

- Updated single-page stub callers in `explore_walks.py` and the prepare,
  describe, effects, periods, experiment and forecast step tests so they
  remain single-page when the corresponding Workflow migrates.

- Remaining standard failures. Restored the Workflow notebook definition in
  Copilot file 01 (8,974 characters with CRLF). Its paired cases still apply.
  Snapshot verification collects pages while checking each Topic, removing
  the nested comprehension. Ruff passed on the publisher. All 411 focused
  cases passed across standard rules, Copilot content, files and evaluation,
  Report publishing and history with `-n 0`.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Find the published generation from the overview | `report_publish.published_generation` (24) |
| Preserve a named Report with its published evidence | `Run.snapshot_report` (24) |
| Rebuild a Report from compatible Checkpoints | `Run.rebuild_report` (24) |

## Answer

`run.snapshot_report(name)` verifies a copy of the latest published pages,
notes and evidence before saving it under a new name. Later edits leave that
copy intact. `run.rebuild_report()` writes a separate overview from compatible
Checkpoints without rerunning steps. Missing earlier exposure stays unknown.
Both methods return the path to the saved overview.

Each Workflow must set `publishes_overview=True` when it starts returning
ReportPlan. This protects historical report.html files while single-page
Workflows still support reruns. Ticket 28 removes the flag after migration.

All four near failures passed on rerun. Of 207 standard failures, 205 passed
on targeted rerun after correcting the Workflow guard. The other two passed
in the 411 focused checks above. Ruff passed.

# Capability in explore

Type: task
Status: resolved
Blocked by: 03, 04, 12

## What to build

D35 Q1 in explore: each `capability:` name gives a section for a Target or any
measure, beside its control chart, with the shift warning where the I-MR chart flags weeks.

## Files

- explore's control-chart module and its Report section (from 01)
- tests for each

## Implements

D35 Q1 to Q3.

## Done when

- A synthetic run with a `capability:` name shows the section with every index and interval.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


- Tests phase: `tests/toolbox/test_steps_explore_control_charts.py` (explore's `distributions` step, run step by step on a synthetic Clean dataset with a planted 3-week shift: `table:capability-<target>[-<predictor>]` with every index and interval, the control chart's rows, the benchmark wording, the shift warning, a category refused, Pp/Ppk alone with no date) and `tests/toolbox/test_report_explore_control_charts.py` (`report_explore_distributions._distributions_html`: the capability graph after its control chart, each index with its 90% interval, the guide link, the warning, the undated wording). Note: `report_explore.py`'s `LATER_PARTS` "capability" stub is outside Files; the tests pin capability beside the control chart in the distributions part instead.
- Fix phase: the tests' "90% interval" was wrong: every interval the Toolbox writes uses `intervals.level_text` ("90.0% interval", as describe and the other Reports' tests hold), so the two tests now expect "90.0% interval" (same check, the repo's wording). `tests/file_seconds.json` still needs the two new files measured (`tools/ci_shards.py measure <junit.xml of a --full run>`): outside Files, left to the maintainer.
- Implement phase: `steps_explore_control_charts._capability_readings` reads each `capability:` name for the Target or one of its Predictors (other columns skipped, as `control_chart:` does; a non-number column refused) on the Training and Validation rows, by weeks of the Target's date, the share outside spec resampling the Split's Units where saved; `_chart_artifacts` now takes the Study folder and level and returns the sizes too (`capability_week_resampling_calls`), so `steps_explore_distributions` (caller) was updated. The Report recomputes the reading to draw `charts_quality.capability_chart`, beside its column's chart, else after the charts (`_control_charts_html` now takes the profile; caller `report_explore_distributions` updated). Table rows reuse `steps_describe._capability_table_of` (refactor for its owner: move it to `capability.py` as public). Open: two tests expect "90% interval", but `intervals.level_text` (via `capability.py`) writes "90.0% interval" everywhere; and `tests/repo/test_ci_shards.py` needs times for the two new test files.
- Review fixes: `steps_explore_control_charts` now reads each `capability:` name once into a `CapabilityAsked` record (column, limits, table and graph ids by `artifact_id_of`, so no `.replace` on an id and no repeated `split`); `_capability_of` reads one capability on columns already open (the step reuses the `distributions` columns it read, so it reopens only the part column for the Units), and its values are dropped after each, so only one row-length array is held at a time, in the step and in the Report; plain `if`s replace the conditional expressions; `_chart_artifacts` is renamed `_charts_and_capabilities` (caller `steps_explore_distributions` updated) and `reading` is `capability`.
- Review answer (Report recomputes the reading, Standards 1 / Spec b): declined. The graph needs the row values, which an Artifact can't carry without a row-length payload; describe's Report (`report_describe._capability_html`) draws its capability graph the same way, from the one shared reading. It now holds one column at a time.
- Review answer (memory test as the `capability:` count grows): with one values array held at a time, peak memory no longer grows with the count; no scaling test added in this phase (`tests/toolbox/performance.md` checks are the maintainer's call at the checkpoint `--full`).
- Review answer (Spec: "any measure"): kept to the Target and its Predictors, as `control_chart:` is, since explore's `distributions` step reads only those columns; a `capability:` name for another column is describe's. Flagged for the maintainer if "any measure" means more.
- Review answer (beginner reader, Definition of done, `file_seconds.json`): the finish phase's and maintainer's steps, not a code fix. The tests-phase note's "90% interval" is superseded by the fix-phase note: the tests expect "90.0% interval". `LATER_PARTS`' "capability" stub in `report_explore.py` is outside Files: left for the maintainer.
- Review fixes reran: both new test files, `test_report_explore.py`, `test_steps_explore.py` and the repo's one-way, standard, registry, row-loop and planning checks; `test_report_explore_fills.py` and `test_report_explore_narrowed.py` (about 20 minutes each) did not finish inside the phase's 10-minute limit and are left to the checkpoint `--full`.
- Wording: the [beginner reader report](../reports/19-beginner-reader.md) (its worktree and scratchpad paths written as "its worktree" and `<scratchpad>`). Fixed: the capability caption is no longer printed above the graph as well as in the table (stop 4, as describe's fix in 16); a dated column with no weekly control chart (a Predictor no `control_chart:` names) no longer says "the rows its weekly control chart reads": it says "read week by week" and how to draw the chart its flagged weeks come from (stop 1). Both test files and `tests/repo/test_local_paths.py`, `test_one_way.py` pass. Left for the user: "the process shifted" from one flagged week, and "1 ... these weeks" (stop 2, `capability.py` and the guide); the 0-to-0 interval on no values outside spec (stop 3, `capability.py`); the doubled CSV name in the Data packet (stop 5, `report.py`'s file names); a heading for the section (stop 6, as 16 left it); rows against weeks resampling and the Z.bench clause (stops 7, 8, `capability.py`); the guide's "any measure" in explore against the step's Target-and-Predictors rule (stop 9); "well above" in the guide (stop 10); the Target in a Predictor's capability id (stop 11, pinned by the tests phase); the `capability_week_resampling_calls` name, which counts undated reads too (stop 12, `rules.json`).
- 2026-12-09, the maintainer's finish: the suite's one failure was tests/repo/test_ci_shards.py, the two new test files with no measured time; both were run with `--full` and measured (`tools/ci_shards.py measure`), and tests/file_seconds.json holds them. `test_report_explore_fills.py` and `test_report_explore_narrowed.py` (about 20 minutes each) are left to the checkpoint's `--full` run and CI. `report_explore.LATER_PARTS`'s empty capability slot stays: a part with an empty body isn't shown, and whether capability gets its own heading is the reader's stop 6, the user's.

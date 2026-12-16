# Scope decided once

Type: task
Status: open
Blocked by: 03

## What to build

Which rows a step reads (Report build tickets 03 and 09) is decided in about ten places.

- `clean_dataset.rows_in_parts(split, parts)` beside `eligible_part_rows`
  (`clean_dataset.py:44`) replaces `np.logical_or.reduce([eligible_part_rows(...) ...])` at
  `steps_describe.py:572`, `steps_explore_dataset.py:267`, `report.py:955` and the count at
  `run_summary.py:370`.
- `run_file.whole_population(content)` beside `eda_only` (`run_file.py:321`) replaces the four
  derivations (`steps_describe.py:549`, `run_summary.py:365-368`, `report.py:889-891`, the
  capability request's `request["population"]`). The free-text `population` string
  (`"whole eligible population"`, `"eligible Training rows"`, also in
  `steps_explore.add_unusual_row_findings`) becomes a bool, its wording made in one place.
- EDA-only handled in one place: `workflows.workflow_of`, `steps_explore_pruning.py:50`,
  `run_plan.py:303`, `run.py:723`, `run.py:744` (`_write_proposals` overwrites what
  `retained_proposals` kept), `run.py:1264` (reads `["analysis"]["explore"] == "full"` instead
  of `eda_only`), `report_explore.py:68`.
- One way to read the Run file's `analysis`: direct indexing, as `content["suite"]` is, since
  `_with_later_keys` always fills it (`report_describe.py:105,147`, `report_explore.py:119,194`,
  `report.py:889`, `steps_describe.py:549`).
- Part names from the split's constants, not `"training"` (`run_summary.py:367`,
  `run_plan.py:164`, `report_exposure.py:50-51`).
- One `clean_dataset.read_profile(folder)` for `profile.json` (`predictions.py:846`,
  `steps_explore_features.py:477`, `report_prepare.py:184`, `clean_dataset.py:156`).
- `run.py:540` uses `FEATURE_PROPOSAL_PREFIX`, not `"feature:"`.

## Files

- `eda_helper/clean_dataset.py`, `run_file.py`, `steps_describe.py`, `steps_explore_dataset.py`,
  `steps_explore.py`, `steps_explore_pruning.py`, `report.py`, `report_describe.py`,
  `report_explore.py`, `run_summary.py`, `run_plan.py`, `run.py`, `workflows.py`,
  `report_exposure.py`, `predictions.py`, `steps_explore_features.py`, `report_prepare.py`
- their tests

## Done when

- `grep` finds one place for each: the rows in parts, whole population, EDA only, the profile read.
- The Describe and Explore walks pass, full and narrowed.

## Answer

## Comments

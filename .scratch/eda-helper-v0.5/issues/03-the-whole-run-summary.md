# 03: The whole Run summary, and Progress lines

Type: task
Status: open
Blocked by: 01, 02

## What to build

[D02](../decisions.md#d02---the-run-summary-is-the-one-record-of-a-run),
[D03](../decisions.md#d03---progress-lines). Folds in
`.scratch/explore-performance/issues/03-a-silent-models-step.md` (its printing part).

- **Every sitting kept.** Today a step that runs again in a later sitting replaces its lines
  (`run._run_step` writes them with the piece Checkpoint), so the full build's Run summary
  lost explore's 131.5-minute first pass of the models step. Keep each sitting's lines in
  `run-record.json` and `run-summary.csv`; the Report reads the latest sitting as now and
  shows the earlier ones as earlier.
- **Lines inside a long step.** For each Target, each model fit and each search stage of
  explore's models step, written to `run-record.json` as each ends, so a crash keeps them.
  The search's lines exist and are unused: `run_summary.search_rows_of` and
  `search_cost_artifact` are called only by tests. Wire them in, or replace them with the
  one shape this ticket gives every inner line.
- **Progress lines.** Each inner line is printed as it is written, with its time, step,
  Target and count: "[02:14:07] models · order_value · knn fit 9/14 (41 s)". Nothing is
  printed that isn't a line. The step's piece line ("done in N s") stays.
- **Other long steps.** Apply the same to any other step the profile (02's baseline) shows
  past a minute at the default scale, by Target: `segments_and_leads` and `confirmation` in
  explore, `held_out_tests` in periods, `forecasts` in forecast.
- `CONTEXT.md`'s Run summary and Progress line already say this; keep them true.

## Files

- `eda_helper/run.py`, `eda_helper/run_summary.py`, `eda_helper/checkpoints.py`: every
  sitting kept; the inner lines' one shape; the printed Progress line.
- `eda_helper/steps_explore_models.py`, and the other long steps' modules the baseline names
  (`steps_explore_segments.py`, `steps_explore_confirmation.py`, `steps_periods.py`,
  `steps_forecast.py`): their inner lines.
- `eda_helper/report_library.py`: the Run summary's section, earlier sittings shown as
  earlier. Not the other `report_*` modules, which 09 owns this stage.
- `tests/toolbox/test_run.py`, `test_run_summary.py`, `test_checkpoints.py`,
  `test_steps_explore.py`, `test_report_history.py`, `tests/toolbox/end_to_end.py`, and the
  long steps' own test files.
- `CONTEXT.md` (Run summary, Progress line) only if a definition needs one word changed.
- This ticket.

## Done when

- A small explore walk's Run summary holds a line for each Target's model fits and search
  stages, and a walk stopped at the models Decision and carried on keeps both sittings.
- The printed lines in a walk's captured output equal its inner Run summary lines, one for
  one.
- The byte check passes, but for the Run summary's own files and the Report pages that show
  them, which are this ticket's change; list them in the Answer.

## Comments

The baseline (`runtime-history/2026-12-19-a559956.md`) names the long steps: explore's `models`
(2,189 seconds at 9,941 orders), `segments_and_leads` (1,980) and `confirmation` (154), periods'
`held_out_tests` and forecast's fitting step (about 40 each). Explore also spends 1,479 seconds
outside its steps, almost all in its third sitting, which the whole-run summary should make
visible.

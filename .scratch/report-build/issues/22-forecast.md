# Publish Forecast by measure and group

Type: task
Status: resolved
Blocked by: 10, 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q44–45

Publish Temporal structure, Model selection, Forecast results and Confirmation. Keep interval types alongside estimates. Route by measure and group to the same series. Retire superseded rendering.

## Files

- `eda_helper/report_forecast.py`
- `tests/toolbox/test_report_forecast.py`

## Done when

Check grouped and ungrouped series, seasonal fallback, Validation comparisons and independent Confirmation weeks. Both routes reach the same evidence. Check every horizon and both 80% and 95% intervals when available.

## Comments

- [Beginner reader](../reports/22-beginner-reader.md) reviewed the migration wording.

- Tests phase at `fe09ba9`. Focused pytest on `test_report_forecast.py` with
  `-n 0 -k "publishes_topics or both_routes"` failed twice. The runner finished,
  but forecast_report returned ReportPage and no series links appeared. Ruff
  passed. Return ReportPlan from forecast_report and register contributions
  for temporal_structure, model_selection, forecast_results and confirmation.
  Give the weekly finding the measure and grouped level so both overview links
  land on the same series. Keep each dated row with all available empirical
  and model intervals. Tests read the runner's saved scores and tables without
  repeating fits. Update the forecast_run callback annotation in
  `tests/toolbox/test_steps_forecast.py` with the renderer signature.
- Implementation at `fe09ba9` uses the saved weekly tables and scores for four
  Topics. The plan records exposure per measure because Forecast reads all
  dated rows across the original Split. Requested graphs use the shared gallery.
- Updated the caller in `eda_helper/workflows.py` to supply links to four renderers.
- With maintainer approval, `eda_helper/report_publish.py` resolves a finding's
  `topic#section` after pagination and carries the linked evidence of the page.
  A synthetic second-page check verified that the route included its weekly
  table and score file and excluded an unrelated file.
- No test edits in this phase. The callback annotation above remains for integration.
- Ruff passed on the three changed modules. All 14 tests in
  `tests/toolbox/test_report_forecast.py` passed in 113.23 seconds with `-n 0`.

- Spec review. Removing a grouped score previously removed both routes silently.
  The regression reproduced the omission. Forecast now checks every measure and
  series in the weekly tables for a saved score before planning findings.
- Standards review. Updated the callback in `tests/toolbox/test_steps_forecast.py`
  to accept both ReportPage and ReportPlan, matching the Workflow signature.
  Added a publication regression that moves Forecast results onto page two and
  checks all three links, the forecast table and score, and exclusion of the
  first page's table from the selected finding's evidence.
- Reader stops 1 and 2. Confirmation identifies the empirical interval and its
  Validation errors beside the coverage count, explains MAE and MASE and links
  the MASE guide. Rendering the explanation also covers previously saved scores.
- Reader stop 3. The opening now explains that Forecast makes its own weekly Split.
- Updated `tests/toolbox/end_to_end.py` to check Forecast's changing prior exposure separately from the stable Report text, as for Explore. The failed checkpoint rebuild passed with `--full -n0` and Ruff passed.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Plan Forecast findings and exposure by measure | `report_forecast.forecast_report` (22) |
| Show dated weekly observations and Split parts | `report_forecast.temporal_structure` (22) |
| Compare methods on Validation weeks | `report_forecast.model_selection` (22) |
| Show future weeks with their intervals | `report_forecast.forecast_results` (22) |
| Show accuracy on independent weeks | `report_forecast.confirmation` (22) |
| Resolve findings to paginated sections and linked evidence | `report_publish._finding_sections` (22) |

## Answer

Forecast publishes Temporal structure, Model selection, Forecast results and
Confirmation. The measure and group links reach the same weekly series even
when it moves to another page. Each future week shows its estimate alongside
the available 80% and 95% empirical and model intervals. Confirmation explains
how the empirical intervals performed on independent weeks.

Near passed 5,511 tests. After review, the 16 Forecast tests and eight related
checks passed. The full walk passed its remaining checkpoint rebuild on rerun,
and standard passed.

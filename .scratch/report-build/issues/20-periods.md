# Publish Periods without overstating recurrence

Type: task
Status: resolved
Blocked by: 10, 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q39–40

Implement the five Periods Topics from the ADR. Separate change points from drift, accepted Period comparisons from discovery and recurrence from formal Confirmation. Preserve restrictions on Leads and retire old rendering.

## Files

- `eda_helper/report_periods.py`
- `tests/toolbox/test_report_periods.py`

## Done when

Exercise one Period, short exploratory history and a later-year check. Verify correct population labels, no Confirmation opening, no unsupported Lead and full access to timeline evidence.

## Comments

- [Beginner reader](../reports/20-beginner-reader.md) reviewed the migration wording.

- Tests phase. The planted run's saved checkpoints reproduced a ReportPage
  instead of ReportPlan in `test_report_periods.py -k publish_five` (red).
  Return a ReportPlan without Confirmation previews from
  `workflows.PERIODS.report(inputs)` and wire the five registered Topics.
  Change detection carries the timeline, bands and in-sample effects.
  Temporal structure carries day groups and unusual weeks. Comparisons
  show accepted columns, recurrence explains held-out results and
  Confirmation limits, and Segments and leads retains the grid and limits.
  Include the slow later-year check with `--full`.
- Updated the packet readers in `test_steps_periods.py` for the publisher's
  packet location, including the stub Reports used by step tests.
- Implementation updated the five bindings in `eda_helper/workflows.py`.
  The plan leaves Confirmation previews empty. Discovery, day groups and
  recurrence each show their own claims, ledger links and Decisions.
  Only accepted columns have outcome comparisons. Searches too short to
  test have no recurrence Artifacts.

- Spec review corrected the earlier empty-preview assumption. Periods records
  possible exposure for each searched Clean dataset and Target because it
  shows held-out results, including Validation errors. It never opens
  Confirmation. Updated the rebuild expectation in `tests/toolbox/end_to_end.py`.
- Accepted, current Decisions now gate comparisons. A missing table names the
  accepted column. The planted test removes a table to check the warning.
- Standards review replaced implicit fallback Sections with explicit cases
  and joined HTML with formatted strings. The one-Period test checks for a
  rendered timeline chart because the shared stylesheet names it on every page.
- Reader review clarified when boundaries are fixed, why outcome differences
  are descriptive, why short searches skip recurrence and how often shuffled
  searches find a result at least as strong.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Plan the Periods Report | `report_periods.periods_report` (20) |
| Show day groups, weekly control charts and unusual weeks | `report_periods.temporal_structure` (20) |
| Show timeline searches, boundaries and in-sample changes | `report_periods.change_detection` (20) |
| Compare outcomes by accepted Period column | `report_periods.period_comparisons` (20) |
| Show recurrence and held-out effects | `report_periods.recurrence_and_validation` (20) |
| Show group sizes, Validation misses and Lead limits | `report_periods.segments_and_leads` (20) |

## Answer

The five Periods Topics keep the timeline and change points available even
when a search finds only one Period. Readers can compare outcomes for
accepted columns and see why a short history cannot establish recurrence.
The later-year check records possible exposure without opening Confirmation.
The Report explains when Validation misses cannot support a Lead.

All 127 focused checks passed, including the full walk and the cases fixed
after the near run. Ruff passed. The standard run had one Windows file lock
on `part.npy` in `test_comparing.py`. That comparison passed on its own
with `--full`.

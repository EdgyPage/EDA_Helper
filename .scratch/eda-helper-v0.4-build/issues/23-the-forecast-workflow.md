# The forecast Workflow

Type: task
Status: resolved
Blocked by: 03, 10, 18

## What to build

D38 as a Workflow: its steps read the Clean dataset, build the series, cut the weeks,
compare the methods, score the kept one and forecast forward; its Report shows each series'
forecast, intervals, coverage and the methods compared, and says when seasonal naive was
kept.

## Files

- eda_helper/steps_forecast.py
- eda_helper/report_forecast.py
- tests for each

## Implements

D38 Q13 to Q16.

## Done when

- A forecast run of the Example Study reads end to end within the Workflow's time allowance at size.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Checkpoint 2 (fix/checkpoint-2): `workflows.BUILT_WORKFLOWS` is every Workflow but those whose Report is `_refuse_not_built`; `runtime_growth`, the cost tests (`test_costs.py`'s `WORKFLOW_STEPS`) and the growth measurement (`test_workflow_growth.py`) read it, so forecast joins them on its own once this ticket replaces `_refuse_forecast_run` and the Report stub. Then: add forecast to `test_workflows.py`'s `test_the_built_workflows_are_all_but_the_two_whose_steps_are_still_to_come`, state each new step's cost in rules.json's `costs.steps` (ticket 11's section), add forecast to `RUN_ORDER` in `test_workflow_growth.py` and to the runtime profile, and import `steps_forecast`/`report_forecast` from `workflows.py`.
- Tests phase: `tests/toolbox/test_steps_forecast.py` tests the Workflow through `workflows.WORKFLOWS["forecast"]` (steps all in `steps_forecast`, titles in order saying read, series, cut, compare, score, forward; report `report_forecast.forecast_report`) and a run of the Example Study with a stub Report, its step Artifacts held by content (a table with `forecasting.INTERVAL_COLUMNS` and `MODEL_COLUMNS` per series, one with `mae`/`mase`) to `forecasting` run on every row of the Clean dataset; `tests/toolbox/test_report_forecast.py` tests the Report of an Example run and of a synthetic 9-site, 100-week noisy Study (intervals, coverage, methods compared, seasonal naive kept, STL left out, guide links, Report checks). Outside Files: `tests/toolbox/test_workflows.py`'s built-Workflows test now expects forecast, as this ticket's Comment directs.
- Implement: `steps_forecast` runs read, weekly series and Split, then compare/score/forward over `forecasting`; `report_forecast.forecast_report` shows each measure's series, intervals, coverage and methods, linking only the guide entries `guide.html` holds (`_available_guide_links`). Outside Files, as the Checkpoint 2 Comment directs: `workflows.py` (imports, steps), rules.json `costs.steps`, `test_runtime_growth.py`, `test_workflow_growth.py`'s `RUN_ORDER`, regenerated `docs/workflows.md` and `dashboard.html`. Three tests-phase expectations no implementation can meet: `test_a_forecast_run_of_the_example_reads_end_to_end` (the runner always adds `run_record` to `earlier`), `test_each_series_shows_the_methods_compared_with_their_scores` (the Example's series are under two years, so `forecasting` itself leaves STL out) and `test_the_report_links_the_guide_entry_of_each_method` (the entries reach `guide.html` only in 35; linking them anyway fails the Report checks' "guide link the page holds no entry for").
- Fix: outside Files, `test_runtime_growth.py`'s baseline test compares the sweep with `pytest.approx(1)` (forecast's sixth weight leaves it 1.0000000000000002) and a line over 96 is wrapped. `test_a_forecast_run_of_the_example_reads_end_to_end` was wrong: the runner adds `report.RUN_RECORD` after the steps for every Workflow, so it now expects `[*names, report.RUN_RECORD]`, still exact.
- Fix, left blocked: `test_each_series_shows_the_methods_compared_with_their_scores` fails in `forecasting.py`, not this ticket. The Example's series have 105 weeks, so they count as seasonal, but `_stl_ahead` fails to fit at some rolling origin, and `forecasting` warns "STL couldn't be fitted to these weeks". The implement note's "under two years" was wrong. Making STL fit is `forecasting.py`'s edit. `test_the_report_links_the_guide_entry_of_each_method` needs `guide.html` to hold the six entries, and the map gives that edit to 35 only.
- Review fixes: Standards 1-3 and the smells fixed: `steps_forecast.forecast_columns` is the one list of the section's columns (the step's check and the Report's Lineage links both call it); the Grouping column and the date range are plain `if`s, the range tested once; the scores name their sentences (`choice_line`, `confirmation_line`, `ahead_line`) instead of a positional `lines`; `forecasts` counts its series rather than `len(artifacts) // 3`; `found` renamed (`series`, `by_level`), `_series_html`/`_series_label` take `one`, `level_` is `interval`; the first series' length is named; `_clean_dataset_of` opens the Clean dataset for both steps. `grouping_column` stays `""` in the read table, since a table cell holds no None.
- Review answers (Spec): the beginner reader's report is the finish phase's to run and link, not a review fix; the time allowance is held by the stated `costs.steps` and the growth tests at the checkpoint's `--full`, not a ticket test; the STL and guide-link failures stay blocked on `forecasting.py` and ticket 35, as recorded above; the Summary's first-week lines, the read table and the rows-without-a-date line are the Report's ordinary Summary, Lineage-of-data and rows-dropped parts every Workflow's Report has, kept; dropping `objective.confidence` and `columns` follows from forecasting's fixed 80%/95% intervals and the forecast section naming its columns; three step titles hold read, series, cut, compare, score, forward as the tests check.
- Wording: the [beginner reader report](../reports/23-beginner-reader.md) (its scratchpad paths written as `<scratchpad>`). Fixed: the module docstring says a Grouping column of more than 8 levels gives its 7 with the most rows their own series and the rest one "Other"; the missing-column refusal says "columns" for more than one; `weekly_series`'s docstring names both refusals (no more than twice `horizon` weeks here, no year of Training in `forecasts`); the methods caption says MASE divides by seasonal naive's MAE across Training and Validation, so its own MASE need not be 1; the forward caption says n is the series' weeks; the Summary opens "The forecast Workflow made ..."; the read line says the held-out weeks are two separate blocks; the empirical intervals are said to be read from the Validation misses. Left for the user: the Summary's "Every interval here is a 95.0% interval" and "no claim"/"no test" lines (`report.py`); the count measure's wording, "are expected" with a singular subject, "no sign" at p near 0.06, "beat" on a near-tie, the "weekly pattern ... continues" line after a no-pattern finding and an undefined "known inputs" (`forecasting.py`); a caveat where interval coverage falls far below its level; why seasonal naive is kept over lower-scoring methods when no pattern is found; ETS's tenfold MAE on the Example; naming the levels in "Other"; "all rows" as the ungrouped series' name; "holds out twice" in rules.json's `horizon` meaning; the Rows dropped table naming steps by function name; the STL failure (forecasting.py) and guide links (35), already blocked.
- 2026-12-09, the maintainer: the two blocked tests. STL is refitted at every rolling origin, so `forecasting` now leaves it out (with a warning) where Training holds under two years, not only the series: the Example's 105 weeks compare three methods, and the methods test asks for the methods the series admits. The guide links pass once dev's regenerated `guide.html` is merged (guide.html is now regenerated by any ticket adding entries, the map's ownership line).

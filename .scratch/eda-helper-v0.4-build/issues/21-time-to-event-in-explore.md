# Time to event in explore's grid and Segments

Type: task
Status: open
Blocked by: 03, 07, 13, 18 (widened by the user, 2026-12-08)

## What to build

D39 Q18 and Q19 in explore, for a time-to-event Target:

- the grid's rows: Kaplan-Meier by level with the log-rank test for a category Predictor, a
  one-term Cox for a number Predictor, each with RMST's difference and the hazard ratio;
- the Segments and Confirmation read it; the views (curves, medians, shares at horizons) and
  the censoring sentence in the Report;
- the Target-kind dispatch 03 stubbed, filled.

## Files

- explore's grid and shared modules and their Report sections (from 01)
- eda_helper/segments_survival.py (stubbed and called by 02)
- tests for each

## Implements

D39 Q17 to Q19.

## Done when

- A synthetic churn run reads end to end, with censoring stated and the curves drawn.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


- 2026-12-09, maintainer: explore's Segments Report section now calls `segments.reading_lines_of` after each view's gaps chart (02's held-back call); the step side already gets the columns through `segment_table_of`. Fill your reading's `columns_of` and `report_lines_of` only.
- Tests phase: `tests/toolbox/test_steps_explore_time_to_event.py` pins the seam of a whole explore run (`prepared_study` of a synthetic churn table, planted north at half the rate and 1.5 times per 10 dollars of spend, then `go` to the end with a `{"start", "end"}` Target, Grouping by region): the grid step's ledger entries (log-rank for `region`, Cox for `monthly_spend`, both found, Cox's estimate near 1.5^0.1 per dollar) and claims (hazard ratio and restricted mean), the Report's ranked part linking `log-rank`, `cox`, `rmst`, its `time_to_event` part (Kaplan-Meier curves and guide link, north's share at 30, 90 and 365 days against the others, medians), the censoring sentence in counts, and the Segments part reading each `region = <level>` Segment in days or a share. All fail at the fixture today: readers outside explore still take `target` as a column name (`run.py:1404`, the Study overview; `predictions.py:155` from `run.write_take_away`; and 03's `comparing.py:96`, `report.py:1240`), then `steps_explore._targets_of` refuses. The new file needs its time in `tests/file_seconds.json` (`test_ci_shards`).
- Implement phase: a time-to-event Target now runs through explore. `steps_explore._targets_of` returns names, and `_time_to_event_of` / `_target_columns_of` / `_event_words_of` handle the dispatch. The profile's `target_type` is "time to event" with `time_to_event` holding its columns, and the follow-up by part is in `table:target-by-part`. The grid (`_time_to_event_grid_of`) gives log-rank per category and one-term Cox per number, each with the hazard ratio (the ledger estimate) and the restricted mean difference to 365 days (the ranking's effect in days), under Benjamini-Hochberg. It also writes `profile:follow-up`, `table:kaplan-meier` and `table:time-to-event-levels`, which the Report's new time-to-event part draws (censoring sentence, curves, horizon shares, medians). The Segments and Confirmation steps read the Grouping levels' Segments by follow-up (`segments_survival.segment_table_of`, with `columns_of`/`report_lines_of` filled). The models step fits nothing for this Target, so the Models and Leads parts each say so in one sentence. Choices the ticket left open: a category compares its levels with the longest and shortest restricted mean; a number compares the rows above its median with the rest; one row per Unit is followed; Segments are by Grouping level only, not by month; the horizon sentence puts the level most without the event first.
- Outside Files, made because the run can't read end to end without them (for the maintainer to check): `run.py` (4 sites), `comparing.py`, `report.py` and `run_plan.py` (`_Roles.time_to_event`, `_role_columns`, `_role_of`) now read the Target through `target_name` and the Target's columns. `steps_explore_models.py` returns early for a time-to-event Target, which 26 fills. `survival.py` gains `Durations.at`. `steps_explore_segments.py`, `steps_explore_confirmation.py` and `report_explore_segments.py`/`_confirmation.py` (02's) dispatch on the kind. `tests/file_seconds.json` holds the new file's measured time. In the tests phase's file I removed an unused import and three long rule lines (lint only).
- Left for review: the Report draws the Kaplan-Meier chart with a counts-only `Durations` stand-in, since `charts_time.kaplan_meier_chart` reads only its counts; a counts seam there would be cleaner. The Summary's opening still says the last step "opened the Confirmation part to score the models chosen", which a time-to-event-only run doesn't do.
- Review fixes: the grid now reads each category's levels once (`_time_to_event_grid_of` dispatches to `_log_rank_test_of` / `_cox_test_of`, neither returning None, and hands the levels to `_follow_up_artifacts_of`, renamed from `_time_to_event_views_of`); every Unit is `None` in a Curve's `group` throughout, turned into "" or "every Unit" by an `if` at the tables (and in `report_explore_grid`'s chart); the claim's note and warning are joined once; the six median and restricted mean figures come from one `segments_survival.figures_of`, and "the first 365 days" from `segments_survival.RESTRICTED_SPAN` (grid, Segments step, Segment sentence; the grid's note now says "days"); the profile's types and `report_lines_of` are built with `if`s; the `LATER_PARTS` comment no longer names 0.4; the Summary's opening says the last step read the Segments' follow-up on the Confirmation part when every Target is time to event (`report_explore_opening.py`, an explore Report section).
- Review, declined: Primitive Obsession on the profile dict and the repeated `time_to_event is None` switches are the shape every explore step reads its profile in; a typed Target kind is a refactor across explore beyond this ticket, left for the maintainer. Data Clumps: the grid helpers now take `drawn` in place of `(columns, profile)`, the rest is one call deep. Segment-level curves and horizon shares: the Segments read by median and restricted mean, as the implement phase chose; the curves and shares by level are in the time-to-event part. Shotgun Surgery and the counts-only `Durations` stand-in stay for the maintainer, as noted above.
- Review, open for finish: the beginner reader hasn't run on the new Report wording (time-to-event part, Models and Leads sentences, Segment sentences, the Summary's opening); its report must be linked here before the ticket closes.
- Wording phase: the beginner reader's report is [reports/21-beginner-reader.md](../reports/21-beginner-reader.md) (its absolute paths written as `<user folder>` and `<scratchpad>`). Fixed here: the duration form's event words ("been marked churned", not "had the event churned", stop 10); a Segment's restricted mean reads "days on average before they had <event>", not "without it"; the medians list drops the comma inside each item (stop 9); the effect-size chart's unit is "days" for a time-to-event Target (stop 4); the Models part says "no predictive model" beside the Cox models (stop 5); the time-to-event part's opening no longer leaves a double space when there are no warnings (stop 13); the Segments intro names "naive" and "overall" again (stop 14). Left for the user, since each changes what a sentence claims: the "standardized" columns holding the hazard ratio (stop 1); explaining the median split and the picked pair, and the picked pair's interval and omnibus p-value (stops 2, 3); the unnamed "Effect: estimate" (stop 3); "every interval resamples whole Units" (stop 8); the models wording in Collinearity, Summary, Run summary (stops 6, 7, 20); the Confirmation re-reading (stop 15); the guide's claims in log-rank.md, cox.md and rmst.md (outside Files); "at west" and % on intervals in `survival.share_at_horizon_sentence` (stop 11, pinned by test_survival); the twin file names (12), days-followed columns (17), "less" (18, the house word for a difference) and the quantiles/association lines (19).

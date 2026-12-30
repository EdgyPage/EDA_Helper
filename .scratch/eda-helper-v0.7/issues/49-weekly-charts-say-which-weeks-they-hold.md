# 49 · Weekly charts that say which weeks they hold, and flag every point

Type: task
Status: resolved
Blocked by: 39

From [the reading of 0.6's finished Reports](../../eda-helper-v0.6/reports/41-what-the-reading-found.md): describe 1 to 7 and 11, explore's other pages 2, 9, 10 and 14. It touches no part of the search, so it can be built beside 40.

## What to build

**Checked in the code by the maintainer, 2026-12-30.** `suite_control_charts.i_mr_chart` takes each value's distance from the one before, whatever the time between them. The example's charts hold 62 of 103 weeks, since describe and explore read only Training, and 29 of the 61
moving ranges jump a gap. The limits rest on them. `chart_table_of` reads the first panel's signals alone, so a moving range past its limit is never flagged: 21 in describe's 14 charts.

- **A moving range is taken only between weeks next to each other.** The first week after a gap has none. Sigma is the mean of those left. Fewer than a stated number of them: no limits, and the page says so.
- **The run rules don't run across a gap either.** Rules 2 to 4 read points in a row, and a gap ends the row.
- **The page says** how many weeks the chart holds of how many in the span, why the others are missing (the Split's Validation and Confirmation weeks), and draws the gap as a gap.
- **Each panel's signals are flagged,** in the table and on the graph. A sentence that no week lies outside its limits says which panel it means.
- A column that counts days since a first date isn't a process measure: no chart, and the page says why.
- **Capability:** a page that asks whether the process is capable says what was measured, or that no specification was given and so nothing could be.
- Describe says how many Training rows it read, and why the rest weren't (the Split left them out). "Every row" isn't said where a column's missing rows were left out of a fit.
- "The log holds no row that leaves out a column" is said only where that is so.
- "i_mr" is written in words. A year has no decimal.

**A chart by any subgroup that isn't a week** keeps today's behaviour: the caller says what makes two subgroups neighbours.

## Files

`suite_control_charts.py`, `capability.py`, `steps_describe.py`, `steps_describe_run_log.py`, `steps_explore_control_charts.py`, `steps_periods.py`, `charts_findings.py`, `report_describe*.py`, `report_explore_control_charts.py`, `report_periods_weeks.py`, `report_decided.py`,
`replay_describe.py`, `replay_periods.py`, their tests, the guide's entries on control charts, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: no gap (limits as today, to the last digit); one gap; a gap after every week; a moving range past its limit; a rule that would have run across a gap; a date-count column; no specification; a subgroup that isn't a week.
- Against a hand calculation on 12 weeks with a gap.
- The Replay script draws the same limits and flags the same points.
- The example's figures before and after are here: weeks flagged for each column, and each sigma.
- The beginner reader has read the changed sentences.

## Comments

- **Tests phase.** The tests pin these seams. `test_suite_control_charts.py`, through `weekly_chart_of`, `i_mr_chart` and `chart_table_of`: no gap, one gap (the hand calculation), a gap after every week, the fewest moving ranges, a flagged moving range, rules 2 to 4 across a gap, batches that aren't weeks. `test_capability.py`: the weeks flagged. `test_charts_findings.py`: the gap drawn, and no limits. `test_report_describe.py`'s `loads` run and `test_report_explore_control_charts.py`'s `held_out_part`: what the pages say. `test_steps_periods.py`: a week with no rows. `test_drift.py`: the year. `test_report_describe.py` also holds the Replay's table to the run's.
- **Names the tests fix.** `i_mr_chart(..., step=7)` says how far apart two neighbours' labels lie, and with no `step` each subgroup is the neighbour of the one before. `FEWEST_MOVING_RANGES` (10 or fewer, for the hand calculation) is the stated number. The table keeps `western_electric_1` for the first panel and adds `moving range western_electric_1`. A chart's notes say "12 of the 15 weeks" and "no limits"; the span runs from the first week held to the last. `test_the_caller_says_...` and `test_weeks_with_no_gap_...` guard today's behaviour, and the second passes already.
- Outside Files: `test_describe_run_log.py` expected the caption's "on the i_mr chart", and now expects the name in words. The year's decimal comes from `drift.psi_between_years`, where a missing date makes the years floats, so its fix is a small edit in `drift.py`, which isn't in Files.
- **Implement phase.** `i_mr_chart` takes the moving ranges and reads the run rules between gaps, `chart_of_weeks` adds each week's place and the note of how many weeks, and `missing_weeks_sentence` says why the others are missing, counted from the dataset's own rows. Choices left open: `FEWEST_MOVING_RANGES` is 8 (sigma from fewer is often a third or more out), for weekly charts with or without a gap; every run rule named is flagged for both panels; a missing week is said to be the Split's only where its rows are there and weren't read; periods leaves out a count of days too, and its p, np, c and u charts also show gaps; `CONTROL_CHART_WORDS` now begins in lower case, to be read inside a sentence.
- Outside Files, each needed: `drift.py` (the year's decimal); `run_log/actions.py` (`unusual_rows_marked` gains `rows_left_out`, which the page of decisions reads to know rows were left out); `report_periods.py` (a caller of `_week_by_week_html`, which now takes the Study folder); `docs/guide/*.md`'s page `eda_helper/guide.html`, built again.
- `replay_describe.py` and `replay_periods.py` needed no change: the Replay script calls `weekly_chart_of` itself.
- **Fix phase.** `steps_describe.py`'s two shared helpers start with an underscore, as a steps file's helpers do. The missing-week test reads its table with `packet_rows`, not `pd.read_csv`, which the offline policy refuses; its assertions are the same. Outside Files: `tests/toolbox/replayed_estimates.py` lists `unusual_rows_marked`'s new `rows_left_out` as taken as given, beside `rows_scored`.
- **The example's figures,** worked out from the weekly means of 0.6.0's published `run-describe-orders-1` (62 of 103 weeks; 32 moving ranges between neighbours, of 61 before):

  | Column | Sigma before | Sigma after | Weeks beyond, before | after | Moving ranges beyond, before | after |
  |---|---|---|---|---|---|---|
  | billing_date_days_since_first | 10.17 | no chart | 55 | no chart | 0 | no chart |
  | distance_km | 0.7732 | 0.7171 | 0 | 1 | 1 | 0 |
  | distance_km_log | 0.042 | 0.04087 | 0 | 0 | 1 | 0 |
  | distance_km_was_missing | 0.007936 | 0.007676 | 0 | 0 | 1 | 0 |
  | fuel_cost | 0.1672 | 0.1575 | 0 | 0 | 1 | 0 |
  | fuel_cost_log | 0.04527 | 0.04358 | 0 | 0 | 1 | 0 |
  | items | 0.1914 | 0.1181 | 27 | 38 | 5 | 2 |
  | late | 0.04969 | 0.04336 | 2 | 5 | 0 | 1 |
  | late_was_missing | 0.009625 | 0.008141 | 0 | 1 | 0 | 0 |
  | order_date_days_since_first | 10.36 | no chart | 56 | no chart | 0 | no chart |
  | order_value | 30.61 | 21.9 | 23 | 31 | 4 | 1 |
  | order_value_log | 0.1346 | 0.09354 | 30 | 37 | 5 | 1 |
  | travel_minutes | 1.264 | 1.204 | 0 | 0 | 1 | 0 |
  | travel_minutes_log | 0.04281 | 0.04269 | 0 | 0 | 1 | 0 |

- **Review fixes.** Fixed: the minimum of 8 moving ranges now applies only to a chart with gaps, so a short weekly chart with no gap keeps 0.6's limits (this replaces the implement phase's choice); explore's "Distributions fitted to" captions count only the rows with a value; the two values that could be None are read with an `if` and a default of `()`; Periods reads its Lineage with `folder_lineage`; `day_counts_of` is now `day_count_columns_of`, `day_counts_asked` is `_uncharted_day_counts`, and `said_why` is `why`; the missing weeks are counted without the empty slice; the guide's day-count paragraph stands alone.
- Outside Files: `steps_explore_distributions.py`, whose fit caption is the one the ticket says must not read "every row"; `eda_helper/guide.html`, built again.
- Declined: one function for the three lists of day counts. All three ask `day_count_columns_of` which columns count days, and differ only in which columns each page would have charted.
- Declined: a helper for the singular and plural verbs. The Toolbox writes such a verb in place wherever a count needs one.
- Declined here: `CHANGES.md` naming 0.7.0 while `version.txt` says 0.6.0. The version is the user's to raise, at the release.
- Left undone: the effect-size graph's "none left out" (the reading's explore 10). The mend passes the rows read from `report_explore_grid.py`, which is in ticket 50's Files, not this one's.
- **Wording phase.** The beginner reader's report is [reports/49-beginner-reader.md](../reports/49-beginner-reader.md), its absolute path written as `<user folder>`. Fixed: stops 1 to 8, 11 to 14, 16 and 17. A flagged moving range is explained above its weeks; a weekly chart with no missing value says "Every row read has a value." (`charts_findings.no_value_sentence`); describe's opening names the selected rows and points to Data quality; describe's note on capability now follows its charts, as explore's does; periods' caption reads its limits only where the chart has some.
- Left as they are: how many weeks each part of the Split holds, and whether a jump goes up or down (stops 4 and 1), which are new content; the three places that say a chart has no limits (9), since each is read apart; `western_electric_1` (10), a name the tests fix.
- For the user, since a fix changes a claim: stop 15 and the reader's "Sentences that claim more than their numbers show".
- Outside Files: `eda_helper/guide.html`, built again.
- **Fix phase, second.** Outside Files: `test_report_explore.py`'s weekly chart test expected "spread: the week of", and now expects "spread: the mean of the week of", since a week can now be flagged for its mean or its moving range.

## Rows for the one-function table

| Task | Function (tickets) |
|---|---|
| The columns that count the days since a date's first, by a Lineage | `suite_control_charts.day_count_columns_of` (0.7's 49) |
| How many weeks after the first each week is | `suite_control_charts.week_places` (0.7's 49) |
| A control chart whose subgroups are weeks, with their dates, places and how many it holds | `suite_control_charts.chart_of_weeks` (0.7's 49) |
| Why weeks are missing from a weekly chart, as a sentence | `suite_control_charts.missing_weeks_sentence` (0.7's 49) |
| The column of a chart's table that holds a run rule's flags for a panel | `suite_control_charts.flag_column_of` (0.7's 49) |
| A control chart's rows with no value, as a sentence | `charts_findings.no_value_sentence` (0.7's 49) |
| Why a count of days has no weekly chart, on a page | `report_explore_control_charts.day_counts_html` (0.7's 49) |
| A weekly control chart as its table Artifact, describe's or explore's | `steps_describe._weekly_chart_artifact` (0.7's 49) |
| The weeks a dataset's rows fall in, read or kept back by the Split | `steps_describe._weeks_by_part_of` (0.7's 49) |
| The rows a distribution fit read, in a caption | `steps_describe._fitted_on_text` (0.7's 49) |

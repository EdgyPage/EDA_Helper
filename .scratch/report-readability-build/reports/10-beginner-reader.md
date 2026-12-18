Beginner reader's report for ticket 10 (forecast and periods: findings, Headlines and graphs), worktree: the ticket's build worktree, diff against 1cfaa41.

**What I read.** The diff touches only three files: `eda_helper/report_forecast.py`, `report_periods.py` and `report_periods_searches.py`. None of them is in the cheat sheet (the 14 names in `eda_helper/__init__.py`), and no public docstring, notebook text or Statistics guide entry changed. So what a user sees is the Report. I got the Reports by running the ticket's two test files with `--basetemp` pointed at the scratchpad (all tests passed) and pulling the visible text out of the pages:
- forecast `example` (2 series): `<scratchpad>/rrb10/popen-gw1/example0/study/practice/run-forecast-weekly-1/`
- forecast `noisy` (8 series by site): `<scratchpad>/rrb10/popen-gw1/noisy0/study/run-forecast-by-site-1/`
- periods `planted` and `flat`: `<scratchpad>/rrb10/popen-gw0/planted0/...` and `.../flat0/study/run-periods-shifts-1/`

I also read the guide entries these new sentences lean on, `docs/guide/rolling-origin.md` and `docs/guide/block-bootstrap.md`. I didn't open `CONTEXT.md`, so there are no glossary stops.

## Stops

**F1. Forecast overview: "95%" banner above 80% findings.** Stuck.
- The overview's banner says: "Every interval here is a 95% interval. Hypothesis tests are judged at 5%." (written by `report.py:1054`).
- Right under it, every Principal finding says "(80% interval 21,927 to 40,609)". The `noisy` Report does the same.
- I expected the banner to state the level the page uses. I couldn't tell which statement was wrong, and wondered whether "80%" was a typo. I had to go to the forecast_results page, which says 80% and 95% bands, to settle it.
- The new findings (`report_forecast.py:43` `STATED_LEVEL = 80`) cause this. The banner itself is the shared overview's.

**F2. "Mean" on charts of weekly sums.** Stuck.
- The table says: "Each week's order_value (the sum of the week's rows)". The new graph `graph:weeks-order_value` is titled "Mean order_value by week of order_date", and its How we know says "each point the mean of its week's rows".
- The chart data under it has the columns `rows | mean` with `rows = 1` in every row.
- The forecast-parts graphs on model_selection do the same: "Mean order_value by week of order_date, by part."
- My questions: is the forecast a sum or a mean? Is the chart showing something other than the table?
- `items` really is a mean ("how: mean"), so the title is right for one measure and wrong for the other.
- Source: the chart's own title and method, `charts_findings.py:1411` and `:1444`, reached through `report_forecast.py` `_weekly_chart`.

**F3. Forecast's "why so few" line.** A reread.
- It says: "Only 2 of this run's results came with both a number and its interval, so it has 2 Principal findings, not the usual 3 to 5."
- The forecast table has 13 or more weeks ahead, each with a number and two intervals. The real reason is one finding per series, and only 2 series.
- I went back to check whether results were missing or had failed.
- Periods' `flat` has the same problem: "none of its results came with both a number and its interval". The actual reason is that no Period was kept.

**F4. "Not checked" next to a check.** A reread.
- The finding reads: "Not checked: the week ahead hasn't happened yet; of the 13 Confirmation weeks held back to check seasonal naive, 6 fell inside its 80% interval." (`report_forecast.py:92`)
- The label says not checked, then the same sentence gives a check result. I had to work out that "not checked" means this one future week, while the 6 of 13 is about the method.

**F5. Periods: the Principal findings never mention the Target.** Stuck.
- The run's Objective is `staffing`, but all 5 overview findings are about Predictors: "The median of the weekly medians of volume, Period 2 minus Period 1: higher by 1.457 …" and "The median of the weekly shares of store of channel …".
- My questions: is volume an outcome? Why does a staffing study lead with volume?
- The only clue is in the table id ("…-staffing"). I only understood it after reading change_detection's opening paragraph: Periods are found from Predictors, so of course the Predictors change between them.
- On top of that, a finding about a change measured on the same weeks that found it is close to circular. The caveat says so, but the result still leads the Report.

**F6. Periods: two of the five findings have intervals that hold zero.** A reread.
- Findings 4 and 5 read "0.00 (95% interval −0.01 to 0.07), an interval that holds zero, so no direction is clear" and "−0.0119 (95% interval −0.0714 to 0.0595)…".
- I expected "Principal" findings to be the clearest results, not ones with no direction.
- All 5 slots come from the first search (every row). The site = north search's larger change (3.085) never reaches the overview.

**F7. Signs and decimals in the periods findings.** A moment each.
- "lower by 1.005 (95% interval 0.888 to 1.084)" gives a negative change with a positive interval. The next finding writes "−0.0119 (95% interval −0.0714 to 0.0595)" with signs.
- "0.00 (… −0.01 to 0.07)" has 2 decimals beside "−0.0119" with 4, for the same kind of share.
- "1.38 (95% interval 1.30 to 1.69)" sits beside "1.457 (1.317 to 1.578)".
- No unit is given for volume.

**F8. "The median of the weekly shares of store of channel".** A reread. I had to work out that "store" is a level of the column `channel`.

**F9. Periods section headings are now Headlines.** A reread.
- In `change_detection.html` the section's `<h2>` is now the whole claim, ending "See the table "table:in-sample-effects-clean-shifts-1-shift_date-staffing"."
- The "every row" and "site = north" sections get the same heading apart from the number (1.457 and 3.085). Only the "Every row" / "At site = north" line under each tells them apart.
- The south section, whose Periods weren't kept, keeps its old label, so the headings on one page come in two styles.
- The heading also drops the in-sample caveat: it is stated flat, and the "optimistic" caveat comes paragraphs later.

**F10. The periods effects graph's title and Source line.** A reread.
- The title is "Effect size by Predictor", but the graph shows one Predictor (volume) across Period pairs. The overview's channel findings are never drawn.
- To a Green Belt reader, "Effect size" suggests a standardized size, yet the caption says "in its own units".
- The Source line lists "columns: Period 2 minus Period 1, Period 3 minus Period 2, Period 4 minus Period 3". Those aren't columns.
- The Source line says "drawn by the held_out_tests step", but the graph is the in-sample one.
- It gives "n = 2,184", while its table gives "n = 4,368". The note "n is the most rows behind one effect" explains this, but only after a reread.

**F11. Forecast's confirmation page draws the forecast, not the check.** A moment, close to a reread.
- The page asks "How accurately did the selected method predict unseen weeks?". Its graph `graph:forecast-checked-*` is the same forward forecast chart as forecast_results.
- I expected to see the held-out Confirmation weeks against what the method predicted for them. Only the caption's "6 of 13 fell inside the 80% band" speaks to the check.

**F12. Period comparisons graph.** A reread.
- The caption: "Each bar counts the rows in one Period of period_staffing, or outside them, that its Target's percentiles in the table rest on." (`report_periods.py:176`)
- The page asks how outcomes compare across Periods. The graph shows only row counts, not staffing by Period, so the comparison the page is about isn't drawn.

**F13. Forecast `noisy`: 5 of 8 series in the overview, with no word on the rest.** A moment.
- The overview shows north, south, east, west and central. Harbour, valley and "Other (2 levels)" appear only on the Topic pages.
- Nothing says these 5 are a cut, or what decided which 5.
- The same STL/ARIMA warning repeats under all 5 findings.

**F14. The same interval at two precisions.** A moment.
- The Headline says "20 (80% interval 14 to 26)". The body sentence right under it says "expected between 14.13 and 25.87 (80%)". I checked that they are the same interval.

**F15. Forecast `noisy` weekly graph counts.** A moment.
- "drawn from 800 weeks … n = 800" on a series that is 100 weeks long. The 800 is 8 series × 100.

**F16. Recurrence's "nothing to draw" reason.** A moment.
- For site = south the body says "No recurring Period is proposed. The years found different numbers of Periods."
- The note under it gives a different reason: "No change from one Period to the next was measured with an interval on a held-out year, so there is nothing to draw." (`report_periods.py:190`)
- In `planted`, every recurrence section draws nothing.

**F17. Partial last week in the forecast graphs.** A moment.
- The weekly table's last row is "2025-12-29, 81,253", only three days of data (the data end 2025-12-31). The new graphs draw it as a sharp drop inside Confirmation.
- Periods' graphs leave such a week out and say so ("Left out, cut by the data's first or last date"). Forecast's don't.

**F18. Captions with a series label pasted in.** A moment.
- "Each point is one week's order_value, north, weeks running from Monday to Sunday" (`report_forecast.py:234`) reads awkwardly.

## Sentences that claim more than their numbers show

1. "The expected order_value in the week of 2026-01-05: 31,268 (80% interval 21,927 to 40,609)." The same sentence reports only 6 of 13 Confirmation weeks inside that interval, about 46% against a stated 80%. It is still called an "80% interval", with no warning that it held about half the time.
2. The forecast chart caption: "the bands, its 80% and 95% intervals, are where each week ahead is expected to fall 80% and 95% of the time." That is said flat, immediately before "6 of 13 fell inside the 80% band" (pre-existing chart text, now also attached to the Headline).
3. The periods Headline used as the section heading: "The median of the weekly medians of volume, Period 2 minus Period 1: higher by 1.457 (95% interval 1.317 to 1.578)." It is stated without its in-sample caveat. The caveat ("optimistic: likely further from zero, and its interval narrower") comes only further down the section.
4. "Every interval here is a 95% interval." This is false on forecast's overview, where every finding is an 80% interval.
5. "Only 2 of this run's results came with both a number and its interval". It understates what the run produced; see F3.
6. No sentence in the two guide entries I read overclaims. rolling-origin.md even notes that "a coverage of 9 of 13 weeks is itself uncertain by a few weeks either way". The Report doesn't carry that across to its 6 of 13.

## The three costliest stops

1. **F1**: the 95% banner over 80% findings on forecast's overview. A direct contradiction on the first screen.
2. **F2**: weekly sums titled and described as means in every new forecast weekly graph. It makes me doubt what is being forecast.
3. **F5**, with F6: periods' Principal findings are 5 in-sample Predictor changes, two of them with no clear direction, and none mentions the Target. I couldn't see why these lead a staffing study without reading the change_detection page.

# Forecast and periods: findings, Headlines and graphs

Type: task
Status: resolved
Blocked by: 02

## What to build

As 07, for forecast and periods. All four forecast Topics draw no graph today; each gets
its essential one. A claim that applies a rule states its result, the count and the base
("the 1% most unusual: 197 of 19,665 scored", 12's round 2 rule).

## Files

- eda_helper/report_forecast.py
- eda_helper/report_periods.py
- eda_helper/report_periods_*.py
- tests for each, its Workflow's Report tests among them (`tests/toolbox/test_report_<workflow>.py`), where it adds
  `report_checks.principal_findings_problems_in` on its overview, passing

## Implements

D04, D06, D41, D43 ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- The shared check passes on forecast's and periods' Reports, in a test this ticket adds to its own Report tests.
- The beginner reader reads the new sentences; its report is linked here.
- The Definition of done.

## Comments

- 2026-12-17, maintainer: D45 makes what leads a Report one seam. Pick this Workflow's
  Principal findings in one function named `_principal_findings` in its Report code, and read
  the count rule from `report_claims.FEWEST_FINDINGS` and `MOST_FINDINGS`, never a number of
  its own. D44: 1 or 2 findings are shown; the overview writes the line saying why.
- 2026-12-17, tests phase: `test_report_forecast.py` and `test_report_periods.py` (each a "Principal findings, Headlines and each Topic's essential graph" block, using `test_report_describe`'s `sections_of`, `headlines_not_drawn_in` and `topic_pages_without_a_figure`, as prepare's tests do) pin, through `report_forecast.forecast_report` / `workflows.PERIODS.report`, each Topic's renderers and the published pages: every Principal finding is a `report.Finding` worded by `report_claims.finding_text` (forecast's example, periods' `planted`); the overview passes `report_checks.principal_findings_problems_in` (forecast's example and noisy, never `NO_FINDINGS`, noisy's 8 series being more than `MOST_FINDINGS`; periods' `planted` and `flat`, which may say none); every Topic page draws a figure or says it has nothing to draw, and each of forecast's four Topics draws a figure of its own; every `forecast_results` section has a Headline, and every Headline's number and interval are in its own section's `graph` (periods' `planted` has at least one Headline). All 12 fail today on the missing behaviour (WrittenFindings, no figures on forecast's four and periods' `period_comparisons`/`recurrence_and_validation` pages, no Headlines). Rule claims' count and base were already pinned (forecast's "N of M held-out weeks fell inside the 80% interval", periods' "N of its M weeks lie beyond the limits"), so none is added. For the builder: with at most 5 findings, forecast's `test_both_routes_reach_each_series_once` (8 series reached by the overview's routes) and `test_second_page_finding_carries_its_linked_evidence` (`plan.findings[1]` is the second series) read the routes and findings this ticket changes. Periods' `inputs_of(written)` is the existing publish test's loop, made a helper.
- 2026-12-17, implement phase: forecast's `_principal_findings` states each series' first week ahead, in forecast's order, at most `MOST_FINDINGS`, as a `report.Finding` with its 80% interval (`STATED_LEVEL`, the interval forecast's sentence and Confirmation count use; forecast has no run level), `not_checked` with "of the M Confirmation weeks held back to check <kept>, K fell inside its 80% interval" as its reason; each `forecast_results` section takes that claim as its Headline. Graphs: temporal_structure draws each measure's weeks (`weekly_line_chart`, a line per series), model_selection each series' weeks by Split part, forecast_results each series' `forecast_chart` (caption states the Headline), and confirmation the same forecast chart under its own id (`graph:forecast-checked-*`; evidence keys must be unique per page), since no chart of the methods' Validation scores exists. Periods' `_principal_findings` are each every-row search's in-sample Period-to-Period changes whose interval was measured and holds its estimate (`report_periods_searches.effect_findings`, difference claims, `not_checked`: the same weeks found the Periods), at most `MOST_FINDINGS`; held-out changes aren't findings. Each `change-<search>` section leads with its first change and draws that Predictor's changes (`effects_figure`, `effect_sizes_chart`); recurrence sections draw the held-out changes; period comparisons draw rows by Period (`_counts_figure`); empty sections, and segments_and_leads with no Grouping column, say they have nothing to draw. Routine edit: `test_report_forecast.py`'s `test_both_routes_reach_each_series_once` became `test_both_routes_reach_each_leading_series_once`, reaching the `MOST_FINDINGS` series the overview leads with, not all 8.
- 2026-12-17, review fixes: fixed: decision citations and "seam" wording out of both `_principal_findings` docstrings; the `or` default in `recurrence_and_validation` is an `if`; `_ahead_finding` reads the forward table once, names its interval with `report_claims.interval_words`, and takes its group from `_group_of`; the `Forecast` rebuild is its own `_forecast_of` (coverage over `forecasting.LEVELS`, the saved lines and the methods without `kept`, not filler), its missing scores through `_number_of`; `_forecast_figure` captions through `_with_caption`; one `_series_weeks` and one `_lines_by` serve the weeks and parts figures; `_change_what` is `_change_text_of`; `effects_figure` draws the first measured change's Predictor, which the Headline always is, so it no longer matches on a sentence's wording; `own`/`drawn` renamed; captions built by f-strings, not `+`.
- Declined, standards: `STATED_LEVEL` stays the integer 80 since it keys forecast's saved columns (`lower_80`, `inside_80`) as `forecasting.LEVELS` does; its text goes through `interval_words`. The overview and `forecast_results` each build a series' Finding from the same pure `_ahead_finding`; caching it would thread state between Topics for no saving worth it. `effects_figure` returns "" for nothing drawn, and `segments_and_leads` starts from "", because "" is `Section.graph`'s and `Part.graph`'s own "no graph". `in_sample_effects_id`/`held_out_effects_id` are periods' own two ids, not a recurring Toolbox task, so no one-function-table row. No new scaling test: every figure is one per series, search or Predictor already tabled, and draws only rows those tables hold.
- Declined, spec: the periods rule claim ("N of its M weeks lie beyond the limits", count and base) still leads each `change_detection` section; the overview leads with number-and-interval claims (D04), which a rule claim is not. The first search filling all `MOST_FINDINGS` slots is the order the searches ran; spreading them across Targets is a choice of what leads, the maintainer's. `test_both_routes_reach_each_leading_series_once` narrows with the overview, which now leads with at most `MOST_FINDINGS` series; each series' own sections are still reached from its Topic pages. Forecast's `confirmation` redraws the forecast chart by design (implement-phase note). The beginner reader's report is the finish phase's, still open.
- 2026-12-17, wording phase: the beginner reader's report is
  [reports/10-beginner-reader.md](../reports/10-beginner-reader.md) (saved verbatim but for its
  scratchpad and worktree paths, written as `<scratchpad>` and "the ticket's build worktree"; its
  elided scratchpad paths, which the local-path test refuses, also as `<scratchpad>`).
  Fixed its wording stops: F4 (the not-checked reason says the week ahead hasn't happened, then
  "The method was checked instead: of the M Confirmation weeks ..."), F8 (a level's shares read
  "the weekly shares of store in channel"), F15 (the grouped weekly graph's Source line counts
  "weekly values", not weeks) and F18 (the parts graph's caption reads "order_value at north").
  Left for the user, as they change what a sentence claims or what a page shows, or sit outside
  Files: F1 (`report.py`'s level banner), F2 (`charts_findings.weekly_line_chart`'s "Mean"
  title, axis and method), F3 (`report_claims`' why-so-few line), F5 and F6 (what leads), F7
  (`report_claims`' signs and decimals), F9 (Headlines as headings), F10 (`effect_sizes_chart`'s
  title and Source line), F11, F12, F13, F14 (the step's `ahead_line`), F16, F17, and the
  "claim more than their numbers show" items.

# periods' Report

Type: task
Status: resolved
Blocked by: 23, 24, 38, 42

## What to build

The Report function ticket 01 stubbed in `eda_helper/report_periods.py`, in ticket 38's shell,
timeline strip first: the Periods on a timeline (the week starting Monday stated, since the
calendar is unknown); each Predictor's quantile bands per Period; the week-by-week distance
heatmap with the runner-up count of Periods; the held-out test that they differ, in-sample effect
sizes labelled optimistic; recurring and day-of-week groups with their labels; each Target's
distribution per Period; the naive Grouping column × week grid with each group's size and its
Leads; calendar effects the data can't explain named plainly.

## Files

- `eda_helper/report_periods.py`
- `tests/toolbox/test_report_periods.py`

## Implements

v1-20 Q63 (the grain stated), Q64, Q67 (the Report, timeline strip first), Q111 (labels);
v1-12 (runner-up shown; in-sample labelled optimistic); v1-20 Q25 comment and Q34 comment;
v1-18 (the Article).

## Done when

- Tests hold, on a Report from ticket 42's steps: `report_checks.py` passes; the timeline strip
  comes first; a two-year recurring Period carries "seen in both years, not tested on a held-out
  year" and is never primary.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The Report is what a user
  sees: the beginner reader reads it.

## Comments

- **From build 16 (finding Periods, `430aa49`):** v1-12's "STL as context only" was not built; the trend is shown through `TimeTable.medians`. If the Report wants an STL panel, it is this ticket's choice (`statsmodels.tsa.seasonal.STL` exists at the floor).

- **From build 36 (Leads, `636ab67`):** show `gap_closed_by_columns` beside a Lead and each data problem; the beginner reader wanted the share closed visible, since the sentence states "No column we have explains the gap" without it.

- **From build 24 (findings graphs, `391f3ff`):**
  `period_timeline_chart` first, then `distance_heatmap_chart`.

- **From build 38 (the Report shell, `fef9fa3`):** build `method_entries` from the suite tables' `guide_entry`; a method missing from it shows unlinked and fails the checks. 46's timeline and 47's graph go in `report_page(opening=...)`. Pass each graph module's `CSS` whole; the shell writes each piece once.

- **From build 29 (testing Periods, `e943d37`):**
  each test's `sentence(s)` as written; `IN_SAMPLE` or `HELD_OUT` beside every effect; an effect's `n` is rows but its interval rests on `weeks_or_days`, so show both (the beginner reader's costliest stop); a held-out effect has `p_value` and `adjusted_p_value`; a two-year recurring Period is `exploratory_only`, never primary. Link the `block-permutation-test` and `held-out-year-test` entries.

- **From build 42 (periods steps, `95910ab`):**
  Artifacts: `plan:period-searches` (`{"searches": [...]}`, each with
  `key`), `table:dated-data`, `table:grid-<dataset>-<date>-<column>`,
  `table:leads-<dataset>-<target>-<column>`, `table:segment-misses-...`,
  `table:distances-<key>`, `table:bands-<key>`, `table:control-chart-<dataset>-<date>-<predictor>-<chart>`,
  `table:period-search-<key>`, `test:recurring-<key>`, `test:day-groups-found-<key>`,
  `test:timeline-<key>` (with `periods`, the kept labels), `table:in-sample-effects-<key>`,
  `test:recurring-test-<key>`, `table:held-out-effects-<key>`, `test:day-groups-<key>`,
  `table:period-columns` (one row per search, its sentence and columns proposed) and
  `table:targets-by-period-<column>`.

- **Review (code-review, two axes, on Sonnet):**
  - Standards: `_run_lineage_of` is a third copy of the run's Lineage (`run.py`,
    `report_prepare.py`): answered, since `run.py` is another ticket's file in this wave;
    handed to 06/44 below. Fixed: `HELD_OUT` from `period_tests` now labels held-out effects
    (no hand-written label), the label is passed in rather than read from the Artifact id; the
    Run plan step is `run_plan.STEP`, not a string; an every-row search's Segment no longer
    adds "None" to the data names; `weeks_or_days` is named as the table's column. Answered:
    the TimeTable is rebuilt per part of a search (cheap: two small tables and a caption); the
    empty `quantiles`, `scales` and the like are never read by the two charts that take it; the
    Artifact ids are spelled where read, as 44 does.
  - Spec: fixed the held-out label (above). Answered: each Target per Period is the
    `table:targets-by-period-*` table 42 writes, only once a Period column is accepted
    (periods is Target-blind before then), and the page says so; `p_value`,
    `adjusted_p_value` and `gap_closed_by_columns` show as the tables' columns; calendar
    effects are named by a stated rule (a run of under 3 weeks beyond the I-MR chart's limits,
    whose moving range flags the jump in and out) because "beyond the limits" alone named seven
    or more ordinary weeks on every planted Study; the "What periods searched" and "Each
    Predictor week by week" sections carry 42's Run plan, dated data and control charts, which
    every Artifact must be shown for.
- **Beginner reader:** `.scratch/eda-helper-v1-build/reports/46-beginner-reader.md`. Fixed
  here: the Leads intro now says plainly that only a periods run on three or more years raises
  no Lead; each control chart says how many of its weeks lie beyond its limits and what many
  mean; the Summary no longer repeats a not-kept test's sentence above its own claim. The rest
  is handed on below.

### For other tickets

- **42 (periods steps):** (1) `period_tests.recurring_test`'s `holds` is a numpy bool, and step
  5 writes `"proposed": test.proposed` to JSON: a three-year Study with recurring Periods
  crashes `held_out_tests` with "Object of type bool is not JSON serializable" (29 too); the
  three-year test here uses non-recurring Periods to avoid it. (2) Put each search's fragile
  boundaries and the weeks cut short into the Artifacts' data: 46 parses them out of the
  period-search and bands captions. (3) The Period column Lineage says "kept by their test"
  for a recurring Period not tested on a held-out year (the beginner reader's costliest stop).
  (4) Recurring Periods are proposed even where every search's timeline test kept none (the
  example Study). (5) The control charts table has no `rows_missing` or `notes`; its I-MR chart
  plots week means of many rows, which the I-MR guide entry says the Toolbox refuses. (6) The
  in-sample effects caption's n sums the rows column; `interval_method` counts both Periods'
  weeks as "within each Period". (7) Day grain still says "weeks" in its sentences.
- **36 (Leads):** a Lead's n is both groups' rows, not the group's; its error has no unit or
  interval; a negative `gap_closed_by_columns` is unexplained.
- **38 (the Report shell):** `figure_html` links `graph:` packet files the runner never writes;
  the Run plan's acceptance reason reads "because The groups below the floors are expected.."
  (the sweep may fix it).
- **06 (runs) / 44 (prepare's Report):** run Lineage is built in three places
  (`run._run_lineage_of`, `report_prepare`, `report_periods`): lift one shared function.
- **24 (findings graphs):** a weekly quantile-bands chart, so 46 can draw each Predictor's bands
  per Period rather than show them as a collapsed table.
- **steps_periods' private names:** 46 imports `_id_name`, `_Search` and `_searches_of`; make
  them public there, or give the Report a reader.

## Answer

`eda_helper/report_periods.py` writes periods' Report in 38's shell from 42's Artifacts and
claims. The Summary opens on each search's timeline strip of the Periods its test kept (weeks
start on Monday, stated), or a line saying it was taken as one Period, then the claims. Each
Target's section shows, per search, its claims, the distance heatmap with the runner-up's
boundaries and every count tried, the in-sample effects labelled optimistic with rows and
weeks, each Predictor's bands with each week's Period, the recurring and day-of-week tests with
their labels (two years: "seen in both years, not tested on a held-out year", never primary),
and each Period column proposed with the Target per Period once accepted. Then the Grouping
column x week grid with each group's size and its Leads (with three or more years, no Lead and
the reason), each Predictor's control chart, and the weeks the data can't explain, named by
`report.calendar_effect_sentence`. 16 tests (17 cases) in `tests/toolbox/test_report_periods.py` run 42's
steps end to end on planted, flat and three-year Studies and the example Study; every Report
passes `report_checks.py` and the banned list, and the example's is 2.4 MB, under G9's 5 MB.

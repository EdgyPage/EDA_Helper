# periods' Report

Type: task
Status: open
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

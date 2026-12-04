# Finding Periods

Type: task
Status: open
Blocked by: 01

## What to build

`eda_helper/period_search.py`, Target-blind, from the Predictors alone:

- the weekly feature table (weeks starting Monday by default, days when the Run file asks);
- the week-by-week distance matrix, summed 1-D Wasserstein distance across all Predictors at
  once, the trend shown but not removed first;
- the exact dynamic-programming split with a minimum Period of 3 weeks and at most 8 Periods
  (~30 lines of numpy);
- how many: the cost-against-K elbow, a modified BIC as a marker (never BIC alone), and the
  runner-up always kept;
- a cross-check by agglomerative clustering with chain connectivity;
- recurring Periods proposed only with at least two full years whose boundaries repeat within
  ±2 weeks (the held-out-year test is ticket 29's);
- day-of-week groups (such as weekend against weekday) found by the same distance and
  clustering at day grain;
- the Period column for a Derived set: a timeline Period labels only the dates searched (others
  "outside"), a recurring one labels any date.

## Files

- `eda_helper/period_search.py`
- `tests/toolbox/test_period_search.py`
- `docs/guide/` entries for the Wasserstein distance and the DP split; the Periods Idea is
  ticket 25's

## Implements

v1-12 (exact DP over a distance matrix with a minimum length; elbow and held-out replication,
not BIC; chain-connectivity cross-check; STL as context only); v1-20 Accept B (at least 3
weeks, at most 8, Wasserstein, one search across all Predictors, trend shown not removed),
Q63 (weeks from Monday; days when asked), Q64 (Target-blind), Q65 (recurring rules), Q66 (the
Period column, "outside"), round 4 and Q111 (day-of-week groups; a recurring yearly Period with
two years "seen in both years, not tested on a held-out year").

## Done when

- Tests hold, on synthetic weekly series with planted 3- and 5-week Periods: the DP finds them
  exactly; the minimum length and maximum count hold; the runner-up is returned; a weekend
  group is found at day grain; a Target column is never read.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries are what a
  user sees: the beginner reader reads them.

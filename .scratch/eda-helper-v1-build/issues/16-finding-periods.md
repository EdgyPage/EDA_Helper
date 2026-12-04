# Finding Periods

Type: task
Status: resolved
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

## Answer

Done, 2026-12-03, with `tdd` (the tests written first and seen red against the stub, then
green). `eda_helper/period_search.py`, Target-blind: no function is given a Target, and a test
reads the Clean dataset's columns through a recording mapping to show only the date column and
the named Predictors are opened.

- **The table:** `time_table(columns, date_column, predictors, grain="week")` takes a Clean
  dataset's columns as `open_clean_dataset` returns them. Weeks start on Monday; `grain="day"`
  when the Run file asks. A week cut by the first or last date is dropped and listed. Each
  measure is kept per week as its 100 quantiles (from `cache.exact_quantiles`, the table's one
  quantile function) divided by its overall standard deviation, with each week's median in its
  own units: the trend shown, never removed. A category (yes/no included) is kept as level
  shares. Memory is one column copy at a time, plus a weeks-by-100 table per Predictor.
- **The distance:** `distances_of(table)`, the summed 1-D Wasserstein distance across all
  Predictors at once: the mean absolute quantile difference for a measure (held within 3% of
  SciPy's exact `wasserstein_distance`), and half the summed share differences for a category
  (the Wasserstein distance when different levels are one apart).
- **The search:** `best_periods_by_count(distances, shortest, most)`, exact dynamic programming
  over a table of running sums, every count from 1 to 8 with each Period at least 3 weeks (21
  days at day grain). `timeline_periods(table)` adds the count at the cost curve's bend
  (`elbow_and_runner_up`, the count furthest below the chord; one when it never bends), the
  runner-up always, `modified_bic_count` as a marker only, and a cross-check by Ward's
  clustering with chain connectivity, flagging any boundary it puts more than a week away as
  fragile. Refused below three of the shortest Period.
- **Recurring:** `recurring_periods(table)` searches each full ISO year on its own and proposes
  only when at least two full years find the same count with every boundary within 2 weeks;
  with two years the note is Q111's "seen in both years, not tested on a held-out year".
- **Day-of-week groups:** `day_of_week_groups(table)` at day grain, each two days' distance the
  mean over the weeks holding both (so a Period isn't read as a day difference), grouped by
  average-linkage clustering, count by the same bend.
- **The columns:** `timeline_period_column` labels only the dates searched ("Period 2
  (2024-02-05 to 2024-02-25)", others "outside"); `recurring_period_column` labels any date by
  its ISO week (week 53 joins the last Period); `day_group_column` labels any date ("Sat, Sun").
  Each is a categorical Series `write_derived_set` types as categorical.
- **Shown by:** 29 tests in `tests/toolbox/test_period_search.py` on synthetic daily rows with
  planted Periods: planted 3- and 5-week Periods found exactly, with the cross-check agreeing;
  no Period under 3 weeks and at most 8 on a series with 14 planted spans and a 1-week spike;
  the runner-up returned; recurring proposed across two ISO years one week apart and refused at
  five; a weekend group at day grain; the columns' labels; a Target never read; each refusal.
  Off the suite, recovery held on 20 of 20 seeds for both the planted Periods and the weekend
  group, and a 1.4-million-row, 10-Predictor, two-year table took about 1 s to build and 0.1 s
  (weeks) or 1.6 s (days) to search.
- **Guide:** `docs/guide/wasserstein-distance.md` (Runs as `period_search.distances_of`) and
  `docs/guide/dynamic-programming-periods.md` (Runs as `period_search.timeline_periods`), per
  G5, both Level Beyond, citing Wikipedia and the freely readable arXiv copy of Truong, Oudre
  and Vayatis (2020).

## Comments

**For later tickets** (2026-12-03, build 16):
- **29:** the search to re-run on each block permutation is `best_periods_by_count` (and
  `elbow_and_runner_up` for the count) on the permuted distance matrix, with no table and no
  cross-check. The bend always shows under noise (20 null series gave counts of 3 to 5), so "by
  default a dataset is one Period" must come from 29's test, not from this search.
- **42:** a Period's length counts weeks that have rows, so a Period may span a week with none;
  the trend is shown through `TimeTable.medians`, not an STL decomposition. v1-12's "STL as
  context only" is not built here: if 46 wants an STL panel it is a Report choice.
- **53:** both entries say "Source checked: no". Their Wikipedia pages (Wasserstein metric,
  Energy distance, Elbow method, Bayesian information criterion) and Truong et al.'s sections
  5.1.1 and 6.3 were read first-hand through a fetch this session; the scikit-learn and SciPy
  lines name the calls the Toolbox makes.
- **No new word, row or `ALLOWED` entry** needed. Weeks always start on Monday; no other start
  day is offered (Q63 names Monday, and recurring Periods use ISO weeks, which start Monday).

**Code review** (2026-12-03, `code-review`, the change uncommitted against `5ccbf00`;
`review-standards` and `review-spec` on Sonnet).

Standards axis, fixed: the day-grain refusal gave "9 weeks" where 63 days is the floor, and now
counts in the grain's unit; docstrings no longer cite "Q111" or a file not yet written;
`count_by_modified_bic` renamed `modified_bic_count`, `_cross_check` `_cross_check_starts`;
the missing-date day number and the week's length are named constants; the costs-by-count
comprehension is one helper; `[...][0]` became an `if`; recurring `starts` (ISO weeks, unlike
the timeline's table positions) renamed `first_weeks`; a refusal for an unnamed date Series no
longer says "None"; the per-week quantiles now go through `cache.exact_quantiles`, the table's
one quantile function; BIC, ISO weeks and Ward's clustering are glossed where they appear.
Standards axis, answered and left: the functions and dataclasses are module names inside the
Toolbox, not among the eleven public names (`test_public_names.py` holds those unchanged);
`scales` and `levels` are kept for 46's quantile bands and level shares; the dicts keyed by
Predictor and by count are plain types, as "No abstraction to study first" asks; "clustering"
names the algorithm (Ward's, average linkage), not a Segment; test names with `_s_` follow
the suite's style.

Spec axis, fixed: `elbow_and_runner_up` refuses fewer than 3 counts; the category distance is
named in the guide as the Wasserstein distance with levels one apart; yes/no Predictors are
read as categories in code and guide alike. Answered: the entry point for 29 (above); STL
(above); `fragile` is the research's "flag boundaries the two disagree on", part of the
cross-check; `day_group_column` is round 4's "proposes them as a column in its Derived set";
a 53-week year shifts late boundaries by at most one week, inside the ±2; the runner-up's
quality isn't pinned, since only its presence is asked.

**Beginner reader** (2026-12-03, Opus, on the two guide entries and the module's docstring
and refusals). Ten stops; done: yes/no's distance was stated two ways (now a category's share
of yes, in code and guide); "find its direction" now says what the tests can and can't
conclude; what to do with the BIC marker and a fragile boundary is now said; "periods" is "the
periods Workflow" on first use; why a category's share difference counts as a Wasserstein
distance; the missing-Predictor rule as the code's plainer sentence; distances compared within
one run only; "stays honest as a Predictor" spelled out; the day-grain refusal's number. The
claims it found larger than the numbers: the sum-of-squares and BIC forms are now said to be
borrowed for unsquared distances, the metric claim holds for the exact distance and stays
close at 100 quantiles, and BIC's over-cutting is reasoned from its independence assumption
(cited) rather than asserted. Left: "Level" and "Source checked" are the template's headers,
which 25's guide page explains.

- **From build 42 (periods steps, `95910ab`):**
  make `period_search._days_of` public; `steps_periods._day_numbers`
  repeats it. Fold `_json_number` and `_mondays_of` with `steps_explore.py`'s copies.

- **Done in cleanup sweep 2 (`331eb72`):** `period_search.days_of` and `mondays_of` public; `_day_numbers`, `_json_number` and `_mondays_of` folded.

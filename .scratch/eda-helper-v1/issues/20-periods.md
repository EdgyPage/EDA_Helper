# Periods for the staffing story

Type: grilling
Status: resolved
Blocked by: 12

## Question

HITL. From ticket 12: at what grain time is cut (day, week), which Predictors define a Period, how the Toolbox proposes Periods and the user decides, how many are allowed, how the Report shows them (with the test that they differ), and how a Period becomes a Predictor for Analysis.

## Comments

2026-12-03, the user (Q25): beside the found Periods, show a naive grouping of category ×
time (such as location × week), with each group's size, and mark the groups where models do
worse as leads (ticket 25).

2026-12-03, the user (round of Q32–Q42): (Q36) the default is one Period: the whole dataset. Periods appear only when the data shows them, never imposed. Both timeline spans and recurring calendar spans are fine; recurring needs the history to support it. (Q34) The calendar (ISO or fiscal weeks, moving holidays) is unknown and mostly irrelevant: named in honest reporting, not engineered. (Q33) If a split by season is needed, the user picks the partitions from a column.

2026-12-03, defaults the user accepted ("Accept B"), from the research tickets' open questions. The grilling session confirms them and settles what's left.

Periods:
- A Period is at least 3 weeks; at most 8 Periods.
- "Different" means the whole distribution, measured by Wasserstein distance.
- One search across all Predictors at once.
- The trend is shown but not removed before searching.
- Resampling block length chosen from the data's autocorrelation, and stated.

2026-12-03, the user (Q63-Q67): all good.

2026-12-03, the user (round 4): "periods might be day over day eg weekened vs
weekday traffic"; history is at most about two years, seasonal month to month and week to
week in busy times. So periods also finds recurring day-of-week groups from the data (such
as weekend against weekday), by the same distance and clustering method at day grain, and
proposes them as a column in its Derived set. With two years a recurring yearly Period
can't be tested on a held-out year: how it is shown is asked in round 5.

2026-12-03, the user (Q111): accept. With two years, a recurring yearly Period is
proposed when it appears in both, labelled "seen in both years, not tested on a held-out
year", always exploratory, never primary. Day-of-week groups are tested on held-out weeks.

## Answer

Settled with the user, 2026-12-03 (Q63-Q67), with the defaults accepted earlier (at least
3 weeks, at most 8 Periods, Wasserstein distance, one search across all Predictors, trend
shown not removed, block length from the autocorrelation).

- **Grain** (Q63): weeks starting Monday by default, stated in the Report since the calendar
  is unknown; days only when the Run file asks.
- **Target-blind** (Q64): Periods are found from the Predictors alone; each Target's
  distribution per Period is shown afterwards, so a Period stays honest as a Predictor.
- **Timeline and recurring** (Q65): timeline Periods are found first. A recurring Period is
  proposed only with at least two full years, boundaries repeating within ±2 weeks, and the
  pattern holding on a held-out year.
- **A Period as a Predictor** (Q66): a periods run writes a Derived set with a `period`
  column per row, from its date. A timeline Period labels only the dates searched (other rows
  are "outside" and explore warns); a recurring one labels any date.
- **The Report** (Q67), timeline strip first: the Periods on a timeline; each Predictor's
  quantile bands per Period; the week-by-week distance heatmap; the held-out test that they
  differ; the naive location × week grid with each group's size and its Leads (ticket 25).

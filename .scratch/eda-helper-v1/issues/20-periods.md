# Periods for the staffing story

Type: grilling
Status: open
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

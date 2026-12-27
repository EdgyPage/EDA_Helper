# Log-rank test

Level: Black Belt
Kind: Method
Runs as: `survival.log_rank_of`
Source checked: yes

## What it is

A test of whether two or more groups have the event at the same rate over the whole follow-up,
counting the Units still waiting at the data's end (censored) for as long as they were seen. On
each day an event was seen, it compares the events each group had with the events it would have
had if every group shared one rate, given how many of its Units were still being followed. A
small p-value says the groups' Kaplan-Meier curves differ by more than chance alone tends to
make them.

## When the Toolbox runs or proposes it

explore runs it for a Target of kind time to event against each category Predictor, across the
levels drawn as Kaplan-Meier curves (the 8 largest at most). The Report gives its p-value beside
the curves.

## What it assumes, and how the Toolbox checks

- The data rules of the Kaplan-Meier curve: one row per Unit, late entry, a zero or negative
  time left out, and censoring that has nothing to do with the event.
- Each Unit is in one group, and the groups are independent of each other.
- It weighs every day alike, so it is at its best when one group's rate is a steady multiple of
  another's (proportional hazards). Where the curves cross, early and late gaps can offset each
  other. The Toolbox checks this from the Schoenfeld residuals of the one-term Cox model (see
  the Cox entry) and warns when the rates aren't proportional.

## Its effect size, and how to read it

The test gives a p-value, not a size. Read the size from the hazard ratio between two levels
(the Cox entry), from the restricted mean time to the event and its difference (the restricted
mean entry), and from the shares at each horizon on the curves.

## What it can't tell you

How large the gap is, or when in the follow-up it opens. Nor why the groups differ: the Units in
one group may differ from another's in ways the Predictor doesn't name.

## Going further

With k groups, the test adds up each group's observed less expected events over the days, and
weighs the k less 1 of them by their covariance. The statistic is read on a chi-square scale
with k less 1 degrees of freedom. With two groups and no two events on one day, it is the score
test of a Cox model with that one group as its Predictor. Where several events share a day, the
two differ, by more the more events share one.

## Sources

- Wikipedia, "Logrank test", en.wikipedia.org/wiki/Logrank_test: observed less expected events
  added up over the event times, the test's assumptions about censoring, every time weighing
  alike, Mantel (1966) as its origin, and the test as the score test of a two-group Cox model.
- SAS/STAT User's Guide, "The LIFETEST Procedure",
  support.sas.com/documentation/cdl/en/statug/68162/HTML/default/statug_lifetest_details16.htm:
  the statistic for several groups, its covariance with several events at one time, and the
  chi-square scale.
- Ditzhaus, M., & Friedrich, S. (2018). More powerful logrank permutation tests for two-sample
  survival data. Freely readable at arxiv.org/abs/1807.05504. That the test is at its best under
  proportional hazards, and can have no power where the hazards cross.
- statsmodels' documentation of `survdiff`,
  www.statsmodels.org/stable/generated/statsmodels.duration.survfunc.survdiff.html: the log-rank
  test, with late entry, that the Toolbox's statistic is tested against.

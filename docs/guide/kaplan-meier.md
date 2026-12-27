# Kaplan-Meier curve

Level: Black Belt
Kind: Method
Runs as: `survival.kaplan_meier_of`
Source checked: yes

## What it is

A curve of the share of Units that haven't had the event yet, day by day: the share of
customers who haven't churned, of machines that haven't failed. Some Units are still waiting
when the data end. They are counted as waiting for as long as they were seen, and then leave
the count, so the curve uses what each one shows without pretending it had the event or never
will. These Units are called censored.

From the curve the Toolbox reads the median time to the event, the day the curve falls to a
half, and the share still without the event at 30, 90 and 365 days.

## When the Toolbox runs or proposes it

explore draws it for a Target of kind time to event: one curve for every row, and one for each
level of a category Predictor, the 8 largest levels at most. The Report gives each curve's
median with its interval and its share at each horizon with its interval.

## What it assumes, and how the Toolbox checks

- One row per Unit. The Toolbox keeps each Unit's first row, in the table's order, and says how
  many repeats it left out.
- A start and an end, or a number of days and whether the event was seen. A missing end is
  counted as waiting until the data's last date, or until the Target's `censor_date` in the Run
  file. A zero or negative time can't be read, so those rows are counted, named in a warning and
  left out, with any row that ended by the data's first date.
- A Unit that started before the data's first date, where one is given, is counted only from
  that date on (delayed entry), since the Units that had the event before it were never in the
  data. The Toolbox says how many entered late.
- Under a forward Split, the Training rows' follow-up stops at the cut, so nothing after the cut
  shapes the Training curve.
- Censoring that has nothing to do with the event: a Unit that leaves the data is as likely to
  have the event later as one still in it. No test can check this from the data; think about
  why Units leave.

## Its effect size, and how to read it

The share at a horizon, with its interval: "At 90 days, 72% of north's customers (70 to 74)
hadn't churned, against 65% (63 to 67) at south." The median reads in days: "half of north's
customers had churned by day 139 (interval 131 to 148 days)". Where the curve never falls to a
half, the median has no value: more than half were still waiting at the data's end.

## What it can't tell you

Why one group's curve falls faster than another's: a group is a set of Units, and other
differences between those Units may explain the gap. Nor where the curve goes past the last day
any Unit was seen. Where a group was followed for fewer than 30, 90 or 365 days, the Report gives
no share for that day and says why. The one exception is a curve that has fallen to 0: every Unit
still followed had the event, so its share stays 0. Near a curve's end few Units are left, so
read the interval there.

## Going further

The curve steps down only on days an event was seen. On such a day, of the n Units still being
followed, d had the event, and the curve is multiplied by 1 less d/n. The interval at each day
comes from Greenwood's variance, worked on the log of minus the log of the share, so the band
stays between 0 and 1. The median's interval runs from the day the band's lower edge falls to a
half to the day its upper edge does.

## Sources

- Wikipedia, "Kaplan-Meier estimator",
  en.wikipedia.org/wiki/Kaplan%E2%80%93Meier_estimator. The curve as a product of 1 less d/n, and
  Greenwood's variance.
- NIST/SEMATECH e-Handbook of Statistical Methods, 8.2.1.5 Empirical model fitting - distribution
  free (Kaplan-Meier) approach, www.itl.nist.gov/div898/handbook/apr/section2/apr215.htm. Units
  without the event count until they leave, and not after.
- The reference manual of R's survival package, cran.r-project.org/web/packages/survival/survival.pdf.
  Under "plot.survfit", the interval worked on the log of minus the log of the share; under
  "print.survfit", the median and its interval read where the curve and its band cross a half; and
  under "summary.survfit", that a share past the curve's end is often badly off, so the Toolbox
  gives none.
- statsmodels' documentation of its survival methods, www.statsmodels.org/stable/duration.html. The
  `SurvfuncRight` the Toolbox's curves and bands are tested against.

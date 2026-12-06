# Missingness and the Target

Level: Black Belt
Kind: Method
Runs as: `missing_data.missing_differences`
Source checked: no

## What it is

A check of whether the rows missing a Predictor differ in the Target from the rows that hold
it. If the rows missing price are late more often than the rows that have a price, then
dropping those rows, or filling them with a typical price, changes what the rest of the run
sees: the missing values aren't scattered at random. The Toolbox measures the gap between the
two groups of rows: a mean difference for a number Target, a difference in rate, in percentage
points, for a yes/no Target.

## When the Toolbox runs or proposes it

explore runs it in its step "Measure each Predictor against each Target", on the Training and
Validation rows, for every number or yes/no Target and every Predictor with 1% of its rows
missing or more. Each finding goes in the Test ledger and counts in the Target's exploratory
family, the set of tests adjusted together, so Benjamini-Hochberg's adjustment covers it with
the test grid's tests. A Target of categories gets no finding, as it has no single mean or rate
to compare.

prepare gives an earlier look: the 10 most common patterns of columns missing together, each
with its rows, beside each column's own count of missing values, so you can see which columns
go missing on the same rows.

## What it assumes, and how the Toolbox checks

That the Units, the things the Study's Unit key names, such as customers, are independent of
each other, though rows within a Unit need not be: the interval resamples whole Units, or rows
where there is no Unit key, so rows of one customer stay together. It needs at least 2 Units;
with fewer the finding has no interval. A Predictor missing on no row holding the Target, or on
every one, isn't measured, as there is nothing to compare.

Little's test, which asks whether values are missing completely at random, isn't run: none of
the libraries the Toolbox may use has it, and at a million rows it rejects every time, since
the slightest pattern is enough. The size of the gap, with its interval, says more.

## Its effect size, and how to read it

The gap itself, in the Target's units or in points, with its interval: "Rows missing price are
late 4.1 points more often (2.8 to 5.3) than rows that hold a value." Late is 4.1 percentage
points more common where price is missing, say 24.1% against 20%. An interval far from 0 says
the rows missing price aren't a fair sample of the rows; an interval around 0 says the data
can't tell the two groups apart.

## What it can't tell you

Why the values are missing. A gap shows that missingness and the Target go together, not that
one leads to the other: both may follow a third thing, such as one site that records neither
price nor delivery times well. Nor does a gap near 0 show the values are missing at random:
they may still go missing with another column, which the patterns of columns missing together
can show.

## Going further

The interval is the percentile one of the Unit bootstrap: each resample draws as many Units as
there are, with replacement, and measures the gap again on the rows of the Units drawn. The
p-value comes from the same resamples. Count the resamples at or below 0 and those at or above
0, raise each count by 1 so it is never 0, and take twice the smaller share, at most 1. It falls
below 1 minus the run's level at about the point where the interval leaves 0 out, so the two
never tell different stories. With
2,000 resamples the smallest p-value it can give is about 0.001.

The statistics literature names three ways values go missing: completely at random (MCAR), at
random given other columns (MAR), and not at random (MNAR). A gap in the Target rules out
MCAR for that Predictor; no test on the data alone can tell MAR from MNAR.

## Sources

- Little, R. J. A. (1988). A test of missing completely at random for multivariate data with
  missing values. Journal of the American Statistical Association, 83(404), 1198-1202. The test
  of MCAR the Toolbox leaves out, and that it is a chi-square test whose power grows with the
  rows.
- Little, R. J. A., & Rubin, D. B. (2019). Statistical Analysis with Missing Data (3rd ed.).
  Wiley. Chapter 1: MCAR, MAR and MNAR, and why the data alone can't tell MAR from MNAR.
- Davison, A. C., & Hinkley, D. V. (1997). Bootstrap Methods and their Application. Cambridge
  University Press. Section 4.4: a p-value read from bootstrap resamples, each count raised by 1.
- Cameron, A. C., & Miller, D. L. (2015). A practitioner's guide to cluster-robust inference.
  Journal of Human Resources, 50(2), 317-372. Section II.F: resampling whole clusters, here
  Units.

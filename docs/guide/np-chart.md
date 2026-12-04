# np chart

Level: Green Belt
Kind: Method
Runs as: `suite_control_charts: np`
Source checked: yes

## What it is

A control chart for a yes-or-no Target when every week holds the same number of rows, n: each
week's count of yes, against a centre line at n p-bar, with p-bar the share of yes over every
row. The limits sit 3 times sqrt(n p-bar (1 - p-bar)) either side. It shows the same weeks as
the p chart, as counts rather than shares. A point beyond its limits is unusual against this
process's own spread, not a verdict on the work.

## When the Toolbox runs or proposes it

The periods Workflow draws it for each yes-or-no Predictor it searches when every week (a
subgroup: the rows one point stands for, never a Segment) holds the same number of rows.
Otherwise the p chart takes its place. The explore Workflow charts a yes-or-no column's share
of yes each week as one value on the I-MR chart instead. It always runs; rule 1 of the Western
Electric run rules always reads it, the other run rules only when named.

## What it assumes, and how the Toolbox checks

As the p chart: the limits come from the data in hand only, there are no spec limits, and
each row is taken as an independent yes or no. A lower limit below zero is set at zero. With
fewer than 25 weeks the Report calls the limits provisional. The Toolbox refuses weeks of
different sizes, values other than 1 and 0, and a Target that is always yes or always no.

## Its effect size, and how to read it

A chart has no effect size; read each flagged week as a count: "In the week of 14 April, 24 of
50 orders arrived late, above the upper limit of 20.5 (centre line 11.6, 30 weeks): unusual
against this process's own spread."

## What it can't tell you

Why a week stands apart, and, as the p chart, whether rows that cluster have widened the spread
of the counts beyond what the limits allow.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, section 6.3.3.2, "Proportions Control
  Charts", www.itl.nist.gov/div898/handbook/pmc/section3/pmc332.htm: the binomial count's mean
  np and variance np(1 - p), from which the np chart's limits follow, and the 30-wafer data
  (50 chips a wafer) whose numbers the example above borrows: worked out from them, p-bar is
  0.2313, the centre line 11.6 and the upper limit 20.5, and wafer 23's 24 of 50 lies beyond it.
- Wikipedia, "np-chart", en.wikipedia.org/wiki/Np-chart: the limits n p-bar plus or minus
  3 sqrt(n p-bar (1 - p-bar)), the binomial behind them, and the need for subgroups of one
  size.

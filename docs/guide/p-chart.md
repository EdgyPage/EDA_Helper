# p chart

Level: Green Belt
Kind: Method
Runs as: `suite_control_charts: p`
Source checked: yes

## What it is

A control chart for a yes-or-no Target, such as "order arrived late", in time order: each week's
share of yes, against a centre line at p-bar, the share of yes over every row. The limits sit 3
times sqrt(p-bar (1 - p-bar) / n) either side, n the week's rows, so a busy week has narrower
limits than a quiet one. It answers "does any week's share of yes stand apart from what chance
alone would give, if each row were an independent yes or no?" A point beyond its limits is
unusual against this process's own spread, not a verdict on the work.

## When the Toolbox runs or proposes it

The periods Workflow draws it for each yes-or-no Predictor it searches when the weeks
(subgroups: the rows one point stands for, never a Segment) hold different numbers of rows.
With every week the same size, the np chart shows the same thing as counts. The explore
Workflow charts a yes-or-no column's share of yes each week as one value on the I-MR chart
instead. It always runs; rule 1 of the Western Electric run rules always reads it, the other
run rules only when named.

## What it assumes, and how the Toolbox checks

The limits come from the data in hand only, never from a target, and there are no spec limits.
Each row is taken as an independent yes or no with the same chance within a week (the
binomial). A lower limit below zero is set at zero, which no week can fall below. With fewer
than 25 weeks the Report calls the limits provisional. The Toolbox refuses values other than
1 for yes and 0 for no, and a Target that is always yes or always no.

## Its effect size, and how to read it

A chart has no effect size; read each flagged week as a share: "In the week of 14 April, 48%
of orders arrived late, above the upper limit of 41% (centre line 23%, 50 orders that week, 30
weeks): unusual against this process's own spread."

## What it can't tell you

Why a week stands apart. When the rows within a week are not independent (orders from one
customer, one truck), the shares vary more than the binomial allows and many weeks fall outside;
that says the rows cluster, not that something out of the ordinary happened in every one of
those weeks.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, section 6.3.3.2, "Proportions Control
  Charts", www.itl.nist.gov/div898/handbook/pmc/section3/pmc332.htm: the binomial behind the
  chart, the limits in p-bar and n, and the 30-wafer data (the share of 50 chips flagged on
  each) the Toolbox's tests use and the example above borrows. NIST prints the shares but not
  the limits; worked out from them, p-bar is 23.1% and the upper limit 41.0%, and wafer 23's
  48% lies beyond it.
- Wikipedia, "p-chart", en.wikipedia.org/wiki/P-chart: limits that change with each
  subgroup's size, the binomial's assumptions (the same chance for every row, rows
  independent), and that limits can be too narrow when those assumptions fail.

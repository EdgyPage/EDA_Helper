# u chart

Level: Green Belt
Kind: Method
Runs as: `suite_control_charts: u`
Source checked: yes

## What it is

A control chart for a count, such as items returned, when weeks hold different numbers of rows:
each week's count per row, against a centre line at u-bar, the count per row over every row. The
limits sit 3 sqrt(u-bar / n) either side, n the week's rows, so a busy week has narrower limits
than a quiet one. It is the c chart made fair across weeks of different sizes. A point beyond
its limits is unusual against this process's own spread, not a verdict on the work.

## When the Toolbox runs or proposes it

The explore and periods Workflows draw it for every integer Target with a date and no value
below zero, and for such a Predictor when the Run file (the one file that holds a run's
settings) names it, when the weeks (subgroups: the rows one point stands for, never a Segment)
hold different numbers of rows, as they usually do. An integer Target also gets the chart for a
measure, read beside this one as the c chart entry says. It always runs; rule 1 of the Western
Electric run rules always reads it, the other run rules only when named.

## What it assumes, and how the Toolbox checks

As the c chart: the limits come from the data in hand only, there are no spec limits, and the
counts are taken as Poisson. A lower limit below zero is set at zero. When the mean weekly
count is under 5 the limits fit loosely and the Report says so; with fewer than 25 weeks it
calls the limits provisional. The Toolbox refuses values that are not whole numbers of 0 or
more, and a Target that is always zero.

## Its effect size, and how to read it

A chart has no effect size; read each flagged week as a rate: "The week of 23 June had 0.41
returns per order, above that week's upper limit of 0.28 (centre line 0.21, 412 orders that
week, 104 weeks): unusual against this process's own spread."

## What it can't tell you

Why a week stands apart, and, as the c chart, whether bunched events have widened the spread
beyond what the limits allow.

## Sources

- Wikipedia, "u-chart", en.wikipedia.org/wiki/U-chart: the count per unit, the limits u-bar
  plus or minus 3 sqrt(u-bar / n) that change with each subgroup's size, its use when subgroup
  sizes vary, and its resting on the Poisson as the c chart does.
- NIST/SEMATECH e-Handbook of Statistical Methods, section 6.3.3.1, "Counts Control Charts",
  www.itl.nist.gov/div898/handbook/pmc/section3/pmc331.htm: the Poisson count's equal mean and
  variance that both the c and u charts rest on.

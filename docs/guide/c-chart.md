# c chart

Level: Green Belt
Kind: Method
Runs as: `suite_control_charts: c`
Source checked: yes

## What it is

A control chart for a count, such as items returned, when every week holds the same number of
rows: each week's total count, against a centre line at c-bar, the mean weekly total. The limits
sit 3 sqrt(c-bar) either side, since a count of rare, independent events (a Poisson count) has a
variance equal to its mean. A point beyond its limits is unusual against this process's own
spread, not a verdict on the work.

## When the Toolbox runs or proposes it

The periods Workflow draws it for each integer Predictor it searches with no value below zero,
when every week (a subgroup: the rows one point stands for, never a Segment) holds the same
number of rows. With weeks of different sizes, the u chart takes its place. Such a Predictor
also gets the chart for a measure (the I-MR chart, of each week's mean where weeks hold many
rows); read the two side by side: this one asks whether the count is unusual for a count, the
other whether the measure is unusual for its own spread. The explore Workflow charts an
integer column's weekly mean on the I-MR chart only. It always runs; rule 1 of the Western
Electric run rules always reads it, the other run rules only when named.

## What it assumes, and how the Toolbox checks

The limits come from the data in hand only, never from a target, and there are no spec limits.
The counts are taken as Poisson: events independent, with the same chance in every week. A
lower limit below zero is set at zero, which no week can fall below. When the mean weekly count
is under 5 the limits fit loosely and the Report says so; with fewer than 25 weeks it calls the
limits provisional. The Toolbox refuses weeks of different sizes, values that are not whole
numbers of 0 or more, and a Target that is always zero.

## Its effect size, and how to read it

A chart has no effect size; read each flagged week as a count: "The week of 23 June had 31
returns, above the upper limit of 28 (centre line 16, 25 weeks): unusual against this
process's own spread."

## What it can't tell you

Why a week stands apart. When events come in bunches (one customer returning many items), the
counts vary more than a Poisson count, and many weeks fall outside the limits; that says the
events cluster, not that something out of the ordinary happened in each of those weeks.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, section 6.3.3.1, "Counts Control Charts",
  www.itl.nist.gov/div898/handbook/pmc/section3/pmc331.htm: events counted per unit, as a Poisson count,
  whose mean and variance are both c; the limits c-bar plus or minus 3 sqrt(c-bar); no lower
  limit when it falls below zero; the normal approximation's need for a mean of at least 5;
  and the 25-wafer example the Toolbox's tests reproduce (400 flaws counted, centre line 16, limits
  4 and 28, wafer 24's 31 beyond the upper limit).

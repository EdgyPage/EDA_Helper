# X-bar and S chart

Level: Green Belt
Kind: Method
Runs as: `suite_control_charts: xbar_s`
Source checked: yes

## What it is

A pair of control charts for a measure with many values each week, in time order. The X-bar
chart plots each week's mean against a centre line at the mean of every row; the S chart plots
each week's standard deviation. Sigma, the spread of one value within a week, is estimated from
the standard deviations: each over the constant c4 for its week's size (which corrects a sample
standard deviation's slight tendency to run low), then their mean. The X-bar limits sit 3 × sigma / √n
(n the week's rows) either side of the centre line. It answers "does any week's level or spread
stand apart from the spread within weeks?" A point beyond its limits is unusual against this
process's own spread, not a verdict on the work.

## When the Toolbox runs or proposes it

The suite picks it for a numeric or integer column whose largest week (a subgroup: the rows one
point stands for, never a Segment) holds more than 10 values, as most weeks of business data
do. Neither Workflow draws it on such weeks, though: with hundreds of rows a week, its limits,
from the spread within weeks, are so narrow that most weeks fall beyond them. The explore and
periods Workflows chart each week's mean as one value on the I-MR chart instead, whose limits
come from how far the weekly means move from week to week. When drawn, rule 1 of the Western
Electric run rules always reads both panels, the other run rules only when named.

## What it assumes, and how the Toolbox checks

The limits come from the data in hand only, never from a target or a past standard, and there
are no spec limits. The values within a week are taken as independent and roughly
bell-shaped. Weeks of different sizes each get their own limits; with weeks of one size the
limits are exactly NIST's. A week of one value has a mean but no standard deviation. With
fewer than 25 weeks the Report calls the limits provisional. The Toolbox refuses a measure
with no spread.

## Its effect size, and how to read it

A chart has no effect size; read each flagged week in the measure's own units: "The week of
7 July had a mean of $48.10 an order, below the lower limit of $49.30 (centre line $52.00, 104
weeks, about 480 orders a week): unusual against this process's own spread." Read the S chart
first: the X-bar limits are built on the spread within weeks.

## What it can't tell you

Why a week stands apart. With hundreds of rows a week, the X-bar limits are narrow (they shrink
with the square root of the week's size), so even a small, lasting difference between weeks
lands outside them. Many weeks outside says the weeks differ more than the rows within a week
would explain: a finding about the weeks, which the chart itself can't explain, not a fault in
the chart.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, section 6.3.2.1, "Shewhart X-bar and R and
  S Control Charts", www.itl.nist.gov/div898/handbook/pmc/section3/pmc321.htm: the s and
  X-bar limits in s-bar and c4, and the advice to use standard deviations above about 10
  values.
- Wikipedia, "Unbiased estimation of standard deviation",
  en.wikipedia.org/wiki/Unbiased_estimation_of_standard_deviation: c4 in closed form,
  sqrt(2 / (n - 1)) Gamma(n / 2) / Gamma((n - 1) / 2), and the table the Toolbox's computed
  c4 is tested against.
- NIST/SEMATECH e-Handbook, section 6.3.2, "What are Variables Control Charts?",
  www.itl.nist.gov/div898/handbook/pmc/section3/pmc32.htm: c4 for values from a normal
  distribution (0.9727 for 10 values), and Shewhart's advice of not fewer than 25 subgroups
  in control before a process is judged in control.

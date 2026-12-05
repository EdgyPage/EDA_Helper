# X-bar and R chart

Level: Green Belt
Kind: Method
Runs as: `suite_control_charts: xbar_r`
Source checked: yes

## What it is

A pair of control charts for a measure with a few values each week, in time order. The X-bar
chart plots each week's mean against a centre line at the mean of every row; the R chart plots
each week's range, its largest value less its smallest. Sigma, the spread of one value within a
week, is estimated from the ranges: each range over the constant d2 for its week's size,
then their mean. The X-bar limits sit 3 × sigma / √n (n the week's rows) either side of the centre
line, the textbook "x-double-bar plus or minus A2 R-bar". It answers "does any week's level or
spread stand apart from the spread within weeks?" A point beyond its limits is unusual against
this process's own spread, not a verdict on the work.

## When the Toolbox runs or proposes it

No Workflow draws it. Its limits come from the spread within weeks only (a week is a subgroup:
the rows one point stands for, never a Segment), so where weeks differ from one another, many
weeks fall outside them. explore and periods chart each week's mean as one value on the I-MR
chart instead, whatever the weeks hold. You can still call
`suite_control_charts.xbar_r_chart` yourself on subgroups of 2 to 10 values; rule 1 of the
Western Electric run rules then always reads both panels, the other run rules only when named.

## What it assumes, and how the Toolbox checks

The limits come from the data in hand only, never from a target or a past standard, and there
are no spec limits. The values within a week are taken as independent and roughly
bell-shaped, and the week as a sensible group (rational subgrouping). Weeks of different sizes
each get their own limits, narrower for larger weeks; with weeks of one size the limits are
exactly NIST's. A week of one value has a mean but no range. With fewer than 25 weeks the
Report calls the limits provisional. The Toolbox refuses weeks of more than 10 values and a
measure with no spread.

## Its effect size, and how to read it

A chart has no effect size; read each flagged week in the measure's own units: "The week of
10 March had a mean of 4.6 days to ship, above the upper limit of 3.9 days (centre line 3.1 days,
30 weeks): unusual against this process's own spread." Read the R chart first: if the spread
within weeks itself jumps around, the X-bar limits, which are built on it, mean less.

## What it can't tell you

Why a week stands apart. When weeks differ for reasons that last (seasons, staffing), many
weeks may fall outside, which is why no Workflow draws it on weeks; if you draw it, that says
the weeks differ more than the rows within a week would explain, which is a finding about the
weeks, not a fault in the chart.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, section 6.3.2.1, "Shewhart X-bar and R and
  S Control Charts", www.itl.nist.gov/div898/handbook/pmc/section3/pmc321.htm: the limits,
  with A2 = 3 / (d2 sqrt(n)), D3 = 1 - 3 d3 / d2 and D4 = 1 + 3 d3 / d2; the table of A2, D3
  and D4 for 2 to 10 values that the Toolbox's computed constants are tested against; for
  values from a normal distribution, the mean range d2 sigma and its standard deviation d3
  sigma, d2 and d3 known functions of the subgroup's size, which the Toolbox computes by
  numerical integration rather than reading from a table; and "the range approach is quite
  satisfactory for sample sizes up to around 10".
- NIST/SEMATECH e-Handbook, section 6.3.2, "What are Variables Control Charts?",
  www.itl.nist.gov/div898/handbook/pmc/section3/pmc32.htm: Shewhart's advice of not fewer than
  25 subgroups in control before a process is judged in control.

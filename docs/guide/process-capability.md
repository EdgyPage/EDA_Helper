# Process capability

Level: Green Belt
Kind: Method
Runs as: `capability.capability_of`
Source checked: yes

## What it is

How a measure sits within the specification limits a person states for it: the lower spec
limit (LSL), the upper spec limit (USL), or one of them for a one-sided spec, with an optional
target value. It answers "how much of what we deliver falls outside spec, and how much room is
there between the spread and the limits?" The Toolbox gives, in this order:

- **The observed share outside spec**, in percent and in parts per million (ppm): the rows
   below the LSL or above the USL, counted. It assumes no shape, so it leads.
- **Pp and Ppk**, from the overall standard deviation of every row: what the customer got.
   Pp = (USL - LSL) / (6 x overall SD) compares the room between the limits with the spread;
   Ppk = the nearer limit's distance from the mean / (3 x overall SD) also counts how far off
   centre the mean sits.
- **Cp and Cpk**, the same with the spread within weeks in place of the overall one: the
   pooled within-week standard deviation, over the control-chart constant c4 read at n = the
   pooled degrees of freedom plus 1. A week is the control charts' subgroup, so Cp and Cpk
   say what the process could give if the weeks didn't move against each other. With no date
   there are no weeks, and where every week holds one value there is no spread within them;
   either way only Pp and Ppk show, with a line saying why.
- **Z.bench**: the share the fitted normal puts outside spec, both tails together, written as
   a distance in standard deviations on one tail of the standard normal. There is no "sigma
   level" with the 1.5 shift added.

With a one-sided spec only Ppk and Cpk show, from the limit given. A target value is kept and
stated; it changes no index.

## When the Toolbox runs or proposes it

It runs for a column the Run file names in `suite.add` as `capability:<column>:<LSL>:<USL>`,
either limit left empty for a one-sided spec (`capability:delivery_days::5`), and a target
value as a 4th part. It shows in explore, for a Target or any measure, and in describe, beside
the column's control chart. Its graph, `charts_quality.capability_chart`, draws the values'
histogram against the spec limits.

## What it assumes, and how the Toolbox checks

**Rows in one week move together.** Each index's interval resamples whole weeks, so a week's
rows stay together; an interval that treated every row as independent would be far too narrow
when the weeks differ. Each resample is worked from each week's count, sum and sum of squares
alone, so the cost grows with the weeks, not the rows. With no date the interval resamples
whole Units where they are given, else rows. The share outside spec resamples whole Units, or
rows where there are no Units.

**Pp, Ppk, Cp and Cpk assume a bell-shaped measure.** The Toolbox reads how straight the normal Q-Q
plot's points lie (the correlation between the sorted values and the normal's matching quantiles, 1
for a perfectly straight line), never a normality p-value, which at many rows rejects any small
departure. At a Q-Q correlation of 0.99 or more the normal indices show. Below it the Toolbox uses
the **percentile method** in their place: the spread is the distance between the 0.135th and
99.865th percentiles, where a bell shape puts 3 standard deviations either side of the mean, so Pp
= (USL - LSL) / (P99.865 - P0.135), and Ppk is the nearer limit's distance from the median over the
distance from the median to the percentile on that side. NIST's version divides both sides by half
the whole spread instead, so its Ppk differs where the shape leans to one side. With 10,000 values
or more the percentiles are the data's own (at 10,000 values, 0.135% is about 13 values beyond
each); with fewer they come from the shape that fits best by AIC among those explore fits (normal,
lognormal, gamma, Weibull, exponential, beta), and those indices have no interval drawn, since the
Toolbox doesn't refit the shape on every resample. The percentile method gives Pp and Ppk only: Cp
and Cpk need the normal shape. The share outside spec needs neither.

**A stable process.** An index describes a process that stays put. Where the weekly I-MR
chart flags weeks, the section warns that the process shifted during these weeks, so the
indices describe the past mix, not a stable process. One flagged week is a flag to look into,
not a shift on its own. Where too few weeks are next to each other to give that chart limits, it
flags none, which doesn't show that the process is stable.

Rows with no value, and with a date given, rows with no date, are left out. The Toolbox refuses
a capability with no limit, or with the lower limit not below the upper.

## Its effect size, and how to read it

The share outside spec is the effect size in business terms: "0.4% (95% interval 0.3% to
0.6%) of the 12,480 values fall outside the spec limits: 4,006 (95% interval 3,000 to 6,000)
parts per million, its interval resampling rows." Each index is a ratio with its interval: "Ppk
0.92 (95% interval 0.81 to 1.04)". 1.33 is a value many customers ask for; read each index
with its interval against it, not as a pass or fail. Ppk below Pp says the mean sits off
centre; Cpk well above Ppk says the weeks move against each other more than the rows within a
week vary.

## What it can't tell you

Why rows fall outside spec, or whether the limits are the right ones: the limits are the
person's, and an index only compares the spread with them. A high index on a process that
shifted describes the weeks seen, not the weeks to come. Cp and Cpk assume the week is the
right subgroup; where the spread within a week is itself a mix, they say less.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, section 6.1.6, "What is Process
  Capability?", www.itl.nist.gov/div898/handbook/pmc/section1/pmc16.htm: Cp, Cpk and the
  one-sided indices, a stable process and a bell shape as what they assume, and the 0.135th and
  99.865th percentiles for a measure the normal doesn't fit.
- OriginLab's documentation, "Algorithm for Capability Analysis",
  docs.originlab.com/app/algorithm-ca/: Pp and Ppk from the overall standard deviation, the pooled
  within-subgroup standard deviation over c4 at its degrees of freedom plus 1, Z.bench from both
  tails, and the percentile method with each side's own distance from the median (its ISO method).
- Minitab's documentation, "Z.bench as an estimate of sigma capability",
  support.minitab.com/minitab/help-and-how-to/quality-and-process-improvement/capability-analysis/supporting-topics/capability-metrics/z-bench-as-an-estimate-of-sigma-capability:
  Z.bench as all the share outside spec put on one tail, the overall spread as what the customer
  gets and the within spread as what the process could give, and the 1.5 shift some add.
- Wikipedia, "Process capability index", en.wikipedia.org/wiki/Process_capability_index: 1.33 as
  a least value often recommended for a process already running, and that such values are a matter
  of opinion.

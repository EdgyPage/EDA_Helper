# Difference in medians

Level: Green Belt
Kind: Method
Runs as: `effect_sizes.median_difference`
Source checked: yes

## What it is

The difference between two groups' medians, in the Target's own units. The median is the middle
value, so a few very large values don't move it: for a skewed Target, such as order value or
time to ship, it says what a typical row in each group looks like.

## When the Toolbox runs or proposes it

explore's test grid gives it beside Mann-Whitney, for a numeric Target against a Predictor with
two levels, as the effect in business units, before the rank-biserial correlation.

## What it assumes, and how the Toolbox checks

Nothing about how the values are spread. No simple analytic interval exists, so its interval is
always the percentile bootstrap's, each group resampled within itself. Each group needs at least
2 values.

## Its effect size, and how to read it

It is the effect size, in business units: "Orders at the south site take a median 0.6 days
longer than at the north (95% interval 0.3 to 0.9 days, n = 400)."

## What it can't tell you

Anything about the tails: two groups with the same median can differ in how often an order takes
a week. The Report shows each group's spread beside it.

## Sources

- Wikipedia, "Bootstrapping (statistics)",
  en.wikipedia.org/wiki/Bootstrapping_(statistics). The bootstrap, for a measure with no
  analytic form for its spread, and the percentile interval.
- Helwig, N. E. (2017). Bootstrap Confidence Intervals. Course notes, University of Minnesota,
  users.stat.umn.edu/~helwig/notes/bootci-Notes.pdf. The percentile interval, from the
  resampled measures' percentiles.

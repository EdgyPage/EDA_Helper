# Difference in means

Level: Green Belt
Kind: Method
Runs as: `effect_sizes.mean_difference`
Source checked: no

## What it is

The difference between two groups' means, in the Target's own units: dollars, days, units
shipped. It answers "how much higher or lower is the Target in one group than the other?", the
first thing a claim about two groups says, before any standardized measure.

## When the Toolbox runs or proposes it

explore's test grid always gives it beside Welch's t-test, for a numeric Target against a
Predictor with two levels, such as two sites. It is never proposed or chosen: it always runs.

## What it assumes, and how the Toolbox checks

Its interval is Welch's t interval, which does not assume the two groups vary alike but does
lean on each group's mean being close to normal. That holds for most groups of 30 rows or more
unless the values are very lopsided (skewed, with a long tail to one side). The Toolbox checks
each group: when one has fewer than 30 rows, or is so skewed that its rows number no more than
25 times its skew squared (Cochran's rule), it uses the percentile bootstrap interval instead
and says so beside the interval. Each group needs at least 2 values.

## Its effect size, and how to read it

It is the effect size, in business units. Read it with its interval: "Revenue at the south site
is $18 higher a day than at the north (95% interval $9.50 to $26.50, n = 1,200)." An interval
that crosses zero means the data can't tell which group is higher.

## What it can't tell you

Why the groups differ: two sites may differ in what they sell, not in how they work. A mean is
pulled by a few large values, so for a skewed Target read it beside the difference in medians.

## Sources

- Welch, B. L. (1947). The generalization of "Student's" problem when several different
  population variances are involved. Biometrika, 34(1-2), 28-35. The interval.
- Cochran, W. G. (1977). Sampling Techniques, 3rd ed., Wiley, section 2.15. The rule of 25 times
  the squared skew.
- SciPy's `scipy.stats.ttest_ind` with `equal_var=False`, whose `confidence_interval` the
  Toolbox reports, as its own software checks confirm.

# Difference in means

Level: Green Belt
Kind: Method
Runs as: `effect_sizes.mean_difference`
Source checked: yes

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

- Wikipedia, "Welch's t-test", en.wikipedia.org/wiki/Welch%27s_t-test. The test and its
  interval for the difference in means (Welch 1947), which drop the assumption that the groups
  vary alike but keep the one that their means are close to normal.
- Qing, C., & Valliant, R. (2024). Extending Cochran's Sample Size Rule to Stratified Simple
  Random Sampling. Slides, Federal Committee on Statistical Methodology conference,
  www.statspolicy.gov/assets/fcsm/files/docs/2024-conference-docs/H/H1.2_Qing.pdf, slide 5.
  Cochran's rule (Cochran 1977, p. 42), more than 25 times the squared skew in rows, so that a
  nominal 95% interval for a mean covers at least 94 times in 100, and that it is the reason
  behind the textbooks' 30 rows when the skew is small.
- SciPy's documentation of `scipy.stats.ttest_ind`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ttest_ind.html. `equal_var=False`
  for Welch's test, and the `confidence_interval` for the difference in means that the Toolbox
  reports, as its own software checks confirm.

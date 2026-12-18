# Paired t-test

Level: Green Belt
Kind: Method
Runs as: `suite_tests: paired_t`
Source checked: yes

## What it is

The t-test of the differences within pairs: each Unit measured once in each of two levels, such
as a site's handling time before and after a change, or two gauges on the same parts. It asks
whether the mean of those differences is further from zero than chance alone would put it.
Pairing takes out what differs from one Unit to the next, so it can detect a smaller gap than a
test of two independent groups could.

## When the Toolbox runs or proposes it

explore's test grid runs it in place of Welch's t-test when the Run file names a Unit key and
every Unit has exactly one row in each of the Predictor's two levels; Wilcoxon's signed-rank
test runs beside it. When some Units have rows in one level only, or more than one row in a
level, the rows aren't paired and Welch's t-test runs, with a note that Units repeat.

## What it assumes, and how the Toolbox checks

- **Genuine pairs**: one row per Unit in each level, which the Toolbox checks from the Unit key.
- **The differences' mean close to normal**, checked by Cochran's rule on the differences (at
  least 30 pairs, and more pairs than 25 times their squared skew). Where it fails, the claim
  says so and tells you to read Wilcoxon's signed-rank test, and the interval becomes a
  bootstrap one.
- **Pairs independent of each other.**

Where every Unit moves by exactly the same amount, the differences have no spread to test, and
the Target and Predictor are shown as not tested, with the reason.

## Its effect size, and how to read it

The mean of the paired differences, in the Target's units, the second level less the first,
with the paired t interval. "Handling minutes, after less before: mean of the paired
differences 2.1 minutes (95% interval 1.2 to 3.0), 40 Units. The paired t-test: t = 4.7, df = 39,
p < 0.001." A standardized effect isn't given: read the minutes.

## What it can't tell you

That the change between the two levels made the difference: anything else that changed between
the two measurements moved with it.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 7.3.1.1 Analysis of paired observations,
  www.itl.nist.gov/div898/handbook/prc/section3/prc311.htm. The test as a t-test of the
  differences on N - 1 degrees of freedom, and when observations are paired (before and after,
  two devices on the same parts).
- Wikipedia, "Student's t-test", section "Dependent t-test for paired samples",
  en.wikipedia.org/wiki/Student%27s_t-test. The statistic, its degrees of freedom, and that
  pairing takes out the variation between subjects.
- SciPy's documentation of `scipy.stats.ttest_rel`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ttest_rel.html. The function the
  Toolbox calls, and its interval for the mean difference.
- Qing, C., & Valliant, R. (2024). Extending Cochran's Sample Size Rule to Stratified Simple
  Random Sampling. Slides, Federal Committee on Statistical Methodology conference,
  www.statspolicy.gov/assets/fcsm/files/docs/2024-conference-docs/H/H1.2_Qing.pdf, slide 5.
  Cochran's rule (Cochran 1977, p. 42), more than 25 times the squared skew in rows, so that a
  nominal 95% interval for a mean covers at least 94 times in 100.

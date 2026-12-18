# Welch's t-test

Level: Green Belt
Kind: Method
Runs as: `suite_tests: welch_t`
Source checked: yes

## What it is

The two-sample t-test without the assumption that the two groups vary alike. It asks whether
two groups' means differ by more than chance alone would put between them, such as revenue on
weekends and on weekdays. It differs from the pooled t-test a Green Belt learns first only in
how it measures the groups' spread: each group keeps its own standard deviation, and the
degrees of freedom are worked out from them (Welch-Satterthwaite), so they are seldom a whole
number.

## When the Toolbox runs or proposes it

explore's test grid runs it on every number Target against each Predictor with two levels (a
yes/no column, or a category with two), and on every number Predictor against a yes/no Target,
comparing the Predictor's mean where the Target is yes and where it is no. A check of the
spreads never picks between it and the classic pooled t-test: Welch's runs whatever the spreads,
since a check that picks the next test changes how often that test finds a gap by chance.
Mann-Whitney's test always runs beside it (see its entry). The one case it gives way: where
every Unit has one row in each level, the rows are paired, and the paired t-test runs instead.

## What it assumes, and how the Toolbox checks

- **Rows independent of each other.** The Toolbox can't see how the rows were gathered; when a
  Unit key is named and a Unit has many rows, the claim says so, since rows of one Unit tend to
  move together and the p-value can then be too small.
- **Each group's mean close to normal.** Checked by Cochran's rule: at least 30 rows in each
  group, and more rows than 25 times the group's squared skew. Where a group fails, the claim
  says which group and tells you to read Mann-Whitney's test beside it, and the interval of the
  difference in means becomes a bootstrap one.
- **Not assumed: equal spreads.** Brown-Forsythe's test of the spreads is shown beside it, for
  example "Brown-Forsythe's test detected a difference in the groups' spreads (p = 0.003), so
  Welch's t-test, which allows for one, runs as it always does."

Mann-Whitney's test asks nothing of the groups' size or skew, so a claim here is never greyed
for a failed assumption: where Welch's fails, read Mann-Whitney's.

## Its effect size, and how to read it

The difference in means first, in the Target's units, the second level less the first ("yes
less no"), with Welch's interval; then Hedges' g. "Revenue on weekends is $18 higher a day (95%
interval $9.50 to $26.50, n = 1,200); Hedges' g 0.24 (0.13 to 0.35). Welch's t-test: t = 4.2, df =
1,050, p < 0.001." Against a yes/no Target, the effect in its units is the change in its share
of yes as the Predictor goes from its 25th to its 75th percentile (see the percentile contrast
entry).

## What it can't tell you

Why the groups differ, or that the Predictor makes the Target move. A small p-value with a
tiny difference in dollars is a precise small difference, not a large one. A large p-value is
"not detected", with its interval, never "the same".

## Going further

`t = (mean2 - mean1) / sqrt(s1^2 / n1 + s2^2 / n2)`, on `df = (s1^2/n1 + s2^2/n2)^2 /
((s1^2/n1)^2 / (n1 - 1) + (s2^2/n2)^2 / (n2 - 1))` degrees of freedom. When the spreads are
alike it gives nearly the pooled t-test's answer, so little is lost by always using it; when
they differ, and the smaller group has the larger spread, the pooled t-test finds gaps that
aren't there more often than its 5% promises. The Toolbox calls SciPy's
`ttest_ind(..., equal_var=False)`, and its own software checks hold the statistic, degrees of
freedom and p-value to SciPy's.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.5.3 Two-Sample t-Test for Equal Means,
  www.itl.nist.gov/div898/handbook/eda/section3/eda353.htm. The statistic and the
  Welch-Satterthwaite degrees of freedom, "robust for unequal sample sizes and/or unequal
  variances".
- Wikipedia, "Welch's t-test", en.wikipedia.org/wiki/Welch%27s_t-test. The test, that it is
  more reliable than the pooled test when the spreads and sizes differ and close to it when
  they are alike, and that a pre-test of the spreads to choose between them is not recommended.
- Delacre, M., Lakens, D., & Leys, C. (2017). Why psychologists should by default use Welch's
  t-test instead of Student's t-test. International Review of Social Psychology, 30(1), 92-101.
  Freely readable at rips-irsp.com/articles/10.5334/irsp.82. That the pooled test finds gaps
  by chance too often when the smaller group has the larger spread, and that choosing the test
  by a check of the spreads makes its error rates depend on that check.
- SciPy's documentation of `scipy.stats.ttest_ind`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ttest_ind.html. The
  `equal_var=False` setting, which the Toolbox calls, and its interval of the difference.
- Qing, C., & Valliant, R. (2024). Extending Cochran's Sample Size Rule to Stratified Simple
  Random Sampling. Slides, Federal Committee on Statistical Methodology conference,
  www.statspolicy.gov/assets/fcsm/files/docs/2024-conference-docs/H/H1.2_Qing.pdf, slide 5.
  Cochran's rule (Cochran 1977, p. 42), more than 25 times the squared skew in rows, so that a
  nominal 95% interval for a mean covers at least 94 times in 100.

# Correlation test (Pearson)

Level: Green Belt
Kind: Method
Runs as: `suite_tests: correlation`
Source checked: yes

## What it is

The test of whether two number columns move together in a straight line by more than chance:
Pearson's r, with its p-value. In a Six Sigma course it is the test of a simple regression's
slope; the two give the same p-value.

## When the Toolbox runs or proposes it

explore's test grid runs it on every number Target against each number Predictor. It always
runs; Spearman's correlation test always runs beside it, as its check, counted once with it.

## What it assumes, and how the Toolbox checks

- **Rows independent of each other.**
- **Rows enough for its p-value**: at least 30, and neither column too skewed for its size by
  Cochran's rule (more rows than 25 times its squared skew). Where that fails, the claim says
  so and tells you to read Spearman's test beside it.
- **A straight-line pattern.** Not checked: a pattern that bends can give an r near 0. The
  scatter plot shows it.

## Its effect size, and how to read it

First, in the Target's units: how far the Target moves as the Predictor goes from its 25th to
its 75th percentile, read from the least-squares slope (see the percentile contrast entry), with
an interval from the slope's HC3 standard error, which allows the Target's spread to change with
the Predictor. Then Pearson's r with Fisher's z interval. "Revenue against staff on shift: the
change from staff's 25th to its 75th percentile is $11.40 (95% interval $8.10 to $14.70); Pearson r
0.31 (0.26 to 0.36). Pearson's correlation test: r = 0.31, df = 1,198, p = 3.8e-28."

## What it can't tell you

That one column makes the other move: both may follow a third. The slope is a straight line's;
if the pattern bends, the change between the percentiles misstates it.

## Going further

The test is `t = r sqrt(n - 2) / sqrt(1 - r^2)` on `n - 2` degrees of freedom, the same as the
t-test of the slope. HC3 is a sandwich standard error that widens the interval where the
spread grows with the Predictor. The Toolbox's own software checks hold r and p to SciPy's
`pearsonr`, and the slope's interval to statsmodels' OLS with HC3.

## Sources

- Wikipedia, "Pearson correlation coefficient",
  en.wikipedia.org/wiki/Pearson_correlation_coefficient. The test of r, its t statistic on
  n - 2 degrees of freedom, and Fisher's z interval.
- Wikipedia, "Student's t-test", section "Slope of a regression line",
  en.wikipedia.org/wiki/Student%27s_t-test. The slope's t-test, and that r gives the same t.
- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.3.26 Scatter Plot,
  www.itl.nist.gov/div898/handbook/eda/section3/scatterp.htm, and 4.4.4 How can I tell if a
  model fits my data?, www.itl.nist.gov/div898/handbook/pmd/section4/pmd44.htm. What the plot
  shows (a straight or bending pattern, a spread that changes), and why the plot comes before
  the number.
- Wikipedia, "Heteroskedasticity-consistent standard errors",
  en.wikipedia.org/wiki/Heteroskedasticity-consistent_standard_errors. Standard errors for
  errors of differing variances, as a sandwich of matrices, and HC3 among them.
- SciPy's documentation of `scipy.stats.pearsonr`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.pearsonr.html. The function the
  Toolbox calls.
- Qing, C., & Valliant, R. (2024). Extending Cochran's Sample Size Rule to Stratified Simple
  Random Sampling. Slides, Federal Committee on Statistical Methodology conference,
  www.statspolicy.gov/assets/fcsm/files/docs/2024-conference-docs/H/H1.2_Qing.pdf, slide 5.
  Cochran's rule (Cochran 1977, p. 42), more than 25 times the squared skew in rows, so that a
  nominal 95% interval for a mean covers at least 94 times in 100.

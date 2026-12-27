# Welch's ANOVA

Level: Black Belt
Kind: Method
Runs as: `suite_tests: welch_anova`
Source checked: yes

## What it is

One-way ANOVA without the assumption that every group varies alike. It asks whether three or
more groups' means differ by more than chance alone would put between them, such as revenue at
each site. Like Welch's t-test for two groups, it weighs each group by its own spread, so a
small, widely spread group can't pull the answer as it can in the classic F-test.

## When the Toolbox runs or proposes it

explore's test grid runs it on every number Target against each Predictor with three or more
levels, and on every number Predictor against a category Target with three or more levels. It
always runs, never chosen by a check of the spreads. Kruskal-Wallis's test always runs beside
it, as its check, and Games-Howell's follow-up compares every pair of levels after it.

## What it assumes, and how the Toolbox checks

- **Rows independent of each other**; repeated Units are noted, as for Welch's t-test.
- **Each group's mean close to normal**, by Cochran's rule (at least 30 rows in each group, and
  more rows than 25 times its squared skew). Where a group fails, the claim names it and tells you
  to read Kruskal-Wallis's test beside it, and omega squared's interval becomes a bootstrap
  one. statsmodels notes the test can find gaps too often on strongly skewed data, which is why
  the rank test always sits beside it.
- **Not assumed: equal spreads.** Brown-Forsythe's p-value is given beside it.

Where a level holds one value repeated, its spread is 0 and the test can't weigh it: it gives no
p-value, and the note names the level and says to read Kruskal-Wallis's test, run beside it.

A level with fewer than 2 rows is left out, and the claim says so. Where both this test's and
Kruskal-Wallis's assumptions fail, the claim is shown greyed with the reason.

## Its effect size, and how to read it

In the Target's units: the largest gap between two levels' means, the higher less the lower,
with Games-Howell's interval, which allows for every pair compared. Then omega squared, the
share of the Target's spread that lies between the levels. "Revenue by site: largest gap
between two levels' means (south less east) $14.20 (95% interval $6.10 to $22.30); omega squared
0.031 (0.012 to 0.058). Welch's ANOVA: F = 9.8, df = 2 and 640, p < 0.001, n = 1,200."

## What it can't tell you

Which levels differ (read Games-Howell's table), or why. A small p-value with a gap of a few
cents is a precise small gap.

## Going further

Welch (1951) weighs each group's mean by `n / s^2`, compares the weighted spread of the means
with what chance gives, and corrects the denominator's degrees of freedom, as Welch's t-test
does. The Toolbox calls statsmodels' `anova_oneway(..., use_var="unequal")`, since SciPy has
Welch's ANOVA only from version 1.16; its own software checks hold F, both degrees of freedom
and p to statsmodels', and to SciPy's where SciPy has it.

## Sources

- Wikipedia, "One-way analysis of variance",
  en.wikipedia.org/wiki/One-way_analysis_of_variance, and "Welch's t-test",
  en.wikipedia.org/wiki/Welch%27s_t-test. The F-test of means, and Welch's generalization of
  his t-test to more than two groups for when the spreads may differ.
- Wang, B., Fang, Y., & Jin, M. (2024). Statistical inference for chi-square statistics or
  F-statistics based on multiple imputation. Freely readable at arxiv.org/abs/2409.10812,
  section 2.3.1. Welch's test with weights `n / s^2` and its corrected denominator degrees of
  freedom.
- statsmodels' documentation of `statsmodels.stats.oneway.anova_oneway`,
  www.statsmodels.org/stable/generated/statsmodels.stats.oneway.anova_oneway.html. Welch's
  ANOVA as its default, `use_var="unequal"`, and that it can become liberal on strongly
  skewed data.
- SciPy's documentation of `scipy.stats.f_oneway`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.f_oneway.html. Welch's ANOVA by
  `equal_var=False`, added in version 1.16.0.
- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.5.4 One-Factor ANOVA,
  www.itl.nist.gov/div898/handbook/eda/section3/eda354.htm. The question one-way ANOVA answers.
- Qing, C., & Valliant, R. (2024). Extending Cochran's Sample Size Rule to Stratified Simple
  Random Sampling. Slides, Federal Committee on Statistical Methodology conference,
  www.statspolicy.gov/assets/fcsm/files/docs/2024-conference-docs/H/H1.2_Qing.pdf, slide 5.
  Cochran's rule (Cochran 1977, p. 42), more than 25 times the squared skew in rows, so that a
  nominal 95% interval for a mean covers at least 94 times in 100.

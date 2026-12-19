# Kruskal-Wallis test

Level: Black Belt
Kind: Method
Runs as: `suite_tests: kruskal_wallis`
Source checked: yes

## What it is

The rank test of three or more groups, the rank-based form of one-way ANOVA. Every value from
every group is put in one order, and the test asks whether some groups' values sit higher in
that order than others' by more than chance would put them.

## When the Toolbox runs or proposes it

explore's test grid always runs it beside Welch's ANOVA, as that test's check, counted once
with it in Benjamini-Hochberg's adjustment; where the two disagree at the 5% level, the claim
says so. It also runs on its own for an ordered Target (such as a rating) against a Predictor
with three or more levels.

## What it assumes, and how the Toolbox checks

- **Rows independent of each other.**
- **At least 5 rows in each group**, for its chi-square p-value (NIST asks for more than 4).
  Where a group has fewer, the outcome names the group and says the p-value is rough; where
  Welch's ANOVA fails its own assumption too, the claim is shown greyed with both reasons.

The Toolbox reads it as a **difference in distribution** between the groups, never as a
difference in medians alone: groups with the same median but different shapes or spreads can
differ by this test.

## Its effect size, and how to read it

Epsilon squared, bias-corrected, the share of the ranks' spread that lies between the groups less
what chance alone puts there, from 0 to 1, with a bootstrap interval. It is standardized only:
"Revenue by site: epsilon squared, bias-corrected, 0.027 (95% interval 0.010 to 0.049).
Kruskal-Wallis's test: H = 34.7, df = 2, p < 0.001, n = 1,200." Read Welch's ANOVA beside it for
the gap in dollars.

## What it can't tell you

Which groups differ, or where in the distribution. Read the box plots per level.

## Going further

H compares each group's mean rank with the mean rank of all the rows, scaled so that, when the groups
share one distribution, it follows a chi-square distribution on k - 1 degrees of freedom;
SciPy corrects it for ties. The Toolbox's own software checks hold H and p to SciPy's `kruskal`.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 7.4.1 How can we compare several
  populations with unknown distributions (the Kruskal-Wallis test)?,
  www.itl.nist.gov/div898/handbook/prc/section4/prc41.htm. The test, its statistic, its
  chi-square on k - 1 degrees of freedom, and the rule of more than 4 rows a group.
- Wikipedia, "Kruskal-Wallis test", en.wikipedia.org/wiki/Kruskal%E2%80%93Wallis_test. The
  test as one-way ANOVA on ranks, H from the groups' mean ranks, and that it reads as a test of
  medians only when the shapes and spreads are alike.
- SciPy's documentation of `scipy.stats.kruskal`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.kruskal.html. The function the
  Toolbox calls, and its H corrected for ties.

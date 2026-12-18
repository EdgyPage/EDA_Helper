# Mann-Whitney test

Level: Black Belt
Kind: Method
Runs as: `suite_tests: mann_whitney`
Source checked: yes

## What it is

A rank test of two groups, also called the Wilcoxon rank-sum test. Put every value from both
groups in one order and ask whether one group's values tend to sit higher in it than the
other's: whether a value drawn from one group tends to be larger than one drawn from the other.
It reads only the order of the values, so a few extreme values weigh no more than any others.

## When the Toolbox runs or proposes it

explore's test grid always runs it beside Welch's t-test, on every pair that test runs on, as a
check that the result doesn't rest on how the values are spread. It is that test's check, not a
second finding, so Benjamini-Hochberg's adjustment counts the pair once. It also runs on its
own for an ordered Target (such as a rating of low, mid and high) against a Predictor with two
levels, since an ordered column has an order but no mean. Where the two tests disagree at the
5% level, the claim says so and asks you to read both.

## What it assumes, and how the Toolbox checks

Rows independent of each other, as every test here assumes. It assumes nothing about how the
values are spread. SciPy picks an exact p-value for small groups without ties, and a normal
approximation with a correction for ties otherwise.

The Toolbox reads it as a **difference in distribution** between the groups, never as a
difference in medians alone: two groups with the same median but different shapes or spreads
can differ by this test. Only if the two groups' shapes and spreads look alike in their box
plots is it fair to read it as a shift of one group's values against the other's.

## Its effect size, and how to read it

The difference in medians first, in the Target's units, with its bootstrap interval; then the
rank-biserial correlation, from -1 to 1. "Delivery days, weekend less weekday: difference in
medians 1.0 day (95% interval 0.5 to 1.5); rank-biserial correlation 0.18 (0.11 to 0.25).
Mann-Whitney's test: U = 412,000, p = 9e-10, n = 1,800." For an ordered Target only the
rank-biserial correlation is given, since the gap between two levels' codes has no units.

## What it can't tell you

Where in the distribution the groups differ: in the middle, the spread or a tail. Read the box
plots for that. Nor why they differ.

## Going further

U counts, over every pair of one value from each group, how often the second group's is larger
(a tie counts a half). U divided by the number of pairs is the chance that a value from the
second group beats one from the first, and the rank-biserial correlation is twice that, less 1.
The Toolbox calls SciPy's `mannwhitneyu` with the second level first, so U belongs to the
second level, and its own software checks hold U and p to SciPy's.

## Sources

- Wikipedia, "Mann-Whitney U test", en.wikipedia.org/wiki/Mann%E2%80%93Whitney_U_test. The
  test and its other name, U as a count of pairs with ties counted a half, U over the number
  of pairs as the chance one group's value is larger, its link to the rank-biserial
  correlation, and that it is a test of medians only when the shapes and spreads are alike.
- SciPy's documentation of `scipy.stats.mannwhitneyu`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.mannwhitneyu.html. Its hypothesis
  of the same distribution, U for the first sample given, and its exact p-value (a group of 8
  or fewer, no ties) and tie-corrected normal approximation.

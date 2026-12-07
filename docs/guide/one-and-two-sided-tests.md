# One- and two-sided tests

Level: Green Belt
Kind: Method
Runs as: `suite_tests.outcomes_of`, `streamed_fits.one_sided_coefficient`
Source checked: yes

## What it is

A two-sided test asks whether the Target differs with the Predictor either way: higher or
lower. A one-sided test asks only one way, the way a hypothesis named before the run: that the
Predictor goes with the Target higher ("greater") or lower ("less"). Where the comparison is of
two groups, "greater" means the second group's value is the higher, in the grouping column's
category order: "yes" against "no" for a yes/no column. Its p-value counts only the results
that lean that way, so a difference of the same size reaches the bar with fewer rows, and a
difference the other way is never counted for the hypothesis. In place of an interval it gives
one bound: a 95% lower bound for "greater", a 95% upper bound for "less", the other end left
open.

## When the Toolbox runs or proposes it

Only for a declared hypothesis, in explore's Predictors against Targets step: each hypothesis
in the Run file's `objective.hypotheses` has a `direction`, "two-sided" (the default),
"greater" or "less". Every exploratory test stays two-sided, since no direction was named
before the run saw the rows.

A direction of "greater" or "less" runs one-sided each test that has a one-sided form: Welch's
t-test, the paired t-test, the two-proportion z-test, Mann-Whitney's and Wilcoxon's signed-rank
tests, and Pearson's and Spearman's correlation tests. A test with no one-sided form runs
two-sided, and the claim says so and why: Welch's ANOVA, Kruskal-Wallis's test and the
chi-square test compare three or more groups or a whole table, where a difference has no one
way to go, and Fisher's exact test, run where an expected count is under 5, is read two-sided.
A single coefficient of a streamed model fit has its one-sided form too, read from the same t
or normal distribution as its two-sided p-value.

Each one-sided p-value is judged at 1 minus the run's confidence level, inside Holm's
adjustment with the other declared hypotheses on the same Target. The Test ledger's row names
the direction.

## What it assumes, and how the Toolbox checks

That the direction was chosen before the run saw its results, as the Objective is. Choosing
the direction after seeing the difference can make the p-value look smaller without new evidence. The
Run file holds the direction beside the hypothesis, and the Toolbox takes it from there
alone. Each test
keeps its own assumptions, checked as for the two-sided test.

## Its effect size, and how to read it

The same effect sizes as the two-sided test, each with a one-sided bound at the run's level.
Where the bound lies on the declared side of 0, the claim gives the least the difference may
be, at the run's level: "at least 9.5 dollars higher (95% lower bound, one-sided as declared; n
= 1,200), estimated at 12 dollars higher". A 95% one-sided bound is the same number as the
matching end of a 90% two-sided interval, since all 5% sits in one tail.

Where the estimate went the other way, the claim says so plainly, with its size: "the estimate
went the other way from the one declared: 4 dollars lower". A one-sided test can't count that
for the hypothesis, but the rows still show it. Its p-value is then most often above 0.5, near
1 where the rows lean the other way clearly: a p-value of 1 there is not an error.

## What it can't tell you

Whether a difference the other way is real: the one-sided test of the declared direction isn't
built to find it, and its p-value says nothing about it. Read an estimate the other way as a
reason to look again, with a new hypothesis on new rows, not as a finding. A one-sided bound
says how small the difference may be on the declared side, not how large; the open end has no
limit.

## Sources

- Wikipedia, "One- and two-tailed tests", en.wikipedia.org/wiki/One-_and_two-tailed_tests: a
  one-tailed test counting results in one direction only. For a symmetric test that doubles
  the smaller tail to get a two-sided p-value, the one-sided value in that tail is half as large.
- SciPy's documentation of `scipy.stats.ttest_ind`, `mannwhitneyu`, `pearsonr` and
  `spearmanr`: the `alternative` argument, "two-sided", "greater" or "less", and the one-sided
  confidence interval's open end.
- statsmodels' documentation of `proportions_ztest`: the `alternative` argument, "larger" or
  "smaller", for a one-sided test of two proportions.

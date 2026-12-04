# Rank-biserial correlation (Mann-Whitney)

Level: Beyond
Kind: Method
Runs as: `effect_sizes.rank_biserial`
Source checked: no

## What it is

The effect size of the Mann-Whitney test. Take every pair of one value from each group: it is
the share of pairs where the first group's value is larger, less the share where it is smaller.
It runs from -1 (every value in the first group is smaller) through 0 (each is as likely to be
larger as smaller) to 1 (every one is larger).

## When the Toolbox runs or proposes it

explore's test grid runs Mann-Whitney beside Welch's t-test for every numeric Target against a
Predictor with two levels, as a check that a result doesn't rest on a few extreme values, and
gives the rank-biserial correlation with it, second, after the difference in medians in business
units.

## What it assumes, and how the Toolbox checks

It assumes nothing about how the values are spread. Its interval is Brunner and Munzel's
interval for the probability that a value from the first group is larger, moved onto the -1 to 1
scale; it holds even when one group is more spread out than the other, and it is rough with
fewer than about 10 rows in a group. Since it doesn't lean on the mean being close to normal, it
is always this interval, never the bootstrap. When the two groups don't overlap at all, the
interval can't be made: the Report gives the measure, -1 or 1, without one, and says why.

## Its effect size, and how to read it

"Orders at the south site take a median 0.6 days longer (95% interval 0.3 to 0.9, n = 400); in
64% of pairs the south site's is the longer (rank-biserial 0.28, 0.16 to 0.40)."

## What it can't tell you

How much longer in days: read the difference in medians, which is a separate measure. The
Mann-Whitney test itself compares whole distributions, so the Toolbox words the test's result as
a difference in distribution, never as a difference in medians.

## Going further

`r = 2 U / (n1 n2) - 1`, with U the Mann-Whitney statistic of the first group, which counts the
pairs where its value is larger, ties counted half (Wendt 1972; Kerby 2014). Of the 9 pairs from
1, 3, 5 against 2, 4, 6, three favour the first group, so r = 3/9 - 6/9 = -1/3.

## Sources

- Wendt, H. W. (1972). Dealing with a common problem in social science: a simplified
  rank-biserial coefficient of correlation based on the U statistic. European Journal of Social
  Psychology, 2(4), 463-465. The measure.
- Kerby, D. S. (2014). The simple difference formula: an approach to teaching nonparametric
  correlation. Comprehensive Psychology, 3, 11.IT.3.1. The pairs reading.
- Brunner, E., & Munzel, U. (2000). The nonparametric Behrens-Fisher problem: asymptotic theory
  and a small-sample approximation. Biometrical Journal, 42(1), 17-25. The interval, as
  statsmodels' `rank_compare_2indep` gives it.

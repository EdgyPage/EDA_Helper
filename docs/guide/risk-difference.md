# Difference in shares (risk difference)

Level: Green Belt
Kind: Method
Runs as: `effect_sizes.risk_difference`
Source checked: no

## What it is

For a yes/no Target, such as "order returned", the difference between two groups' shares of yes,
written in percentage points: 12% returned at one site against 8% at the other is a difference
of 4 points. It is the yes/no Target's effect in business units.

## When the Toolbox runs or proposes it

explore's test grid gives it first, before the odds ratio, for a yes/no Target against a
Predictor with two levels, beside the chi-square or Fisher's exact test.

## What it assumes, and how the Toolbox checks

Each group's rows are independent of each other. Its interval is Newcombe's hybrid score
interval, which holds for small groups and for shares near 0% or 100%, where the textbook "plus
or minus 1.96 standard errors" interval fails; so the Toolbox's rule for small groups doesn't
apply, and it is always this interval, never the bootstrap. Each value must be yes or no (True
or False, or 1 or 0), or the Toolbox refuses.

## Its effect size, and how to read it

"Returns run 4 percentage points higher at the north site (12% against 8%; 95% interval 1.5 to
6.6 points, n = 2,400)."

## What it can't tell you

How the difference compares with how common yes is: 4 points matters more on 5% than on 50%.
Read the two shares beside it, and the odds ratio.

## Going further

The interval joins each group's Wilson score interval (Newcombe 1998, method 10). The Toolbox's
own software checks hold it to Newcombe's example (a): 56 of 70 against 48 of 80, a difference
of 0.2, with an interval of 0.0524 to 0.3339.

## Sources

- Newcombe, R. G. (1998). Interval estimation for the difference between independent
  proportions: comparison of eleven methods. Statistics in Medicine, 17(8), 873-890. The
  interval, and the worked example the tests hold.
- statsmodels' `confint_proportions_2indep` with `method="newcomb"`, which the Toolbox calls.

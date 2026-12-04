# Odds ratio

Level: Black Belt
Kind: Method
Runs as: `effect_sizes.odds_ratio`
Source checked: no

## What it is

For a yes/no Target, the odds of yes in one group over the odds of yes in another. The odds are
yes against no: 20% yes is odds of 1 to 4, or 0.25. An odds ratio of 2 means the odds of yes are
twice as high in the first group; 1 means the same.

## When the Toolbox runs or proposes it

explore's test grid gives it second, after the difference in shares, for a yes/no Target against
a Predictor with two levels. It is also the scale a logistic model's coefficients are read on.

## What it assumes, and how the Toolbox checks

Each group's rows are independent of each other. The Toolbox gives the conditional maximum
likelihood estimate (the odds ratio that best fits the table once each row's and column's total
is taken as fixed) with Fisher's exact interval. That interval is exact for small groups and
still works for a group where every value is yes, or every one no, so the Toolbox's rule for
small groups doesn't apply: it is always this interval, never the bootstrap. Each value must be
yes or no, or the Toolbox refuses.

## Its effect size, and how to read it

"Returns run 4 percentage points higher at the north site (12% against 8%, n = 2,400); the odds
of a return are 1.6 times as high there (95% interval 1.2 to 2.1)." Read the shares and points
first: when yes is common, an odds ratio reads larger than the ratio of the two shares (12% over
8% is 1.5).

## What it can't tell you

How many more yeses to expect: that is the difference in shares.

## Going further

With a and b the first group's yes and no, and c and d the second's, the sample odds ratio is
`(a d) / (b c)`. The conditional estimate is a little closer to 1 in small tables, and its exact
interval comes from Fisher's exact test. The Toolbox's own software checks hold it to Fisher's
tea-tasting table, 3 and 1 against 1 and 3, where R's `fisher.test` gives 6.408309.

## Sources

- Fisher, R. A. (1935). The Design of Experiments. Oliver and Boyd. The tea-tasting table.
- Agresti, A. (2013). Categorical Data Analysis, 3rd ed., Wiley, sections 2.3 and 3.5. The
  measure and its conditional estimate.
- SciPy's `scipy.stats.contingency.odds_ratio`, which the Toolbox calls.

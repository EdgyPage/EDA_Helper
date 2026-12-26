# VIF, the variance inflation factor

Level: Black Belt
Kind: Method
Runs as: `collinearity.vif_table`
Source checked: yes

## What it is

How much a Predictor overlaps with the other Predictors: how many times that overlap multiplies
the variance of the Predictor's estimated effect in a model, compared with a Predictor that
overlaps with none. A VIF of 1 means no overlap; a VIF of 9 means the effect's variance is nine
times as large, and its interval three times as wide. It answers "can a model tell this
Predictor's effect apart from the others'?"

## When the Toolbox runs or proposes it

explore's collinearity step gives every Predictor's VIF, from the Predictors alone, never a
Target. It always runs. A VIF over 5 is flagged, and one of 10 or more starts the pruning
Proposal (see that entry). A category's VIF is its GVIF on a VIF's scale (see the GVIF entry).

## What it assumes, and how the Toolbox checks

Nothing about how the values are spread: it is worked out from the Predictors' correlations. It
reads only the rows where every Predictor has a value, and states how many. A Predictor that
holds one value in those rows is refused, since it can't overlap or explain anything. A
`<name>_was_missing` column that prepare made is always no there, so where you offer it beside its
number or category, explore leaves it out, marks the gaps itself where it fills them, and warns of
it in the Run plan. A Predictor that is an exact copy or exact sum of others has an endless VIF, which the table shows as inf.

## Its effect size, and how to read it

"price_usd's VIF is 35.7 (n = 2,000)": its estimated effect's interval would be about six times
(the square root of 35.7) as wide as without the overlap. The thresholds, 5 to flag and 10 for
serious, are a common rule of thumb, not a law: whether an overlap matters depends on how many
rows there are and how large the effect is.

## What it can't tell you

Which other Predictors a Predictor overlaps with (the condition indices and the pruning
Proposal's groups say that), or anything about a Target. Overlap alone doesn't bias a model's
estimates: it widens their intervals. Predictions hold up as long as new data overlaps the same
way.

## Going further

`VIF = 1 / (1 - R²)`, where R² is the share of the Predictor's variance the other Predictors
account for in a regression of it on them. The VIFs of all the Predictors at once are the
diagonal of the inverse of their correlation matrix, which is how the Toolbox works them out: one
small matrix, built a chunk of rows at a time, whatever the number of rows.

## Sources

- Wikipedia, "Variance inflation factor", en.wikipedia.org/wiki/Variance_inflation_factor.
  `VIF = 1 / (1 - R²)` from a regression of the Predictor on the others, that its square root is
  how many times wider the standard error is, and the thresholds of 10 (Kutner and colleagues)
  and 5 (Sheather).
- Wikipedia, "Ordinary least squares", en.wikipedia.org/wiki/Ordinary_least_squares. That least
  squares is unbiased under strict exogeneity, with only exact overlap ruled out, and that as the
  overlap grows the standard errors grow, reducing precision.
- Wikipedia, "Multicollinearity", en.wikipedia.org/wiki/Multicollinearity. That overlap widens
  standard errors without necessarily reducing predictive performance, and that predicting
  outside the narrow band the overlapping Predictors lie in is extrapolation.
- statsmodels' documentation of `variance_inflation_factor`,
  www.statsmodels.org/stable/generated/statsmodels.stats.outliers_influence.variance_inflation_factor.html.
  The measure, with its advice that over 5 is highly collinear; the Toolbox's own software
  checks compare it with this function.

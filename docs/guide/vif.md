# VIF, the variance inflation factor

Level: Black Belt
Kind: Method
Runs as: `collinearity.vif_table`
Source checked: no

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
holds one value in those rows is refused, since it can't overlap or explain anything. A Predictor
that is an exact copy or exact sum of others has an endless VIF, which the table shows as inf.

## Its effect size, and how to read it

"price_usd's VIF is 35.7 (n = 2,000)": its estimated effect's interval would be about six times
(the square root of 35.7) as wide as without the overlap. The thresholds, 5 to flag and 10 for
serious, are a rule of thumb (James, Witten, Hastie and Tibshirani, 2021), not a law: whether an
overlap matters depends on how many rows there are and how large the effect is.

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

- James, Witten, Hastie and Tibshirani, An Introduction to Statistical Learning, 2nd ed. (2021),
  section 3.3.3, "Collinearity", freely readable from the authors' site: the measure, and the
  rule of thumb that a VIF over 5 or 10 shows a problem.
- Wikipedia, "Variance inflation factor": `VIF = 1 / (1 - R²)`, and the thresholds of 10 and 5.
- statsmodels' documentation of `variance_inflation_factor`, which the Toolbox's own software
  checks compare it with.

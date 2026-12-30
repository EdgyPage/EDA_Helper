# Robust regression

Level: Black Belt
Kind: Method
Runs as: `suite_models: robust_regression`, `suite_models.outlier_check_of`
Source checked: yes

## What it is

A straight-line regression, as OLS is, that gives rows with very large misses less weight. OLS
squares every miss, so a few rows far off the line (a mistyped order of $90,000, a day the system
double-counted) can pull its coefficients a long way. Robust regression with Huber's weights
treats small misses as OLS does and large ones by their size, not its square, so those rows pull
it far less.

## When the Toolbox runs or proposes it

explore proposes it for a decimal-number Target when such rows seem to pull OLS: on the stated
sample of Training rows, robust regression and OLS are both fitted on the full list of Predictors,
and if any coefficient of the robust fit lies outside OLS's interval at the run's confidence level
on the same rows, that is a sign a few rows with large misses, or misses spread more on one side,
pull OLS. It is a Proposal citing the model checks' table, never a silent switch: once a Decision
accepts it, it is fitted beside OLS on the full and pruned lists, and the Validation part scores
both. It is fitted on the stated, seeded sample of at most 200,000 Training rows.

## What it assumes, and how the Toolbox checks

- A straight-line relation, as OLS's: gradient boosting, fitted beside it, shows bends.
- The large misses are rows to weigh less, not the story itself. Look at those rows: a run of
  real, extreme days may be what matters, and the median quantile regression, which always runs,
  reads them another way.
- Rows independent of each other; the scores' intervals resample whole Units.
- That the fit converges, which means more steps would barely change it. The solver can stop early
  where the line passes exactly through over half the rows. Their misses are then 0, so the usual
  miss is 0 too, which leaves the solver nothing to measure the large misses against, and the
  standard errors are missing. The Model card says when a fit stopped without converging. Its scores
  still measure the model as it was fitted. Two terms that say the same thing, such as two columns
  missing on the same rows, share one effect between them, and neither has a standard error. Compare its coefficients with OLS's before you use them.
  Where one lies outside OLS's interval, it is a sign that a few rows with large misses pull the
  straight line, or that misses spread more on one side, as with a skewed Target. Look at the rows
  with large misses first.

## Its effect size, and how to read it

Each coefficient in business units with its interval at the run's confidence level, as OLS's: "each
extra staff member goes with $2.05 more revenue a day (95% interval $1.70 to $2.40)". Set beside
OLS's: where they part, the check's row names the term and how far apart they are in OLS's standard
errors. A coefficient outside OLS's interval is a sign that a few rows with large misses, or misses
spread more on one side (a skewed Target), pull OLS's straight line. A smaller gap isn't taken as a
sign of either. No gap, large or small, says which fit is right. Look at the rows with large misses
before you rest a conclusion on either.

## What it can't tell you

Which rows are wrong: a row it weighs down may be a mistake or a rare, real day. Why the Target
moves, as for any coefficient.

## Going further

Huber's weights: a row whose miss, over the scale of the misses, is within 1.345 keeps weight 1;
beyond, its weight is 1.345 over that size. The scale is the misses' median absolute size over
0.6745, which matches the standard deviation for bell-curve misses. The fit alternates weights and
weighted least squares until the sum of Huber's ρ settles, as statsmodels' RLM does; the Toolbox
writes the same steps itself, since RLM held over 500 MB on 200,000 rows. Its standard errors are
Huber's H1, RLM's default.

## Sources

- Wikipedia, "Robust regression", en.wikipedia.org/wiki/Robust_regression: least squares'
  sensitivity to rows far off the line, since squaring gives a large miss outsized pull, and
  Huber's M-estimation.
- Wikipedia, "Huber loss", en.wikipedia.org/wiki/Huber_loss: the loss, a square for small misses
  and the miss's size for large ones.
- statsmodels' documentation, "HuberT" and "HuberT.weights",
  www.statsmodels.org/stable/generated/statsmodels.robust.norms.HuberT.html and
  www.statsmodels.org/stable/generated/statsmodels.robust.norms.HuberT.weights.html: the constant
  1.345 and the weight, 1 up to it and 1.345 over the miss's size beyond.
- statsmodels' documentation, "RLM.fit",
  www.statsmodels.org/stable/generated/statsmodels.robust.robust_linear_model.RLM.fit.html: the
  start from OLS, the scale by median absolute deviation, the stop on the change in deviance, and
  H1 standard errors by default, which the Toolbox's fit matches.
- statsmodels' documentation, "mad",
  www.statsmodels.org/stable/generated/statsmodels.robust.scale.mad.html: the median absolute
  size over 0.6745, so it matches the standard deviation for bell-curve misses.

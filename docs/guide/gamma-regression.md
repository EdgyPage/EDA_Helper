# The Gamma model

Level: Black Belt
Kind: Method
Runs as: `suite_models: gamma_regression`, `suite_models.skew_checks_of`
Source checked: yes

## What it is

A regression for a Target that is always above zero and has a long right tail, such as order value
or days to deliver. Like OLS it predicts the Target from every Predictor at once, but it assumes
the misses grow with the prediction: a $1,000 order misses by more dollars than a $50 one. It
works through a log (the log link), so each coefficient, exponentiated, is how many times the
predicted mean is multiplied by one more unit of its Predictor, the others held fixed. Unlike OLS
on the log, it predicts the mean in the Target's own units directly, with nothing to correct
afterwards.

## When the Toolbox runs or proposes it

explore proposes it for a decimal-number Target whose values are all above zero, when Box–Cox on
OLS's residuals (see "Box–Cox from a model's residuals") puts λ's interval, at the run's confidence
level, wholly below 1: a sign the misses grow with the Target's level. An interval lying wholly
within 0.9 to 1.1, such as 0.93 to 0.97, proposes nothing even so: λ that near 1, which leaves the
Target as it is, says the misses grow only slightly with its level, and with many rows the interval
leaves out 1 even for growth that slight. Those bounds are the user's choice, with no published
source. Log-OLS is proposed beside it, from the same evidence. Each is a Proposal citing the model
checks' table; once a Decision accepts it, the model is fitted on the full and pruned lists of
Predictors, beside OLS, never in its place, and the Validation part scores them all. A Target with a
zero or a negative in the Training part gets neither, and the table says why. It reads every
complete row of the Training part, a chunk of rows at a time.

## What it assumes, and how the Toolbox checks

- Every Target value above zero; the fit is refused otherwise, with a warning that proposes OLS
  and quantile regression, which always run and read zeros and negatives (log-OLS needs values
  above zero too).
- A spread that grows in step with the mean (the misses' size a fixed share of the prediction).
  Its standard errors are HC0's, which stay close to right when that share drifts (the OLS with
  HC3 entry explains the HC standard errors).
- Rows independent of each other; the scores' intervals resample whole Units.

## Its effect size, and how to read it

Each coefficient with its interval at the run's confidence level, on the log scale: exp(coefficient)
is the multiple. "Orders from the south site are 1.18 times the north's order value (95% interval
1.12 to 1.24), the other Predictors held fixed": 18% higher. Its predictions are scored on the
Validation part as every model is, in the Target's units.

## What it can't tell you

Why the Target moves: a coefficient is an association with the other Predictors held fixed. And
whether it beats OLS or log-OLS: only the Validation scores say that.

## Going further

log(mean of the Target) = b₀ + b₁x₁ + …, and the variance is φ times the mean squared, φ the
dispersion, estimated as Pearson's χ² over its degrees of freedom. Fitted by maximum likelihood
with iteratively reweighted least squares, one pass over the rows per step. OLS on the log and
the Gamma model answer nearly the same question; they part where the spread of the log-scale
misses changes along the Predictors, which the one smearing factor log-OLS multiplies every
prediction by can't follow, and the Gamma model needs no such factor.

## Sources

- Wikipedia, "Gamma distribution", en.wikipedia.org/wiki/Gamma_distribution: sections
  "Definitions" and "Properties", values above zero, a right skew, the mean αθ and the
  variance αθ², so the variance grows with the mean squared at a fixed shape.
- Wikipedia, "Generalized linear model", en.wikipedia.org/wiki/Generalized_linear_model:
  sections "Overview" and "Model components", the link and the variance as a function of the
  mean; section "Fitting", maximum likelihood by iteratively reweighted least squares.
- statsmodels' documentation, "statsmodels.genmod.families.family.Gamma",
  www.statsmodels.org/stable/generated/statsmodels.genmod.families.family.Gamma.html: the Gamma
  family takes the log link, and its variance function is the mean squared.
- statsmodels' documentation, "statsmodels.genmod.generalized_linear_model.GLM.fit",
  www.statsmodels.org/stable/generated/statsmodels.genmod.generalized_linear_model.GLM.fit.html:
  the Gamma family's scale (φ) is Pearson's χ² over the residual degrees of freedom, fitted by
  IRLS, which the Toolbox's streamed fit matches.
- Wikipedia, "Smearing retransformation", en.wikipedia.org/wiki/Smearing_retransformation: the
  correction a logged model needs back on the Target's scale, one factor from one spread.

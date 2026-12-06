# Log-OLS: OLS on the Target's log

Level: Black Belt
Kind: Method
Runs as: `suite_models: log_ols`, `suite_models.skew_checks_of`
Source checked: yes

## What it is

OLS fitted to the log of a Target that is always above zero, such as order value. On the log scale
the misses of a right-skewed Target are often even and its relation to the Predictors straighter,
so OLS reads it well there. Each coefficient is then a change in the log: rows one unit higher on
a Predictor have a Target exp(coefficient) times as large. Its predictions are brought back to the
Target's units by smearing (see "Smearing"), since exp of a predicted log gives a value nearer the
median than the mean.

## When the Toolbox runs or proposes it

explore proposes it, with the Gamma model, for a decimal-number Target whose values are all above
zero, when Box–Cox on OLS's residuals (see "Box–Cox from a model's residuals") puts λ's interval, at
the run's confidence level, wholly below 1, a sign the misses grow with the Target's level, unless
the interval lies wholly within 0.9 to 1.1 (the Gamma model's entry says why). It is a Proposal
citing the model checks' table, never a silent switch: once a Decision accepts it, it is fitted on
the full and pruned lists of Predictors beside OLS, and the Validation part scores both in the
Target's units. It reads every complete row of the Training part, a chunk of rows at a time, with
HC3 standard errors, as OLS does.

## What it assumes, and how the Toolbox checks

- Every Target value above zero: the fit is refused otherwise, and the warning proposes OLS and
  quantile regression, which always run and read zeros and negatives (the Gamma model needs values
  above zero too).
- A straight-line relation on the log scale, with misses of the same spread along it: smearing
  leans on that even spread, and where it widens, the Gamma model, which needs no correction, is
  the better reading of the mean.
- Rows independent of each other; the scores' intervals resample whole Units.

## Its effect size, and how to read it

Each coefficient with its interval at the run's confidence level, on the log scale. A coefficient of
0.05 means rows one unit higher on the Predictor have a Target about 5% higher; in general the
change is exp(coefficient) − 1, so 0.5 means about 65% higher, not 50%: "each extra staff member
goes with 3.1% more revenue a day (95% interval 2.2% to 4.0%), the other Predictors held fixed".

## What it can't tell you

Why the Target moves, as for any coefficient. Whether the log was the right scale: the Validation
part's scores against OLS and the Gamma model say which reads the Target best.

## Going further

The model is log(y) = b₀ + b₁x₁ + … + e. Where e is symmetric, exp of the predicted log
estimates the median of y (for a log-normal y, the median is exp(μ) and the mean exp(μ + σ²/2));
the mean is exp of the predicted log times the mean of exp(e), which Duan's smearing estimate
takes from the residuals themselves, whatever their shape. The Toolbox keeps the Training
residuals and multiplies every prediction by that one factor.

## Sources

- Wikipedia, "Ordinary least squares", en.wikipedia.org/wiki/Ordinary_least_squares: lead, the
  fit; section "Assumptions", fitting the log of the Target where its spread grows.
- Wikipedia, "Log-normal distribution", en.wikipedia.org/wiki/Log-normal_distribution: sections
  "Mode, median, quantiles" and "Arithmetic moments", median exp(μ) below the mean
  exp(μ + σ²/2), why exp of a mean log is the median, not the mean.
- Wikipedia, "Smearing retransformation", en.wikipedia.org/wiki/Smearing_retransformation:
  the correction a logged model needs back on the Target's scale, one factor from one spread,
  and Duan's (1983) smearing estimate.
- R documentation (CRAN), Hmisc's "transace" page, which documents `smearingEst`,
  search.r-project.org/CRAN/refmans/Hmisc/html/transace.html: Duan's smearing estimate of the
  mean, the mean of the back-transformed prediction plus each residual, with no shape assumed
  for the residuals.

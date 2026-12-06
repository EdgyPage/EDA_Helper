# The overdispersion check

Level: Black Belt
Kind: Method
Runs as: `suite_models.overdispersion_of`, `suite_models.overdispersion_check_of`
Source checked: yes

## What it is

A check of whether a count Target spreads more widely than Poisson regression assumes. A Poisson
count's variance equals its mean; business counts often vary more. The check gives two numbers after
Poisson regression is fitted: how many times as widely the counts spread as Poisson's (the Pearson
ratio, near 1 for Poisson counts), and α (alpha), how much of the mean's square the variance adds,
with its interval at the run's confidence level. statsmodels gives no α with an interval from a
Poisson fit, so the Toolbox writes the check.

## When the Toolbox runs or proposes it

explore runs it on every whole-number Target, around Poisson regression on the full list of
Predictors, over every complete row of the Training part, a chunk of rows at a time. When α's
interval lies above 0 and the counts' variance is at least 1.2 times what Poisson's allows, the
negative binomial model is proposed (see that entry). The 1.2 keeps a spread too slight to change
any reading from being proposed: at a million rows α's interval leaves out 0 for almost any
spread. Its row in the model checks' table gives both numbers either way.

## What it assumes, and how the Toolbox checks

- Poisson regression was fitted; if it wasn't, the table says so and nothing is proposed.
- The spread grows as the mean plus α times its square, the negative binomial's own form. α's
  standard error is robust (HC0) to that form being off.
- Rows independent of each other.

## Its effect size, and how to read it

The Pearson ratio, a plain multiple of variances: "the counts' variance is 1.8 times what
Poisson's allows", which is a spread (standard deviation) about 1.34 times as wide. And α with its
interval: "α 0.42 (95% interval 0.38 to 0.46, 600,000 Training rows)": at a mean of 5 complaints a
day, the variance is 5 + 0.42 × 25 = 15.5, about three times Poisson's.

## What it can't tell you

Where the extra spread comes from: a Predictor not offered, days that bunch, or Units that differ.
Nor whether the negative binomial model predicts better: the Validation part says that.

## Going further

Cameron and Trivedi's regression: with μ each row's expected count from Poisson regression, z =
((y − μ)² − y) / μ is regressed on μ with no constant. Under Poisson z is centred on 0 for every
row; under the negative binomial its mean is αμ, so the slope estimates α. The Pearson ratio is
the sum of (y − μ)² / μ over the residual degrees of freedom. Both are sums over rows, so the
check reads a million rows up to 100,000 at a time.

## Sources

- Wikipedia, "Overdispersion", en.wikipedia.org/wiki/Overdispersion: counts spread wider than a
  model allows, and the Poisson's spread, which can't be set apart from its mean.
- Wikipedia, "Negative binomial distribution",
  en.wikipedia.org/wiki/Negative_binomial_distribution: section "Alternative formulations", the
  variance as the mean plus α times its square.
- Wikipedia, "Poisson regression", en.wikipedia.org/wiki/Poisson_regression: the model the
  check reads around, whose mean equals its variance.
- R documentation (CRAN), the overdisp package's README,
  search.r-project.org/CRAN/refmans/overdisp/html/README.html: Cameron and Trivedi's (1990)
  regression, [(y − μ)² − y] / μ on μ with no constant, μ from the Poisson fit.
- R documentation (CRAN), AER's "dispersiontest",
  search.r-project.org/CRAN/refmans/AER/html/dispersiontest.html: the alternative
  Var(y) = μ + α μ², the negative binomial's, with α estimated by that auxiliary regression.
- statsmodels' documentation, "statsmodels.genmod.generalized_linear_model.GLM.fit",
  www.statsmodels.org/stable/generated/statsmodels.genmod.generalized_linear_model.GLM.fit.html:
  Pearson's χ² over the residual degrees of freedom as the dispersion.

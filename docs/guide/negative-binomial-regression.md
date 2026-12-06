# The negative binomial model

Level: Black Belt
Kind: Method
Runs as: `suite_models: negative_binomial_regression`
Source checked: yes

## What it is

A model for a count Target, such as complaints a day, whose counts spread more widely than Poisson
regression allows. Business counts often do: some days are quiet, others bunch up. It is Poisson
regression with one more number, α (alpha), which widens the spread: the variance is the mean plus
α times the mean squared. Its coefficients read as Poisson's do, through a log: each,
exponentiated, is how many times the expected count goes up with one more unit of its Predictor.

## When the Toolbox runs or proposes it

explore proposes it for a whole-number Target when the overdispersion check (see that entry) finds
the counts spread wider than Poisson's: α's interval, at the run's confidence level, above 0 and the
variance at least 1.2 times what Poisson's allows. It is a Proposal citing the model checks' table;
once a Decision accepts it, it is fitted on the full and pruned lists of Predictors beside Poisson
regression, never in its place, and the Validation part scores both. It reads every complete row of
the Training part, a chunk of rows at a time.

## What it assumes, and how the Toolbox checks

- Counts: whole numbers of 0 or more; the fit is refused otherwise, and the warning proposes the
  always-run models.
- A variance of the mean plus α times its square (the form called NB2). α is estimated with the
  coefficients; the standard errors (HC0's; the OLS with HC3 entry explains the HC standard
  errors) treat α as known, as statsmodels' do, and stay close to right when the form is off.
- Rows independent of each other; the scores' intervals resample whole Units.

## Its effect size, and how to read it

Each coefficient's rate ratio, exp(coefficient), with its interval at the run's confidence level:
"weekend days go with 1.4 times the complaints of weekdays (95% interval 1.2 to 1.6)". α itself says
how much wider the spread is: at a mean of 4 complaints and α 0.5, the variance is 4 + 0.5 × 16 =
12, three times Poisson's 4.

## What it can't tell you

Why the count moves. Its coefficients are often close to Poisson's, and Poisson's HC0 intervals
stay close to right: what it changes is how far single days scatter around the prediction, so the
chances it gives of a high or a low count.

## Going further

log(expected count) = b₀ + b₁x₁ + …, fitted by maximum likelihood with iteratively reweighted
least squares, one pass over the rows per step, α taking one Newton step per pass on its log so
both settle together. Poisson regression is the case α = 0.

## Sources

- Wikipedia, "Negative binomial distribution",
  en.wikipedia.org/wiki/Negative_binomial_distribution: section "Alternative formulations", in
  regression the variance is the mean m plus m²/r, written m + α × m² with α = 1/r; section
  "Overdispersed Poisson", its use for counts spread wider than Poisson's.
- Wikipedia, "Poisson regression", en.wikipedia.org/wiki/Poisson_regression: the log link,
  exp(coefficient) as a multiple of the expected count, and section "Overdispersion and zero
  inflation", the negative binomial for counts whose variance passes their mean.
- statsmodels' documentation, "statsmodels.genmod.families.family.NegativeBinomial",
  www.statsmodels.org/stable/generated/statsmodels.genmod.families.family.NegativeBinomial.html:
  the family's variance μ + αμ², the log link, and α given to it as a fixed number.

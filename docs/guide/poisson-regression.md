# Poisson regression

Level: Black Belt
Kind: Method
Runs as: `suite_models: poisson`
Source checked: yes

## What it is

A model for a Target that counts, such as complaints a day: 0, 1, 2 and so on. It predicts the
expected count from the Predictors through a log, so each coefficient, exponentiated, is how
many times the expected count goes up with one more unit of its Predictor, the others held
fixed. It never predicts a negative count.

## When the Toolbox runs or proposes it

explore always fits it for a whole-number Target, on the full and the pruned lists of Predictors
(the pruned list is what is left once the collinearity step has dropped Predictors that repeat
each other; see the entry on VIF pruning), reading every complete row of the Training part a
chunk of rows at a time.

## What it assumes, and how the Toolbox checks

- Counts: whole numbers of 0 or more. A Target with negative or fractional values is refused,
  with a warning proposing to type it as a number so OLS is fitted instead.
- A spread equal to the mean, as a Poisson distribution has. Business counts often spread more.
  The standard errors are HC0's, which stay close to right in large samples when they do (the
  Logit entry says why HC0 here and HC3 for OLS), and explore proposes the negative binomial
  model when the counts spread more than Poisson's, judged by its own check (see the negative
  binomial model's entry).
- Rows independent of each other; the scores' intervals resample whole Units.

## Its effect size, and how to read it

Each coefficient, with its interval at the run's confidence level, is on the log scale:
exp(coefficient) is its rate ratio: "weekend days go with 1.4 times the complaints of weekdays (95%
interval 1.3 to 1.5)".

## What it can't tell you

Why the count moves; and with the spread wider than Poisson's, how far single days will scatter
around the expected count.

## Going further

log(expected count) = b₀ + b₁x₁ + …, fitted by maximum likelihood with iteratively reweighted
least squares.

## Sources

- Wikipedia, "Poisson regression", en.wikipedia.org/wiki/Poisson_regression: sections
  "Regression models" and "Interpretation of coefficients", the log link and exp(coefficient)
  as a multiple of the expected count; "Maximum likelihood-based parameter estimation"; and
  "Overdispersion and zero inflation", the mean equal to the variance, and the negative
  binomial where the counts spread wider.
- UCLA Statistical Methods and Data Analytics, "Poisson Regression | R Data Analysis Examples",
  stats.oarc.ucla.edu/r/dae/poisson-regression/: robust (HC0) standard errors for a mild
  breach of the mean equal to the variance (after Cameron and Trivedi, 2009), results read as
  incidence rate ratios, and negative binomial regression for counts spread wider.

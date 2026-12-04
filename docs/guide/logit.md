# Logit

Level: Black Belt
Kind: Method
Runs as: `suite_models: logit`
Source checked: no

## What it is

Logistic regression: a model of a yes/no Target, such as whether an order arrived late, that
gives each row a chance of a yes from its Predictors. It works on the log of the odds, the
chance of yes over the chance of no, so each coefficient says how the odds move with one more
unit of its Predictor, the others held fixed.

## When the Toolbox runs or proposes it

explore always fits it for a yes/no Target, on the full and the pruned lists of Predictors (the
pruned list is what is left once the collinearity step has dropped Predictors that repeat each
other; see the entry on VIF pruning). It reads every complete row of the Training part a few
thousand at a time, and is scored on the Validation part by AUC and calibration, with a
calibration curve.

## What it assumes, and how the Toolbox checks

- A straight line on the log-odds scale for each Predictor. Gradient boosting and the shallow
  tree beside it assume none.
- No level of a category, and no Predictor, that sorts yes from no on its own. Then the
  coefficients run off without end and the fit never settles: the Toolbox stops it, warns, and
  proposes merging that level or leaving out that Predictor. Rare levels are pooled before the
  fit for the same reason (see the entry on pooled rare levels).
- Rows independent of each other; the scores' intervals resample whole Units.

Its standard errors are HC0's, the sandwich form, which stay close to right in large samples
even when the rows spread more or less than the model expects, as when rows of one site move
together. OLS uses HC3, a small-sample refinement made for least squares; for Logit and Poisson
the libraries give HC0.

## Its effect size, and how to read it

Each coefficient, with its 95% interval, is on the log-odds scale: exp(coefficient) is its odds
ratio, read in business terms as a change in chance at typical values: "at the south site the
odds of a late order are 1.8 times the north site's (95% interval 1.5 to 2.2), about 12% late
against 7%".

## What it can't tell you

Why a row is late: a coefficient is an association, not what a change would bring about. A high
AUC on the Validation part says the model ranks rows well, not that its chances can be read as
they stand; the calibration curve says that.

## Going further

The model is log(p / (1 − p)) = b₀ + b₁x₁ + …, fitted by maximum likelihood with iteratively
reweighted least squares, one pass over the rows per iteration.

## Sources

- Wikipedia, "Logistic regression": the model, odds ratios and maximum likelihood.
- Wikipedia, "Separation (statistics)": why a Predictor that sorts yes from no stops the fit.

# Logit

Level: Black Belt
Kind: Method
Runs as: `suite_models: logit`
Source checked: yes

## What it is

Logistic regression: a model of a yes/no Target, such as whether an order arrived late, that
gives each row a chance of a yes from its Predictors. It works on the log of the odds, the
chance of yes over the chance of no, so each coefficient says how the odds move with one more
unit of its Predictor, the others held fixed.

## When the Toolbox runs or proposes it

explore always fits it for a yes/no Target, on the full and the pruned lists of Predictors (the
pruned list is what is left once the collinearity step has dropped Predictors that repeat each
other; see the entry on VIF pruning). It reads every complete row of the Training part a chunk
of rows at a time, and is scored on the Validation part by AUC and calibration, with a
calibration curve. The periods Workflow also fits it, on the Predictors it searches, as one of
the models whose misses in each group point to Leads. The effects Workflow fits it for a yes/no
Target as each Node's total-effect model (see that entry).

## What it assumes, and how the Toolbox checks

- A straight line on the log-odds scale for each Predictor. Gradient boosting and the shallow
  tree beside it assume none.
- No level of a category, and no Predictor, that sorts yes from no on its own. Then the
  coefficients run off without end and the fit never settles: the Toolbox stops it, warns, and
  proposes merging that level or leaving out that Predictor. Rare levels are pooled before the
  fit for the same reason (see the entry on pooled rare levels).
- Rows independent of each other; the scores' intervals resample whole Units.

Its standard errors are HC0's, the sandwich form, which don't lean on the model's own formula
for each row's spread. They assume independent rows, so they don't fix rows that move together,
as rows of one site may; and they don't rescue a model whose shape is wrong. OLS uses HC3, a
small-sample refinement made for least squares; for Logit and Poisson the libraries give HC0.

## Its effect size, and how to read it

Each coefficient, with its interval at the run's confidence level, is on the log-odds scale:
exp(coefficient) is its odds ratio, read in business terms as a change in chance at typical values:
"at the south site the odds of a late order are 1.8 times the north site's (95% interval 1.5 to
2.2), about 12% late against 7%".

## What it can't tell you

Why a row is late: a coefficient is an association, not what a change would bring about. A high
AUC on the Validation part says the model ranks rows well, not that its chances can be read as
they stand; the calibration curve says that.

## Going further

The model is log(p / (1 − p)) = b₀ + b₁x₁ + …, fitted by maximum likelihood with iteratively
reweighted least squares, one pass over the rows per iteration.

## Sources

- Wikipedia, "Logistic regression", en.wikipedia.org/wiki/Logistic_regression: sections 3.5 and
  3.6, the model on the log of the odds and exp(coefficient) as the odds' multiple for one more
  unit; section 6, maximum likelihood by iteratively reweighted least squares.
- Wikipedia, "Separation (statistics)", en.wikipedia.org/wiki/Separation_(statistics): sections
  "The phenomenon" and "The problem", a Predictor that sorts yes from no sends the estimates off
  to infinity, with huge standard errors.
- Wikipedia, "Heteroskedasticity-consistent standard errors",
  en.wikipedia.org/wiki/Heteroskedasticity-consistent_standard_errors: sections "Problem" and
  "Solution", the sandwich for independent rows, clustered standard errors as a separate
  extension, and that a robust covariance doesn't redeem a wrong logit model.

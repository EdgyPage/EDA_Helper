# The multinomial Logit

Level: Beyond
Kind: Method
Runs as: `suite_models: multinomial_logit`
Source checked: yes

## What it is

Logit for a Target of several classes with no order, such as the kind of shipment: parcel,
pallet or letter. It gives each row a chance of each class. Each class but the first gets its
own coefficients, read against the first class: how the odds of that class over the first move
with one more unit of a Predictor.

## When the Toolbox runs or proposes it

explore always fits it for a Target of up to 6 classes, on the full and the pruned lists of
Predictors (the pruned list is what is left once the collinearity step has dropped Predictors
that repeat each other; see the entry on VIF pruning). Past 6 classes its coefficients grow too
many to read, so it isn't fitted: the Report warns and proposes merging classes, and gradient
boosting and the shallow tree still give each class's chance. It is fitted on a seeded sample of
at most 200,000 Training rows, stated with the fit, since it can't read the rows a few at a
time.

## What it assumes, and how the Toolbox checks

- A straight line on each class's log-odds scale for each Predictor; gradient boosting and the
  tree beside it assume none.
- That the odds between two classes don't depend on which other classes are offered. No test of
  this ships in the libraries the Toolbox uses, so it isn't checked.
- Every class present in the sample, else the fit is refused with a warning.

A fit stops when it converges, which means more iterations would barely change it. One that stops
without converging is kept with a warning to read its coefficients with care, and its Model card
says so.

## Its effect size, and how to read it

Each coefficient, with its interval at the run's confidence level, is on the log-odds scale:
exp(coefficient) is its odds ratio against the first class. On the Validation part, each class is
scored against the rest, as a yes/no Target is: its AUC and its calibration, with a calibration
curve.

## What it can't tell you

Why a row falls in a class. Its coefficients are fitted on a sample, so their intervals are
wider than a fit on every row would give, and the Report says how many rows they read.

## Going further

For K classes, log(pₖ / p₁) = b₀ₖ + b₁ₖx₁ + … for each class k after the first; the chances are
these exponentiated and scaled to sum to 1 (the softmax).

## Sources

- Wikipedia, "Multinomial logistic regression",
  en.wikipedia.org/wiki/Multinomial_logistic_regression: section "Assumptions", independence of
  irrelevant alternatives; section "Model", each class's log-odds against one pivot class, and
  the chances as the softmax of the classes' scores.
- statsmodels' documentation, "statsmodels.discrete.discrete_model.MNLogit",
  www.statsmodels.org/stable/generated/statsmodels.discrete.discrete_model.MNLogit.html: the fit
  the Toolbox runs, each distinct value of the Target a class.

# The ordered Logit

Level: Beyond
Kind: Method
Runs as: `suite_models: ordered_logit`
Source checked: no

## What it is

A model for a Target whose levels have an order, such as a rating of poor, fair, good or great.
It imagines a hidden score behind the levels: the Predictors move the score, and cut points
split it into levels. So each Predictor has one coefficient, the same for every step up the
scale, and a positive one goes with higher levels.

## When the Toolbox runs or proposes it

explore always fits it for an ordered Target, on the full and the pruned lists of Predictors
(the pruned list is what is left once the collinearity step has dropped Predictors that repeat
each other; see the entry on VIF pruning), on a seeded sample of at most 200,000 Training rows,
stated with the fit. It has no constant: the cut points take its place, as the statsmodels model
requires.

## What it assumes, and how the Toolbox checks

- One coefficient per Predictor for every step up the scale (proportional odds). No test of this
  ships in the libraries the Toolbox uses, so it isn't checked; when gradient boosting scores
  much better on some level, this assumption is one possible reason to look into.
- Every level present in the sample, else the fit is refused with a warning proposing to merge
  neighbouring levels that hold few rows.

## Its effect size, and how to read it

Each coefficient, with its 95% interval, is on the log-odds scale: exp(coefficient) is its odds
ratio of being above any cut point: "each extra staff member goes with 1.3 times the odds of a
higher rating (95% interval 1.2 to 1.4)". On the Validation part each level is scored against
the rest by AUC and calibration.

## What it can't tell you

Why a row gets its level, or how far apart the levels are in the business: the hidden score has
no units.

## Going further

P(level ≤ j) = logistic(cⱼ − (b₁x₁ + …)) for each cut point cⱼ; the chance of a level is the
difference between neighbouring cut points' chances.

## Sources

- Wikipedia, "Ordered logit": the model and the proportional odds assumption.
- statsmodels' documentation, "Ordinal Regression" (OrderedModel): the fit, and why it takes no
  constant.

# The ordered Logit

Level: Beyond
Kind: Method
Runs as: `suite_models: ordered_logit`
Source checked: yes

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
- That the fit converges, which means more steps would barely change it. The solver can stop early
  where the computer's rounding hides which way to step next, or a step gives a value that isn't a
  number. The Model card says when a fit stopped without converging. Its scores still measure the
  model as it was fitted, but its coefficients could have moved further, so don't rest a conclusion
  on them.

## Its effect size, and how to read it

Each coefficient, with its interval at the run's confidence level, is on the log-odds scale:
exp(coefficient) is its odds ratio of being above any cut point: "each extra staff member goes with
1.3 times the odds of a higher rating (95% interval 1.2 to 1.4)". On the Validation part each level
is scored against the rest by AUC and calibration.

## What it can't tell you

Why a row gets its level, or how far apart the levels are in the business: the hidden score has
no units.

## Going further

P(level ≤ j) = logistic(cⱼ − (b₁x₁ + …)) for each cut point cⱼ; the chance of a level is the
difference between neighbouring cut points' chances.

## Sources

- Wikipedia, "Ordered logit", en.wikipedia.org/wiki/Ordered_logit: section "The model and the
  proportional odds assumption", a hidden score with logistic misses cut into levels at cut points,
  and the same step in log-odds at every cut point.
- statsmodels' documentation, "statsmodels.miscmodels.ordinal_model.OrderedModel",
  www.statsmodels.org/stable/generated/statsmodels.miscmodels.ordinal_model.OrderedModel.html: the
  hidden score X × β + u, each level's chance as the difference of F(cut − x × β) at neighbouring
  cut points, and no constant, since it only shifts every cut point.
- UCLA Statistical Methods and Data Analytics, "Ordinal Logistic Regression | R Data Analysis
  Examples", stats.oarc.ucla.edu/r/dae/ordinal-logistic-regression/: exp(coefficient) as the
  proportional odds ratio of a higher level, and the proportional odds assumption.
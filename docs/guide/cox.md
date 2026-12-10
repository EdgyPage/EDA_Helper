# Cox model and the hazard ratio

Level: Beyond
Kind: Method
Runs as: `suite_models: cox`, `survival.cox_of`, `survival.hazard_ratio_of`,
`survival.proportional_hazards_warning`
Source checked: no

## What it is

A model of how a Predictor goes with the rate at which Units have the event, counting the Units
still waiting at the data's end (censored) for as long as they were seen. The rate at a moment,
among the Units that haven't had the event yet, is called the hazard. The model gives one
number, the hazard ratio: how many times one group's hazard is another's, or, for a number
Predictor, how many times the hazard grows for each one more of the Predictor. With several
Predictors, it gives each Unit a risk: the log of its hazard ratio against a Unit at each
Predictor's mean, so 0 at the means and higher where the hazard is higher.

## When the Toolbox runs or proposes it

explore runs it two ways for a Target of kind time to event.

- In the grid, a Cox model with one term reads each number Predictor, and two levels of a
  category Predictor beside the log-rank test.
- In the models step, the `cox` model always runs: one Cox model of every Predictor of a
  list, fitted on the Training part, on each list (every Predictor, and the pruned list where
  a pruning Decision drops one). A category counts one term for each level
  after its first. The model ranks the Validation Units by the risk it gives each, and
  Harrell's C (see Concordance) scores that ranking, set against the baseline, one
  Kaplan-Meier curve of every Training Unit, which scores 0.5. Its calibration is read at 30,
  90 and 365 days: the mean share of the Validation Units it predicts still without the event
  against the Kaplan-Meier share they showed.

## What it assumes, and how the Toolbox checks

- The data rules of the Kaplan-Meier curve: one row per Unit, late entry, a zero or negative
  time left out, and censoring that has nothing to do with the event.
- Proportional hazards: the hazard ratio is the same on day 10 as on day 300. The Toolbox checks
  this with the Schoenfeld residuals (below): when they trend with time at the Run file's
  confidence level, it warns that one hazard ratio may not hold over the whole follow-up, and
  points to the Kaplan-Meier curves and the restricted mean time to the event, which don't need
  it.
- For a number Predictor, the log of the hazard moves in a straight line with it. Read the
  ratio as a summary over the Predictor's range, not a rule at every value.

## Its effect size, and how to read it

The hazard ratio with its interval: "south's customers churn at 2.0 times north's rate,
as one ratio over the time followed (95% interval 1.8 to 2.2)": one ratio summarizes the whole
follow-up, and holds at each moment only where the hazards are proportional. A ratio of 1 means the same rate. For a number Predictor:
"each 1 more of load goes with a hazard 1.6 times as high (1.5 to 1.7)". A hazard ratio says
how much faster, not how many days sooner; the restricted mean time to the event says that.

In the models step, the model is read by Harrell's C with its interval: "cox (full) orders the
Validation Units' events best, at a Harrell's C of 0.64 (95% interval 0.61 to 0.67), above the
baseline's 0.5". A C whose interval reaches 0.5 means the Predictors don't show which Units have
the event sooner. The calibration says whether the shares it predicts can be read as they are:
"at 90 days, 78% predicted against 77% observed (95% band 75% to 79%)".

## What it can't tell you

Why the rates differ: the Predictor may stand for something else that differs between Units.
With one term, it says nothing of how Predictors work together.

## Going further

The model says each Unit's hazard is a baseline hazard, the same for every Unit and left out
of b's fit, times the exponential of b times its Predictor. The hazard ratio is the
exponential of b, fitted by Cox's partial likelihood, which compares, on each day an event was
seen, the Unit that had it with every Unit still being followed. The interval is b plus or minus
its standard error times the normal curve's critical value at the confidence level (1.96 at
95%), then raised to the
exponential.

With several Predictors, a Unit's risk is the sum of each term times its b, each term measured
from its Training mean. Its share without the event by a day is the baseline hazard's share by that
day raised to the power of its hazard ratio, the exponential of its risk. That share comes from
Breslow's estimate of the baseline hazard, made once b is fitted, summed up to that day on the
Training Units.

A Schoenfeld residual, one for each event, is the event's Predictor value less the mean value of
the Units still being followed that day, weighted by their fitted hazards. With proportional
hazards these residuals show no trend with time; Grambsch and Therneau's test correlates them
with the rank of the event's day and reads the result on a chi-square scale with 1 degree of
freedom.

## Sources

- Cox, D. R. (1972), "Regression models and life-tables", Journal of the Royal Statistical
  Society B 34: the model and its partial likelihood.
- Grambsch, P. M. and Therneau, T. M. (1994), "Proportional hazards tests and diagnostics based
  on weighted residuals", Biometrika 81: the test from the Schoenfeld residuals.
- Breslow, N. E. (1972), discussion of Cox's paper, Journal of the Royal Statistical Society
  B 34: the estimate of the baseline hazard.
- statsmodels' documentation, "PHReg", www.statsmodels.org/stable/duration.html: the fit the
  Toolbox uses.

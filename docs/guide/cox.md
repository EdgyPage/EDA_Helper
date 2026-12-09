# Cox model and the hazard ratio

Level: Beyond
Kind: Method
Runs as: `survival.cox_of`, `survival.hazard_ratio_of`, `survival.proportional_hazards_warning`
Source checked: no

## What it is

A model of how a Predictor goes with the rate at which Units have the event, counting the Units
still waiting at the data's end (censored) for as long as they were seen. The rate at a moment,
among the Units that haven't had the event yet, is called the hazard. The model gives one
number, the hazard ratio: how many times one group's hazard is another's, or, for a number
Predictor, how many times the hazard grows for each one more of the Predictor.

## When the Toolbox runs or proposes it

explore fits a Cox model with one term for a Target of kind time to event: against each number
Predictor, and between two levels of a category Predictor beside the log-rank test.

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

The hazard ratio with its interval: "south's customers churn at 2.0 times north's rate at any
moment (95% interval 1.8 to 2.2)". A ratio of 1 means the same rate. For a number Predictor:
"each 1 more of load goes with a hazard 1.6 times as high (1.5 to 1.7)". A hazard ratio says
how much faster, not how many days sooner; the restricted mean time to the event says that.

## What it can't tell you

Why the rates differ: the Predictor may stand for something else that differs between Units.
With one term, it says nothing of how Predictors work together.

## Going further

The model says each Unit's hazard is a baseline hazard, the same for every Unit and left
unestimated, times the exponential of b times its Predictor. The hazard ratio is the
exponential of b, fitted by Cox's partial likelihood, which compares, on each day an event was
seen, the Unit that had it with every Unit still being followed. The interval is b plus or minus
its standard error times the normal curve's critical value at the confidence level (1.96 at
95%), then raised to the
exponential.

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
- statsmodels' documentation, "PHReg", www.statsmodels.org/stable/duration.html: the fit the
  Toolbox uses.

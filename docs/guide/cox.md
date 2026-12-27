# Cox model and the hazard ratio

Level: Beyond
Kind: Method
Runs as: `suite_models: cox`, `survival.cox_of`, `survival.hazard_ratio_of`,
`survival.proportional_hazards_warning`
Source checked: yes

## What it is

A model of how a Predictor goes with the rate at which Units have the event, counting the Units
still waiting at the data's end (censored) for as long as they were seen. The rate at a moment,
among the Units that haven't had the event yet, is called the hazard. The model gives one
number, the hazard ratio: how many times one group's hazard is another's, or, for a number
Predictor, how many times the hazard grows for each one more of the Predictor. A hazard ratio
above 1 means the event comes sooner; below 1, later. With several Predictors, it gives each
Unit a risk: the log of its hazard ratio against the reference Unit, which has each term at
its centre, the term's mean over the Training Units. A number Predictor's centre is its
Training mean; a category level's is the share of Training Units at that level, so the
reference Unit is a blend of the Training Units, not a real one. The risk is 0 for the
reference Unit and higher where the hazard is higher.

## When the Toolbox runs or proposes it

explore runs it two ways for a Target of kind time to event.

- In the grid, a Cox model with one term reads each number Predictor, and two levels of a
  category Predictor beside the log-rank test.
- In the models step, the `cox` model runs unless the Run file's `suite.only` leaves it out:
  one Cox model of every Predictor of a list, fitted on the Training part, on each list (every
  Predictor, and the pruned list where a pruning Decision drops one). A fit that fails is left
  out, and the Report says why. Neither the fit nor the score reads a row the Split left out, and
  a Unit with several rows is followed from the first the Split kept. A category counts one term for each level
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

The hazard ratio with its interval: "as one ratio over the time followed, south's customers
churn at 2.0 times north's rate (95% interval 1.8 to 2.2)": one ratio summarizes the whole
follow-up, and holds at each moment only where the hazards are proportional. A ratio of 1 means
the same rate. For a number Predictor: "each 1 more of load goes with a hazard 1.6 times as
high (1.5 to 1.7)". A hazard ratio says how much faster, not how many days sooner; the
restricted mean time to the event says that.

cox's Model card gives each term's coefficient b, the log of its hazard ratio, and the hazard
ratio itself, e to the power of b, each with its interval. An interval of b that holds 0 (of
the hazard ratio, 1) means the data don't show whether that term brings the event sooner or
later.

In the models step, the model is read by Harrell's C with its interval: "cox (full) scores the
highest Harrell's C of 0.64 (95% interval 0.61 to 0.67), above the baseline's 0.5". A C whose
interval reaches 0.5 means the Predictors don't show which Units have the event sooner. The calibration says whether the shares it predicts can be read as they are:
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
from its centre. Its share without the event by a day is the reference Unit's share by that day
raised to the power of its hazard ratio, the exponential of its risk. The reference Unit's share
is e to the power of minus its cumulative hazard by that day, worked out once b is fitted. That is a
sum with one step for each event of a Training Unit, up to and including the day asked for. A step
is 1 divided by the total of the hazard ratios of the Units still followed.

Times here are in days, so many events can share one. The model takes a day's events as if they
came one after another, each leaving fewer Units for the next (Efron's way): the day's first step
divides by the total of everyone followed that day, and the k-th after it by that total less k/d of
the day's d events' own hazard ratios. The fit of b takes them the same way. Counting a whole day as
one step (Breslow's way) gives shares that are too high and hazard ratios too near 1 where days are
crowded. Where 80 of 200 Units have the event on one day and no Predictor matters, it gives a share
of 67%. Efron's way gives 60%, as the Kaplan-Meier curve does. In the Toolbox's own trials, 5 made
Studies of 2,500 Training Units with their events gathered on every 30th day, a hazard ratio made
to be 1.82 came out at 1.68 by Breslow's way and 1.81 by Efron's.

Cox's shares and the Kaplan-Meier curve can still differ, for two reasons. Where Predictors matter,
Cox gives each Unit its own curve, and the mean of those is the Kaplan-Meier curve only as far as the
hazards are proportional. And where every Unit still followed has the event, the Kaplan-Meier
curve falls to 0, which Cox's share only comes near.

The reference Unit's curve is not the models step's baseline model, which gives every Unit the
Kaplan-Meier curve. Past the last day a Training Unit was followed, nothing was seen, so there is no
predicted share: it is blank in the Report, on the Model card and in the predictions, which say why.

A Schoenfeld residual, one for each event, is the event's Predictor value less the mean value of
the Units still being followed that day, weighted by their fitted hazards. With proportional
hazards these residuals show no trend with time; Grambsch and Therneau's test correlates them
with the rank of the event's day and reads the result on a chi-square scale with 1 degree of
freedom. The Toolbox uses the test's quick form, which takes the Predictor's spread among the
Units still followed as the same on every event day. It can mislead where Units leave the data
at a rate that depends on the Predictor, so look at the Kaplan-Meier curves too.

## Sources

- Wikipedia, "Proportional hazards model", en.wikipedia.org/wiki/Proportional_hazards_model. Cox's
  (1972) model: the baseline hazard times the exponential of the terms, the hazard ratio, the
  partial likelihood, Breslow's and Efron's ways with tied days, and that a hazard ratio is a rate,
  not a time.
- Therneau, T., "A package for survival analysis in R", a vignette of R's survival package,
  cran.r-project.org/web/packages/survival/vignettes/survival.pdf. The check of proportional
  hazards in time or its rank, the quick form's assumption and when it fails, and Breslow's
  estimate of the cumulative hazard, turned to a share by e to minus it.
- The reference manual of R's survival package, "cox.zph",
  cran.r-project.org/web/packages/survival/survival.pdf. The test as Grambsch and Therneau's
  (1994), with the rank of time as one of its choices.
- R's survival package, the pages of `coxph` and `survfit.coxph`,
  rdrr.io/cran/survival/man/coxph.html and rdrr.io/cran/survival/man/survfit.coxph.html. Efron's
  way with tied days as its default, more accurate than Breslow's where many events share a day,
  and a cumulative hazard that is corrected for ties to agree with it.
- statsmodels' documentation of `PHReg`,
  www.statsmodels.org/stable/generated/statsmodels.duration.hazard_regression.PHReg.html. The fit
  the Toolbox uses, with censored Units, late entry and, as it is asked for, Efron's way with tied
  days.
- statsmodels' code of `PHReg`, version 0.15.0,
  raw.githubusercontent.com/statsmodels/statsmodels/v0.15.0/statsmodels/duration/hazard_regression.py.
  That its own cumulative hazard at an event day leaves out that day's events, so the Toolbox works
  out the sum itself.
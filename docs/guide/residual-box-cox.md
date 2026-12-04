# Box–Cox from a model's residuals

Level: Beyond
Kind: Method
Runs as: `suite_transforms.residual_box_cox_lambda`
Source checked: no

## What it is

The Box–Cox transform (see that entry) chosen for a Target, from a straight-line model of it on
its Predictors: the λ (lambda) under which the model's residuals, what it leaves unexplained,
look most like one bell curve of the same spread everywhere. A Target's own spread can be lumpy
because its Predictors are (two sites with different levels, say) while the residuals are fine;
this reads the residuals, not the lumps.

## When the Toolbox runs or proposes it

Never in prepare, which reads no Target. explore's proposed log-OLS model uses it: when a skewed,
positive Target's residuals are lopsided or spread wider for larger predictions (the rule is
explore's models' own, in their entries), a log-OLS model, or a Gamma model (a model for a
positive, right-skewed Target that predicts its mean directly, without a log), is proposed, with
λ and its interval as evidence. The model is a Proposal, never a silent switch.

## What it assumes, and how the Toolbox checks

Every Target value is above zero, or it is refused. The model's design needs its intercept
column, or it is refused. The transformed Target is worked out a slice of rows at a time, so the
memory it needs beyond the Target and the design themselves stays small.

## Its effect size, and how to read it

λ's best value with its 95% interval, rounded as Box–Cox rounds: "λ 0.03 (95% interval -0.02 to
0.08): the log". On the log scale a model's coefficients read as percentage changes in the
Target: a coefficient of 0.05 means rows one unit higher on the Predictor have a Target about 5%
higher. That reading holds for small coefficients; in general the change is exp(coefficient) - 1,
so 0.5 means about 65% higher, not 50%.

## What it can't tell you

Whether the transformed model predicts better: the Validation part says that. A logged Target's
predictions undone with exp are nearer its median than its mean; the smearing estimate corrects
that (see that entry).

## Going further

Box and Cox's profile log-likelihood is `-(n / 2) log(RSS(λ) / n) + (λ - 1) Σ log(value)`, where
RSS(λ) is the residual sum of squares of the transformed Target on the model's columns. The
Toolbox works it out on a grid of λ from -5 to 5, refines the best, and takes every λ within
1.92 (half the 95% point of chi-squared on 1 degree of freedom) of it as the interval. A test
checks it finds the log for a Target whose log is a straight line in its Predictors, and the
square root for one whose square root is.

## Sources

- Wikipedia, "Power transform", the section "Box–Cox transformation": the likelihood, with the
  transformed values' fit to a linear model.
- Box and Cox, "An analysis of transformations" (1964), as the research for this Toolbox read
  it: the profile likelihood for a regression; read second-hand here.

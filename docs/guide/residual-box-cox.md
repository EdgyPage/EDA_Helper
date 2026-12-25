# Box–Cox from a model's residuals

Level: Beyond
Kind: Method
Runs as: `suite_transforms.residual_box_cox_lambda`
Source checked: yes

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

λ's best value with its interval at the run's confidence level, rounded as Box–Cox rounds: "λ 0.03
(95% interval -0.02 to 0.08): the log". On the log scale a model's coefficients read as percentage
changes in the Target: a coefficient of 0.05 means rows one unit higher on the Predictor have a
Target about 5% higher. That reading holds for small coefficients; in general the change is
exp(coefficient) - 1, so 0.5 means about 65% higher, not 50%.

## What it can't tell you

Whether the transformed model predicts better: the Validation part says that. A logged Target's
predictions undone with exp are nearer its median than its mean; the smearing estimate corrects
that (see that entry).

## Going further

Box and Cox's profile log-likelihood is, up to a constant, `-(n / 2) log(RSS(λ) / n) + (λ - 1) Σ
log(value)`, where RSS(λ) is the residual sum of squares of the transformed Target on the model's
columns. The Toolbox first divides the Target by its geometric mean, which changes no λ and keeps a
Target far from 0 from being lost to rounding. It works the likelihood out on a grid of λ from -5 to
5, refines the best, and takes as the interval every λ whose log-likelihood comes within a set gap
of the best: half the chi-squared point on 1 degree of freedom at the run's confidence level (1.92
at 95%). A test checks it finds the log for a Target whose log is a straight line in its Predictors,
and the square root for one whose square root is.

## Sources

- Wikipedia, "Power transform", en.wikipedia.org/wiki/Power_transform, the sections
  "Definition" and "Box–Cox transformation": the formula; the log-likelihood at its best,
  -(n / 2)(log(2π σ²) + 1) + n (λ - 1) log of the values' geometric mean, which is the formula
  above up to a constant, with σ² estimated from the residuals; that maximizing it is minimizing
  the residual sum of squares of the rescaled transform in a regression; and the interval of
  every λ within half chi-squared's 95% point of the best.

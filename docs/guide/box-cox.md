# Box–Cox transform

Level: Black Belt
Kind: Method
Runs as: `suite_transforms: box_cox`
Source checked: yes

## What it is

A family of transforms for a number column whose values are all above zero, each set by one
number, λ (lambda): λ 0 is the log, 0.5 the square root, -1 the reciprocal (1 / value), and 1
leaves the column as it is. The Toolbox picks the λ that makes the column's values look most
like a bell curve, then rounds it to the simplest of those standard values that the data can't
tell apart from the best one, trying them in turn: none, the log, the square root, the
reciprocal. It answers "would a log or a square root draw in this column's
long tail?"

## When the Toolbox runs or proposes it

prepare's table of shapes gives this transform for a number Predictor whose values are all above
zero, and says it would help where the skew is beyond ±1 (see the "Skew and the Q–Q correlation"
entry) and the λ it would use changes something and straightens the column's normal Q–Q plot. It
reads that Predictor alone, never a Target.

prepare makes a Proposal for a column only where the Run file already holds a Decision on its
transform: one you write yourself (the "Skew and the Q–Q correlation" entry shows how), or one from
before version 0.7. Where that Decision goes ahead, it makes a new column beside the old one, which
stays: `revenue_log`, `revenue_sqrt`, `revenue_reciprocal`, or `revenue_box_cox` for any other λ. The
Lineage records your Decision, a rejected one too.

explore reads the columns you offer as Predictors in the Objective. Offer the new column where a
long tail pulls on a straight-line model, or the raw one where you want an effect per unit.
Offering both is seldom useful: they say nearly the same thing, so a straight-line model can't
tell their effects apart, and neither coefficient can be read by itself (see the VIF entry).

explore straightens a skewed number column itself in two places, with no Proposal and no new
column in the dataset: for a model that tries its columns straightened (OLS, Logit, the median
regression, elastic net, the linear SVM and SVR, and kNN; see "Guided search"), and for a pair of
columns (see "Interaction Feature"). It uses Box–Cox where every Training value is above zero, at
the λ that fits them best, never rounded to a standard value. It does so only where the skew is
beyond ±1 and the transform brings it nearer 0. Any later value below the smallest Training value
is raised to it first, a positive one too: where the smallest is 1, a later 0.5 is read as 1. The
Model card names each column straightened, with its λ, that smallest value and the formula to work
it by hand.

## What it assumes, and how the Toolbox checks

Every value is above zero: a column with a zero or a negative gets Yeo–Johnson instead (see that
entry), never log(1 + value). The bell curve is only the yardstick λ is measured against, a plain
way to say "the tail drawn in": a Predictor needs no particular shape for a straight-line model, so
the transform isn't there to make the column "normal": a long tail lets a few extreme values pull
hard on a fit (they have high leverage), and a curved relationship may straighten once the tail is
drawn in. λ is worked out on a seeded sample of at most 200,000 of the column's values, which the
Proposal states with its seed.

## Its effect size, and how to read it

The Proposal says first that the Run file holds a Decision on the column's transform, which is why
there is one. It then gives λ's best value with its interval at the run's confidence level, the λ
proposed, and the skew and Q–Q correlation before and after: "revenue is skewed: its skew is 2.31
... Box–Cox's best λ is 0.04 (95% interval -0.01 to 0.09), so the log, a standard value inside that
interval, is proposed: the transform brings the skew to 0.05 and the Q–Q correlation to 0.998". With
many rows the interval is narrow and may hold no standard value; the nearest is then proposed, the
Proposal says so, and your Decision may use the best λ itself. On the log scale, a model's
coefficient reads per percent: a coefficient of 20 on `revenue_log` means rows whose revenue is 1%
higher have a Target about 0.2 higher (20 × 0.01), whatever the revenue's size.

## What it can't tell you

Whether the transform makes a model better: that is judged by the models in explore, on the
Validation part. Nor anything about a Target, which it never reads. A reciprocal turns the
column's order round, so its coefficient's sign flips.

## Going further

For λ not 0 the transform is `(value^λ - 1) / λ`, and for λ 0 it is `log(value)`; the Toolbox writes
the plain log, square root and reciprocal for the standard values, and the formula for any other. λ
is chosen by maximum likelihood: the λ under which the transformed values are most likely to have
come from one bell curve. Its interval holds every λ whose log-likelihood comes within a set gap of
the best: half the chi-squared point on 1 degree of freedom at the run's confidence level (1.92 at
95%). NIST's handbook advises using a common transform, such as the log or the square root, when it
is near the best λ, giving up a little of the fit for a simpler model, which is what the Toolbox
does.

## Sources

- Wikipedia, "Power transform", en.wikipedia.org/wiki/Power_transform, the sections
  "Definition" and "Box–Cox transformation": the formula for values above zero, λ chosen by
  maximum likelihood, and the interval of every λ within half chi-squared's 95% point of the
  best.
- NIST/SEMATECH e-Handbook of Statistical Methods, section 1.3.3.6, "Box-Cox Normality Plot",
  www.itl.nist.gov/div898/handbook/eda/section3/boxcoxno.htm: the formula, the log at λ 0, and
  choosing λ so the transformed data look most like a normal distribution.
- NIST/SEMATECH e-Handbook of Statistical Methods, section 4.6.2.4, "Transformations to
  Improve Fit and Equalize Variances", www.itl.nist.gov/div898/handbook/pmd/section6/pmd624.htm:
  preferring a common transform, such as the log or square root, near the best λ.
- SciPy, `scipy.stats.boxcox`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.boxcox.html, which the Toolbox calls
  for λ and its interval (with `alpha`): λ by maximum likelihood, values above zero only, and
  the interval as the profile likelihood's, read from chi-squared.

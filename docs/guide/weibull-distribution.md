# Weibull distribution, fitted to a measure

Level: Black Belt
Kind: Method
Runs as: `suite_distributions: weibull`
Source checked: yes

## What it is

A family of curves for positive values, best known from reliability work: the time until
something fails or finishes. Its shape says how the chance of finishing next, among those not
yet finished, changes with time: below 1 it falls (early failures), at 1 it stays the same (the
exponential), above 1 it rises (wear out). Its scale, in the column's own units, is the value
below which about 63% of values fall. The Toolbox finds the shape and scale that make a
column's values most likely and measures how far the values' shape is from that curve.

## When the Toolbox runs or proposes it

explore's distributions step fits it to every numeric and integer column whose values are all
above zero, before and, if prepare transformed it, after its transform, beside the other
distributions the values allow. It always runs, on a seeded sample of at most 200,000 rows that
the Report states with its seed; a column and its transform are fitted on the same rows. It
changes nothing and proposes nothing.

## What it assumes, and how the Toolbox checks

Every value must be above zero; a column with a zero or a negative is not fitted, and the
Report says so. The curve starts at zero (no shift), the two-parameter Weibull. The sample needs
at least 20 present values and more than one distinct value. The rows are taken as independent
of one another, which the Toolbox can't check. Times cut short before the event (a job still
open when the data was pulled) are not allowed for: the Toolbox fits the values as they are.

## Its effect size, and how to read it

No p-value. The fit is judged three ways, each read as a size (see the Anderson-Darling entry):
the Q-Q plot and its correlation, its AIC rank among the continuous fits, and its
Anderson-Darling statistic. For example: "Hours to resolve, 31,000 rows (every row): Weibull
fits best by AIC, shape 1.7 and scale 4.0 hours (the fitted curve puts 63% within 4.0 hours);
the gamma is 9 behind; Q-Q correlation 0.999."

## What it can't tell you

Why the chance of finishing changes with time, or that it would keep doing so beyond the times
in the data. Where some times were cut short before the event, the fit understates how long
times run.

## Going further

The cumulative curve is `F(x) = 1 - e^(-(x/λ)^k)` for x above zero, with shape k and scale λ, so
F(λ) = 1 - 1/e, about 0.63. The most likely k and λ have no closed form; SciPy solves for them
with the start fixed at zero. A Weibull with k = 1 is the exponential. In SciPy the fit is
`scipy.stats.weibull_min(c=k, scale=λ)`.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.6.6.8 Weibull Distribution,
  www.itl.nist.gov/div898/handbook/eda/section3/eda3668.htm. The distribution, with its shape
  and scale.
- Wikipedia, "Weibull distribution", en.wikipedia.org/wiki/Weibull_distribution. The cumulative
  curve, the shape's reading as a failure rate that falls, holds or rises, F(λ) = 1 - 1/e for
  every shape, the exponential at k = 1, and the most likely k found only numerically.
- SciPy, `scipy.stats.weibull_min`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.weibull_min.html. The parameters as
  SciPy names them: the shape `c` and the `scale`.
- SciPy, `scipy.stats.rv_continuous.fit`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.rv_continuous.fit.html. The fit by
  maximum likelihood, with the start fixed at zero (`floc`).

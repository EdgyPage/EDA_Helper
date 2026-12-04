# Exponential distribution, fitted to a measure

Level: Black Belt
Kind: Method
Runs as: `suite_distributions: exponential`
Source checked: yes

## What it is

The curve of waiting times when the chance of the next event is the same at every moment, such
as the time between orders arriving at random: most waits are short and a few are long. It has
one parameter, its scale, which is the mean wait, in the column's own units. The Toolbox fits
that scale to a column's values and measures how far the values' shape is from that curve.

## When the Toolbox runs or proposes it

explore's distributions step fits it to every numeric and integer column whose values are all
above zero, before and, if prepare transformed it, after its transform, beside the other
distributions the values allow. It always runs, on a seeded sample of at most 200,000 rows that
the Report states with its seed; a column and its transform are fitted on the same rows. It
changes nothing and proposes nothing.

## What it assumes, and how the Toolbox checks

Every value must be above zero; a column with a zero or a negative is not fitted, and the Report
says so. A zero wait is possible for this curve, but the Toolbox holds the four distributions of
positive values (lognormal, gamma, Weibull, exponential) to one rule so their AICs compare on
the same columns; a column of waits with zeros gets the normal fit only. The curve starts at
zero (no shift). The sample needs at least 20 present values and more than one distinct value.
The rows are taken as independent of one another, which the Toolbox can't check.

## Its effect size, and how to read it

No p-value. The fit is judged three ways, each read as a size (see the Anderson-Darling entry):
the Q-Q plot and its correlation, its AIC rank among the continuous fits, and its
Anderson-Darling statistic. The exponential is the gamma and the Weibull with shape 1, so when
the values come from an exponential those two fit them almost as well: AIC's penalty for their
extra parameter ranks the exponential first most of the time, but not always, and then only by a
few points. For example: "Minutes between calls, 200,000 of 2,400,000 rows (seed 5): exponential
fits best by AIC, scale 3.0 minutes; the gamma is 1.6 behind, its shape 1.01; Q-Q correlation
0.999." A gap that small is close to a tie, and the gamma's shape near 1 says the same.

## What it can't tell you

That the events arrive at random, one independent of the next: busy hours mixed with quiet ones
can give a similar curve. Nor anything beyond the waits in the data.

## Going further

The cumulative curve is `F(x) = 1 - e^(-x/β)` for x of zero or more, with scale β, whose most
likely value is the values' mean. Its standard deviation equals its mean, so a column whose
standard deviation is far from its mean is a poor fit. In SciPy the fit is
`scipy.stats.expon(scale=β)`, and the Anderson-Darling statistic matches SciPy's own
`scipy.stats.anderson(x, "expon")`, which fits the scale the same way.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.6.6.7 Exponential Distribution,
  www.itl.nist.gov/div898/handbook/eda/section3/eda3667.htm. The cumulative curve, the
  standard deviation equal to the scale, and the scale's maximum likelihood estimate, the
  sample mean.
- Wikipedia, "Exponential distribution", en.wikipedia.org/wiki/Exponential_distribution. The
  waits between events that come independently at a constant rate, and the mean equal to the
  standard deviation.
- SciPy, `scipy.stats.expon`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.expon.html. The parameter as SciPy
  names it, scale = 1 / rate.

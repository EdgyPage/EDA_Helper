# Poisson distribution, fitted to counts

Level: Green Belt
Kind: Method
Runs as: `suite_distributions: poisson`
Source checked: yes

## What it is

The distribution of counts of events that happen independently at a steady rate, such as calls
in an hour or defects on a unit: 0, 1, 2 and so on. It has one parameter, its mean, and its
variance equals its mean. The Toolbox fits that mean to a column's counts and measures how far
the counts' shape is from that distribution.

## When the Toolbox runs or proposes it

explore's distributions step fits it to every integer column whose values are all counts: whole
numbers from 0 to 1,000,000. It always runs, beside the negative binomial and, since an integer
column is a measure too, the continuous distributions; on a seeded sample of at most 200,000
rows that the Report states with its seed. It changes nothing and proposes nothing. (The Poisson
model a Report may fit for a count Target is a model of that Target's mean, not this fit.)

## What it assumes, and how the Toolbox checks

Every value must be a whole number from 0 to 1,000,000; a column with a negative, a fraction or
a larger count is not fitted, and the Report says so. A column typed numeric (numbers with
decimals) is never fitted with it, even when its values happen to be whole: only a column typed
integer is. The sample needs at least 20 present values and more than one distinct value. The
counts are taken as independent of one another, which the Toolbox can't check.

## Its effect size, and how to read it

No p-value. The fit is judged three ways, each read as a size (see the Anderson-Darling entry):
the Q-Q plot and its correlation, its AIC rank among the count fits, and its Anderson-Darling
statistic. AIC scores how well a fit matches the values, with a charge for each parameter: lower
is better, and a gap of 2 or less is close to a tie. A² measures the gap between the values and
the fitted curve, tails weighted most: lower is closer. Count fits are ranked apart from the
continuous fits, since a count's chance and a density aren't on one scale. The Poisson is the
negative binomial with an infinite size, so the negative binomial always fits at least as well,
and AIC's penalty for its extra parameter ranks the Poisson first most of the time when the
counts come from one. For example: "Calls per hour, 17,500 rows (every row): Poisson fits best
of the count fits, mean 4.0 calls; the negative binomial is 1.8 behind, its size over 10,000; A²
0.9." Counts whose variance is well above their mean are spread more than a Poisson allows: the
negative binomial then fits far better.

## What it can't tell you

That the events are independent or the rate steady: a steady rate within each hour but
different rates across hours gives counts more spread out than a Poisson. Nor the rate's
reasons.

## Going further

The chance of a count k is `P(k) = μ^k e^(-μ) / k!`, and the most likely μ is the counts' mean.
Its Anderson-Darling statistic is summed over the counts 0 to the largest value (see that
entry). In SciPy the fit is `scipy.stats.poisson(mu=μ)`.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.6.6.19 Poisson Distribution,
  www.itl.nist.gov/div898/handbook/eda/section3/eda366j.htm. The distribution and its
  maximum likelihood estimate, the sample mean.
- Wikipedia, "Poisson distribution", en.wikipedia.org/wiki/Poisson_distribution. The chance of
  each count, events at a constant rate and independent, and the variance equal to the mean.
- Wikipedia, "Negative binomial distribution",
  en.wikipedia.org/wiki/Negative_binomial_distribution. The Poisson as the negative binomial's
  limit as its size grows.
- SciPy, `scipy.stats.poisson`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.poisson.html. The parameter as SciPy
  names it, `mu`.

# Normal distribution, fitted to a measure

Level: Green Belt
Kind: Method
Runs as: `suite_distributions: normal`
Source checked: yes

## What it is

The bell curve: values spread evenly either side of their mean, with the standard deviation
setting how wide. The Toolbox finds the mean and standard deviation that make a column's values
most likely (maximum likelihood) and then measures how far the values' shape is from that bell
curve. It answers "how close to a bell curve is this measure, and where does it depart?", not a
yes or no: no real measure is exactly a bell curve, and with many rows almost any test says
no.

## When the Toolbox runs or proposes it

explore's distributions step fits it to every numeric and integer column, before and, if prepare
transformed it, after its transform, beside the other distributions the column's values allow.
It always runs, on a seeded sample of at most 200,000 rows that the Report states with its seed;
a column and its transform are fitted on the same rows. It changes nothing and proposes nothing.

## What it assumes, and how the Toolbox checks

It takes any number, negatives included. The sample needs at least 20 present values and more
than one distinct value, or the Report says why no fit is shown. Missing values are left out,
and the Report gives the rows fitted. The fit takes the rows as independent of one another,
which the Toolbox can't check; rows in time order often aren't.

## Its effect size, and how to read it

No p-value. The fit is judged three ways, each read as a size (see the Anderson-Darling entry):
the Q-Q plot and its correlation, its AIC rank among the continuous fits, and its
Anderson-Darling statistic. AIC scores how well a fit matches the values, with a charge for each
parameter: lower is better, and a gap of 2 or less is close to a tie. A² measures the gap
between the values and the fitted curve, tails weighted most: lower is closer. For example:
"Order value, 200,000 of 1,250,000 rows (seed 7): normal fit with mean $84.20 and standard
deviation $61.10; ranked 4th of 5 by AIC, 3,900 behind the lognormal; Q-Q correlation 0.91, the
points bending up at the right: a longer right tail than a bell curve's." Read the Q-Q plot's
shape first, then the numbers.

## What it can't tell you

That the values came from a bell curve, or that a test or model is safe because of it. A model's
assumptions are about its errors, not about the raw column, and tests of means, such as Welch's
t-test, rest on the mean of many rows, not on each value. A close fit over all rows can also
hide Segments whose values sit apart.

## Going further

The density is `f(x) = exp(-(x - μ)² / (2σ²)) / (σ √(2π))`. The most likely μ is the values'
mean, and the most likely σ is their standard deviation dividing by n, not n - 1. In
SciPy the fit is `scipy.stats.norm(loc=mean, scale=standard_deviation)`. A normal probability
plot, which a Green Belt knows, is this fit's Q-Q plot.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.6.6.1 Normal Distribution,
  www.itl.nist.gov/div898/handbook/eda/section3/eda3661.htm. The density, and its location
  and scale estimated by the sample mean and standard deviation.
- Wikipedia, "Normal distribution", en.wikipedia.org/wiki/Normal_distribution. The density,
  its parameters, and their maximum likelihood estimates: the mean, and the variance dividing
  by n rather than n - 1.
- SciPy, `scipy.stats.norm`, docs.scipy.org/doc/scipy/reference/generated/scipy.stats.norm.html.
  The parameters as SciPy names them: `loc` the mean, `scale` the standard deviation.

# Lognormal distribution, fitted to a measure

Level: Black Belt
Kind: Method
Runs as: `suite_distributions: lognormal`
Source checked: yes

## What it is

A distribution of positive values whose natural log is a bell curve: most values bunch low and a
long tail runs to the right. Order values, repair times and incomes often look like this, which
happens when values grow by percentages rather than by fixed amounts. The Toolbox finds the two
parameters that make a column's values most likely and measures how far the values' shape is
from that curve.

## When the Toolbox runs or proposes it

explore's distributions step fits it to every numeric and integer column whose values are all
above zero, before and, if prepare transformed it, after its transform, beside the other
distributions the values allow. It always runs, on a seeded sample of at most 200,000 rows that
the Report states with its seed; a column and its transform are fitted on the same rows. It
changes nothing and proposes nothing: explore chooses a transform by how a model then predicts, not
from this fit.

## What it assumes, and how the Toolbox checks

Every value must be above zero, since zero and negatives have no log; a column with any is not
fitted, and the Report says so. The curve starts at zero (no shift). The sample needs at least
20 present values and more than one distinct value. The rows are taken as independent of one
another, which the Toolbox can't check.

## Its effect size, and how to read it

No p-value. The fit is judged three ways, each read as a size (see the Anderson-Darling entry):
the Q-Q plot and its correlation, its AIC rank among the continuous fits, and its
Anderson-Darling statistic. The parameters are on the log scale: e to the power of the mean of
the log is the median in the column's own units. For example: "Repair time, 48,000 rows (every
row): lognormal fits best by AIC, with a median of e^1.10 = 3.0 hours; the gamma is 16 behind;
Q-Q correlation 0.998." If a natural log transform was accepted, the transformed column's normal
fit has a mean and standard deviation equal to this fit's two parameters, on the same rows; its
AIC and A² differ, since they are on the log scale.

## What it can't tell you

That the values grow by percentages, or that a log transform is right for a model: a model's
Target transform is chosen from its residuals. Nor that values outside the sample's range
follow the curve's long tail.

## Going further

If `ln(x)` is a bell curve with mean μ and standard deviation σ, x is lognormal. The most likely
μ and σ are the mean and standard deviation (dividing by n) of the values' logs. Its
median is e^μ and its mean e^(μ + σ²/2), which sits above the median, the more so the larger σ.
In SciPy the fit is `scipy.stats.lognorm(s=σ, scale=e^μ)`.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.6.6.9 Lognormal Distribution,
  www.itl.nist.gov/div898/handbook/eda/section3/eda3669.htm. The distribution, its scale as
  the median, and the maximum likelihood estimates: the mean and standard deviation (dividing
  by N) of the values' logs.
- Wikipedia, "Log-normal distribution", en.wikipedia.org/wiki/Log-normal_distribution. The
  median and mean in terms of μ and σ, and the lognormal as the product of many independent
  factors.
- SciPy, `scipy.stats.lognorm`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.lognorm.html. The parameters as SciPy
  names them: `s` = σ and `scale` = e^μ.

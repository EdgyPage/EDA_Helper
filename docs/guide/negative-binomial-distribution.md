# Negative binomial distribution, fitted to counts

Level: Beyond
Kind: Method
Runs as: `suite_distributions: negative_binomial`
Source checked: yes

## What it is

A distribution of counts that are more spread out than a Poisson allows (overdispersed, in the
textbooks' word): 0, 1, 2 and so on, with a variance above the mean. Counts of returns per
customer or defects per batch often look like this, since some customers or batches run at a
higher rate than others. Its two parameters are a size and a probability; together they give the
mean, and the size says how much extra spread there is: the smaller the size, the more spread
out. The Toolbox finds the size and probability that make a column's counts most likely and
measures how far the counts' shape is from that distribution.

## When the Toolbox runs or proposes it

explore's distributions step fits it to every integer column whose values are all counts: whole
numbers from 0 to 1,000,000. It always runs, beside the Poisson and the continuous
distributions, on a seeded sample of at most 200,000 rows that the Report states with its seed.
It changes nothing and proposes nothing. (The negative binomial model a Report may propose for
an overdispersed count Target is a model of that Target's mean, not this fit.)

## What it assumes, and how the Toolbox checks

Every value must be a whole number from 0 to 1,000,000; a column with a negative, a fraction or
a larger count is not fitted, and the Report says so. A numeric column is never fitted with it.
The sample needs at least 20 present values and more than one distinct value. The counts are
taken as independent of one another, which the Toolbox can't check. Where the counts are no more
spread than a Poisson's, the most likely size runs off towards infinity, and the Toolbox stops
its search at 100,000,000: the fit is then the Poisson in all but name.

## Its effect size, and how to read it

No p-value. The fit is judged three ways, each read as a size (see the Anderson-Darling entry):
the Q-Q plot and its correlation, its AIC rank among the count fits, and its Anderson-Darling
statistic. Read the size as the extra spread: the variance is mean + mean² / size. For example:
"Returns per customer, 200,000 of 640,000 rows (seed 2): negative binomial fits best of the
count fits, mean 4.5 returns and size 3.0 (variance 11.3 against a Poisson's 4.5); the Poisson
is 4,800 behind; A² 1.4."

## What it can't tell you

Why the counts are spread out: a mix of groups with different rates, events that bring on more
events, or something the data doesn't measure. Segments may show which.

## Going further

Here it counts the failures before the size-th success, each trial a success with the
probability p, as SciPy's `scipy.stats.nbinom(n=size, p=p)` does. Its mean is μ = size × (1 - p)
/ p and its variance μ + μ² / size. For each size, the most likely p is size / (size + mean);
the Toolbox then searches the size, between 0.001 and 100,000,000, for the one that makes the
counts most likely. Its Anderson-Darling statistic is summed over the counts 0 to the largest
value (see that entry).

## Sources

- Wikipedia, "Negative binomial distribution",
  en.wikipedia.org/wiki/Negative_binomial_distribution. The failures-before-successes form, its
  mean and variance (μ + μ² / size), its use for counts more spread out than a Poisson's, the
  Poisson as its limit as the size grows, the most likely p for a known size, and a most
  likely size that exists only when the counts' variance is above their mean and has no closed
  form.
- SciPy, `scipy.stats.nbinom`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.nbinom.html. The parameters as SciPy
  names them, `n` successes and the probability `p`, the count of failures, and p = n / (n +
  mean).

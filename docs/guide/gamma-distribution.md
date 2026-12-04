# Gamma distribution, fitted to a measure

Level: Beyond
Kind: Method
Runs as: `suite_distributions: gamma`
Source checked: yes

## What it is

A family of curves for positive values with a right tail, from a steep drop with
shape 1 (the exponential distribution, which has its own entry) to a near bell curve with a
large shape. It suits waiting times and amounts
built up from many small parts, such as the time to finish several steps in turn. Its two
parameters are a shape, which sets how skewed it is, and a scale, in the column's own units,
which sets how spread out. The Toolbox finds the shape and scale that make a column's values
most likely and measures how far the values' shape is from that curve.

## When the Toolbox runs or proposes it

explore's distributions step fits it to every numeric and integer column whose values are all
above zero, before and, if prepare transformed it, after its transform, beside the other
distributions the values allow. It always runs, on a seeded sample of at most 200,000 rows that
the Report states with its seed; a column and its transform are fitted on the same rows. It
changes nothing and proposes nothing. (The Gamma model a Report may propose for a skewed Target
is a different thing: a model of the Target's mean, chosen from a model's residuals.)

## What it assumes, and how the Toolbox checks

Every value must be above zero; a column with a zero or a negative is not fitted, and the
Report says so. The curve starts at zero (no shift). The sample needs at least 20 present values
and more than one distinct value. The rows are taken as independent of one another, which the
Toolbox can't check.

## Its effect size, and how to read it

No p-value. The fit is judged three ways, each read as a size (see the Anderson-Darling entry):
the Q-Q plot and its correlation, its AIC rank among the continuous fits, and its
Anderson-Darling statistic. Its mean is shape × scale, in the column's units. For example:
"Days to ship, 200,000 of 900,000 rows (seed 3): gamma fits best by AIC, shape 2.5 and scale 1.2
days (mean 3.0 days); the lognormal is 210 behind; Q-Q correlation 0.999."

## What it can't tell you

That the values were built up from parts, or how many: the shape need not be a whole number. A
gamma, a lognormal and a Weibull close in AIC agree in the middle of the values and differ
mainly in the far right tail, where the data is thinnest.

## Going further

The density is `f(x) = x^(k-1) e^(-x/θ) / (Γ(k) θ^k)` for x above zero, with shape k and scale
θ. Its mean is k × θ and its variance k × θ². The most likely k has no closed form; SciPy finds
it numerically, and θ then follows as the mean over k. A gamma with k = 1 is the
exponential, so a column drawn from an exponential often fits a gamma almost as well, and AIC's
penalty for the extra parameter decides between them. In SciPy the fit is
`scipy.stats.gamma(a=k, scale=θ)`.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.6.6.11 Gamma Distribution,
  www.itl.nist.gov/div898/handbook/eda/section3/eda366b.htm. The distribution and its
  maximum likelihood equations, solved numerically, with the scale the mean over the shape.
- Wikipedia, "Gamma distribution", en.wikipedia.org/wiki/Gamma_distribution. The density, mean
  and variance in the shape and scale form, the shape's estimate having no closed form, and
  the exponential as the gamma with shape 1.
- SciPy, `scipy.stats.gamma`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.gamma.html. The parameters as SciPy
  names them: the shape `a` and the `scale`.
- SciPy, `scipy.stats.rv_continuous.fit`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.rv_continuous.fit.html. The fit by
  maximum likelihood, with the start fixed at zero (`floc`).

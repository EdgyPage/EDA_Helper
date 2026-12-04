# Beta distribution, fitted to a measure

Level: Beyond
Kind: Method
Runs as: `suite_distributions: beta`
Source checked: yes

## What it is

A family of curves for values between 0 and 1, such as a share, a rate or a percentage written
as a fraction: the share of an order shipped on time, a site's fill rate. Its two shape
parameters, a and b, set where the values bunch: a above b leans towards 1, b above a towards
0, both large makes a narrow hump, both below 1 makes a U with values piled at both ends. The
Toolbox finds the a and b that make a column's values most likely and measures how far the
values' shape is from that curve.

## When the Toolbox runs or proposes it

explore's distributions step fits it to every numeric column whose values all lie strictly
between 0 and 1 (no integer column's can), before and, if prepare transformed it, after its
transform, beside the other distributions the values allow. It always runs, on a seeded sample
of at most 200,000 rows that the Report states with its seed; a column and its transform are
fitted on the same rows. It changes nothing and proposes nothing.

## What it assumes, and how the Toolbox checks

Every value must be above 0 and below 1. A column holding an exact 0 or 1 (a share of none or
all) is not fitted, and the Report says so; nor is a percentage written from 0 to 100, which
would have to be divided by 100 first. The sample needs at least 20 present values and more than
one distinct value. The rows are taken as independent of one another, which the Toolbox can't
check.

## Its effect size, and how to read it

No p-value. The fit is judged three ways, each read as a size (see the Anderson-Darling entry):
the Q-Q plot and its correlation, its AIC rank among the continuous fits, and its
Anderson-Darling statistic. Its mean is a / (a + b). For example: "On-time share by order,
62,000 rows (every row): beta fits best by AIC, a = 8.1 and b = 1.9 (mean 0.81); Q-Q correlation
0.997, the points falling away at the left: more orders with a low share than the curve
expects."

## What it can't tell you

Anything about the shares' counts behind them: a share of 0.5 from 2 items and one from 2,000
count the same here. For a share built from counts, the counts themselves carry more.

## Going further

The density is `f(x) = x^(a-1) (1 - x)^(b-1) / B(a, b)` for x between 0 and 1, where B is the
beta function. Its mean is a / (a + b). The most likely a and b have no closed form; SciPy
solves for them with the curve held between 0 and 1. In SciPy the fit is
`scipy.stats.beta(a, b)`.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.6.6.17 Beta Distribution,
  www.itl.nist.gov/div898/handbook/eda/section3/eda366h.htm. The density, the mean
  p / (p + q), and the maximum likelihood equations, which have no closed form.
- Wikipedia, "Beta distribution", en.wikipedia.org/wiki/Beta_distribution. The shapes a and b
  give (a U when both are below 1, leaning towards 1 when a is above b), the variance that
  narrows as both grow, and the mean.
- SciPy, `scipy.stats.beta`, docs.scipy.org/doc/scipy/reference/generated/scipy.stats.beta.html.
  The parameters as SciPy names them, and its maximum likelihood fit with the curve fixed
  between 0 and 1 (`floc` and `fscale`).

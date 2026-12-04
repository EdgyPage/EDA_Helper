# AIC, ranking the distributions fitted to a column

Level: Black Belt
Kind: Method
Runs as: `suite_distributions.fits_of`
Source checked: no

## What it is

The Akaike information criterion, AIC, is a score for how well a fitted distribution matches a
column's values, with a charge for each parameter the fit uses. Lower is better. The Toolbox
fits up to eight distributions to each measure and ranks them by AIC, so the Report can say
which shape describes the column best: a lognormal against a gamma, say. AIC is one of three
judges of a fit, beside the Q-Q plot and the Anderson-Darling statistic.

## When the Toolbox runs or proposes it

explore's distributions step, for every distribution it fits to a numeric or integer column,
before and, if prepare transformed it, after the transform, on the same stated, seeded sample
of at most 200,000 rows. It always runs; it changes nothing and proposes nothing.

## What it assumes, and how the Toolbox checks

That the fits being ranked were made to the same values, since only the difference between two
AICs of the same data means anything. So the Toolbox ranks fits of one column on one sample,
and ranks continuous fits and count fits apart: a count fit's likelihood is a chance between 0
and 1, a continuous fit's is a density whose size depends on the column's units, and the two
can't be compared. The rows are taken as independent of each other, which the Toolbox can't
check.

## Its effect size, and how to read it

The Report gives each fit's rank and how far its AIC sits above the best of its kind. "Order
value: the lognormal fits best by AIC; the gamma is 41 behind, the normal 9,400 behind." A
difference under about 2 points is close to a tie: read the Q-Q plot to choose. A
difference of tens or more says the better fit is clearly closer, though not that it is close.

## What it can't tell you

Whether any of the fits is good. AIC only ranks the fits it was given; the best of eight poor
fits still ranks first. The Q-Q plot shows how close the best one is.

## Going further

AIC = 2k - 2 ln L, with k the fit's parameters and L its likelihood: the chance (for counts) or
the density (for measures) the fitted curve gives the values seen, multiplied over the rows, so
its log is used. Akaike showed that AIC estimates, up to a constant, how far the fitted curve is
from the one that made the data, in the Kullback-Leibler sense, so a lower AIC is expected to
describe new data from the same source better. The charge of 2 per parameter is what stops a
fit with more parameters from winning by them alone.

## Sources

- Wikipedia, "Akaike information criterion", en.wikipedia.org/wiki/Akaike_information_criterion:
  AIC = 2k - 2 ln L, compared only between fits of the same data, and how to read differences.
- Burnham, K. P., & Anderson, D. R. (2004). Multimodel inference: understanding AIC and BIC in
  model selection. Sociological Methods & Research, 33(2), 261-304. Differences under about 2
  as close to a tie.
- SciPy's documentation of `scipy.stats` distributions' `fit` and `logpdf`, which the Toolbox
  calls for each fit's likelihood.

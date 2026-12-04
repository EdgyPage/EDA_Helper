# The Q-Q plot of a fitted distribution

Level: Green Belt
Kind: Method
Runs as: `suite_distributions.fits_of`
Source checked: yes

## What it is

A picture of how closely a fitted distribution matches a column's values. Take 100 points from
the 0.5th to the 99.5th percentile. At each, put the fitted distribution's quantile across and
the column's own quantile up. If the fit matched the column exactly, every point would sit on
the diagonal line, where across equals up. Where the points bend off the line, the column and the
fit part: at the right end, a tail longer or shorter than the fit's; in the middle, a centre in
another place. The Q-Q correlation, the correlation of the 100 pairs, sums the plot up in one
number: 1 for a straight line, so read it with the plot, which
also shows whether the line is the diagonal.

## When the Toolbox runs or proposes it

explore's distributions step, for every distribution it fits to a numeric or integer column,
before and, if prepare transformed it, after the transform, on the same stated, seeded sample
of at most 200,000 rows. It always runs, beside the AIC rank and the Anderson-Darling
statistic, and changes nothing.

## What it assumes, and how the Toolbox checks

Nothing beyond the fit itself: it shows the data against the fit, whatever their shape. The
column's quantiles are exact on the sample; the fit's come from the fitted distribution. For
counts, the fitted quantiles step from one whole number to the next, so the points form steps
and the correlation runs a little lower than an equally close continuous fit would give.

## Its effect size, and how to read it

Read the shape of the plot first, then the correlation: "Order value, lognormal fit: the points
follow the line to the 98th percentile, then rise above it (the column's largest orders run
higher than the fit allows); Q-Q correlation 0.998." Read the plot for where a fit fails,
and use AIC to rank the fits.

## What it can't tell you

Whether the values came from that distribution. With many rows every real column departs from
every textbook curve somewhere, which is why the Toolbox shows the plot and never a normality
p-value. Nor does a close fit of the raw column say a model is sound: a model's assumptions are
about its errors.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.3.24 Quantile-Quantile Plot,
  www.itl.nist.gov/div898/handbook/eda/section3/qqplot.htm. One set of quantiles against
  another, the diagonal the points follow when the two match, and how location, spread, shape
  and tails show as departures from it (a probability plot being the same against a
  theoretical distribution).
- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.3.23 Probability Plot Correlation
  Coefficient Plot, www.itl.nist.gov/div898/handbook/eda/section3/ppccplot.htm. The correlation
  of a probability plot as a measure of fit, and that several fits can give close values.
- Wikipedia, "Q–Q plot", en.wikipedia.org/wiki/Q%E2%80%93Q_plot: the plot against a
  theoretical distribution, reading its bends (spread, skew, tails, a shift), points on a
  straight line other than the diagonal, and the plot's correlation.

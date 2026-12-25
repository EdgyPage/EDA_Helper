# Quantile regression

Level: Black Belt
Kind: Method
Runs as: `suite_models: quantile_median`, `suite_models: quantile_p90`
Source checked: yes

## What it is

A straight-line model of a percentile of the Target instead of its mean. At the median, it
predicts the value half the rows fall below, given the Predictors; at the 90th percentile, the
value 9 rows in 10 fall below. Its coefficients say how the median, or the top tenth, moves with
one more unit of a Predictor. Where the 90th percentile's coefficient is larger than the
median's, that Predictor goes with a wider spread, not just a higher middle: long delivery times
at busy sites, say.

## When the Toolbox runs or proposes it

explore always fits both for a number Target (decimal or whole-number), on the full and the
pruned lists of Predictors (the pruned list is what is left once the collinearity step has
dropped Predictors that repeat each other; see the entry on VIF pruning), on a seeded sample of
at most 50,000 complete Training rows, stated with the fit. The Run file's
`suite.settings.sample_rows` can set a smaller sample.

## What it assumes, and how the Toolbox checks

A straight line in each Predictor for the percentile modelled; nothing about the shape of the spread
around it, which is why it suits skewed business data. Its standard errors are statsmodels' default
for quantile regression, which allow the spread to change from row to row. They need the spread of
the misses' middle half. Where those misses are all 0, as they can be when most of the Target is 0,
statsmodels would give no standard error, so the Toolbox uses the Target's standard deviation in
place of that spread.

On the Validation part each is scored like the other models, and also by the share of rows at or
below its prediction, weighted like every overall score by the Split's stratum weights: near 0.5 for
the median model and 0.9 for the 90th-percentile model when they fit. The 90th-percentile model aims
above the middle on purpose, so its median miss is never compared with the others' to choose a best
model.

A fit converges when more steps would barely change it. Here that means that, to within rounding,
no other line has a smaller loss on the rows the fit read, at most 50,000 (see Going further). The
solver can stop early at its iteration limit, or where rounding error keeps it from finding a better
line or leads it back to one it has left. The Model card says when a fit stopped without
converging. Its scores still measure the model as it was fitted, but its coefficients could have
moved further, so don't rest a conclusion on them.

Where several lines share the smallest loss, it takes the one whose predictions of the rows it read
add up to the most. Going further says what settles it where those sums are equal too. So, for a
fit that converged, the order of those rows changes the answer by no more than rounding. With one
group of 40 rows and no Predictors, say, the median is the upper of the two middle values, not the
value halfway between them.

## Its effect size, and how to read it

Each coefficient, in the Target's units, with its interval at the run's confidence level: "each
extra 10 km goes with 6 more minutes at the median (95% interval 5 to 7) and 15 more at the 90th
percentile (12 to 18)".

A coefficient with blank standard errors and no interval is one the fit could not estimate on
its own: its term never varies on the rows the fit read, or repeats other terms. A fill's
indicator can be so on the fit's sample of at most 50,000 Training rows even where it varies on
the Training rows the other models read. It is shown as 0, but that 0 is not an estimate: read
it as no estimate at all, never as a coefficient of zero. The Report's warning names each such term.

## What it can't tell you

Why the percentile moves; and a single row's outcome, which can lie anywhere around it.

## Going further

It minimizes the sum of each row's miss weighted by q for rows above the line and 1 − q for rows
below, where q is the percentile (0.5 or 0.9): the pinball loss. At least one of the lines
with the least loss passes exactly through as many rows as it has coefficients, so those rows'
misses are 0. The solver works in two stages. The first, an interior point method, gets close to
the best line in a few dozen steps, each a weighted least squares fit. The second, a form of the
simplex method, starts from a line through the rows nearest that one. It goes from one such line
to a better one, a row at a time, until none is better.

Where lines share both the smallest loss and the largest sum of predictions, the Toolbox compares
their coefficients in the order of the Model card's table, and takes the line with the larger one at
the first that differs.

## Sources

- Wikipedia, "Quantile regression", en.wikipedia.org/wiki/Quantile_regression: the model of a
  percentile instead of the mean, its use where the spread changes, and its loss (the pinball
  loss), weighting a miss above the line by q and one below by 1 − q.
- statsmodels' documentation, "QuantReg.fit",
  www.statsmodels.org/stable/generated/statsmodels.regression.quantile_regression.QuantReg.fit.html:
  its default standard errors, robust to a spread that changes from row to row, which the Toolbox
  works out at its own exact fit.

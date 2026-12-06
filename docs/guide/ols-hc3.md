# OLS with HC3 standard errors

Level: Black Belt
Kind: Method
Runs as: `suite_models: ols`
Source checked: yes

## What it is

Ordinary least squares, the straight-line regression a Green Belt knows, with every Predictor at
once: each coefficient is how much the Target moves with one more unit of its Predictor, the
other Predictors held fixed. A category is read as one 0/1 term per level, each against its
first level. Its standard errors are HC3's, which allow the spread of the misses to change from
row to row, as it usually does in business data (bigger orders vary more).

## When the Toolbox runs or proposes it

explore always fits it for a Target typed as a decimal number (a whole-number count gets Poisson
regression instead), on the full and the pruned lists of Predictors (the pruned list is what is
left once the collinearity step has dropped Predictors that repeat each other; see the entry on
VIF pruning), both shown. It reads every complete row of the Training part, a chunk of rows at a
time (about 8 MB of values each), so it never holds a million rows at once, and it is scored on
the Validation part beside the other models. The periods Workflow also fits it, on the
Predictors it searches, as one of the models whose misses in each group point to Leads. The
effects Workflow fits it for a number Target as each Node's total-effect model (see that entry).

## What it assumes, and how the Toolbox checks

- A straight-line relation on each Predictor. Gradient boosting and the shallow tree, fitted
  beside it, don't assume one: when their misses on the Validation part are clearly smaller,
  with intervals apart, a bend or a pair of Predictors working together is worth looking for.
- Rows independent of each other. HC3 doesn't fix rows of one Unit that move together; the
  scores' intervals resample whole Units instead.
- No Predictor a combination of the others. The fit is refused when one is, and the warning
  proposes the pruned list.
- A spread that may change from row to row is allowed: that is what HC3 is for, so no test of
  equal spread is run first.

A fit that fails is never switched for another model silently: the Report warns and proposes
what to do. For a skewed positive Target, explore proposes a Gamma model or OLS on the Target's
log beside it (each has its own entry).

## Its effect size, and how to read it

Each coefficient, in business units, with its interval at the run's confidence level: "each extra
staff member goes with $2.10 more revenue a day (95% interval $1.40 to $2.80, n = 61,000 Training
rows), the other Predictors held fixed". The p-value is shown, never used to choose between the full
and pruned fits: they are compared by how far they miss on the Validation part.

## What it can't tell you

Why the Target moves: a coefficient is an association with the other Predictors held fixed, not
what would happen if the Predictor were changed. With a million rows almost every p-value is
tiny, so read the interval's width in business units.

## Going further

HC3 estimates each coefficient's variance from each row's squared miss divided by (1 − h)²,
where h is the row's leverage, its pull on the fit. Rows with high leverage get their misses
inflated, which keeps the standard errors honest in small samples. A row whose leverage is 1
fixes a coefficient alone, and the Toolbox refuses HC3 there.

## Sources

- Wikipedia, "Ordinary least squares", en.wikipedia.org/wiki/Ordinary_least_squares: lead, the fit
  that makes the sum of squared misses smallest.
- Wikipedia, "Heteroskedasticity-consistent standard errors",
  en.wikipedia.org/wiki/Heteroskedasticity-consistent_standard_errors: sections "Problem" and
  "Solution", White's sandwich for misses of different spread but independent rows, HC0 to HC3, HC3
  the one that works best in small samples, and clustered standard errors as a separate extension.
- statsmodels' documentation, "statsmodels.regression.linear_model.RegressionResults.HC3_se",
  www.statsmodels.org/stable/generated/statsmodels.regression.linear_model.RegressionResults.HC3_se.html:
  HC3 as (XᵀX)⁻¹ Xᵀ diag(eᵢ² / (1 − hᵢᵢ)²) X (XᵀX)⁻¹, hᵢᵢ the row's leverage, which the Toolbox's
  streamed fit matches.
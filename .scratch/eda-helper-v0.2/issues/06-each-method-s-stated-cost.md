# Each method's stated cost

Type: research
Status: resolved
Release: 0.2
Blocked by: -
Findings: branch `research/06-stated-costs`, file `.scratch/eda-helper-v0.2/research/06-each-method-s-stated-cost.md`

## Question

What does each method the Toolbox runs cost, as a formula in its sizes? For every `MODELS` row and every other heavy method (the test grid, bootstraps and block bootstraps, distribution fits, association matrices, VIFs and condition indices, Segments by tree, scan and cluster, the Periods search and gate, the effects models), give its time and memory in big O, in the Toolbox's own sizes (rows n, Predictors p, levels k, resamples B, trees, weeks), as the floor libraries implement it, each with a source by the user's rule. Note where the Toolbox's sample caps (200,000 rows for most models) bound n.

## Answer

Resolved 2026-12-04 by research (commit `4f6d04d` on `research/06-stated-costs`; never merged).
One table gives each method's time and memory in big O in the Toolbox's sizes, from its code and
the floor libraries' docs and source; nothing was timed (that is 08). It covers every `MODELS` row
(the 200,000-row cap bounds 13 fits; elastic net and kNN fit smaller samples; OLS, the GLMs and
naive Bayes stream every Training row), scoring and checks, the test grid, associations,
collinearity and pruning, distribution fits, the four Segment kinds and their tables, the Periods
search, gate and effects, and the effects models.

Not sourced, and marked so: the studentized range's sf and ppf (Games–Howell), the binned matrix in
histogram gradient boosting, liblinear's cost per iteration, Weibull's fallback optimizer,
statsmodels' numerical Hessian after BFGS, the multivariate hypergeometric draw, and MiniBatchKMeans.

What it means for 0.2: at 1,000,000 rows by 40 columns, the 2,000-resample intervals have no row
cap and likely cost more than every model fit together: the Kruskal–Wallis effect size ranks all
800,000 Training and Validation rows 2,000 times for each measure in three groups or more, and the
Segment tables make 10,000 statistic calls per Segment per model however small the Segment (a
Grouping column by month makes thousands). The day-grain Periods search's memory grows with the
days squared (about 750 MB over ten years). These go to 08 to measure and 09 to fix.

# Cramér's V, bias-corrected

Level: Black Belt
Kind: Method
Runs as: `associations.cramers_v`
Source checked: yes

## What it is

How strongly two category columns go together, from 0 (the shares of one are the same in every
level of the other) to 1 (each level of one goes with exactly one level of the other). It answers
"does knowing one category tell me which level of the other a row is likely in?" The Toolbox
takes Bergsma's correction, which takes out the association chance alone puts in: uncorrected,
V is above 0 even for two unrelated columns, and more so with many levels and few rows.

## When the Toolbox runs or proposes it

explore's association matrix gives it for every pair of category columns, every category against
a yes/no or ordered column, and every pair of yes/no columns, among the run's Targets and
Predictors. It always runs, on the rows where both have a value. (The Cramér's V that Mood's
median test gives as its effect size is a different use, with its own entry.)

## What it assumes, and how the Toolbox checks

It assumes nothing about order: an ordered column's levels are read as plain categories here. No
analytic interval exists, so its interval is always a percentile bootstrap: 2,000 tables, each
drawing as many rows as the table holds, each row falling in a cell with that cell's share, which
is the same as resampling the rows. Each drawn table puts chance's association in a second time,
so the interval is centred on the estimate, in V squared, where that share adds (see "The
bootstrap interval"). Without that centring, 120 unrelated levels against 3 over 2,400 rows
gave V 0.055 with an interval of 0.190 to 0.256, wholly above it; centred, it is 0 to 0.136. If
some resampled table keeps only one level of a column, V can't be taken on it and the interval
is left empty; the Report then shows that claim greyed, with the reason. A column with one value in the rows both have has no V, and the matrix says so.

## Its effect size, and how to read it

V is itself the effect size. "The site and the delivery firm go together (Cramér's V 0.43, 95%
interval 0.26 to 0.61, n = 100)": read the cross-table of counts beside it to see which sites use
which firm. V has no sign.

## What it can't tell you

That one category makes the other happen, or which levels go together: read the table for that. V is
not on the same scale as Pearson's r or eta, so don't rank them against each other.

## Going further

With chi-squared the table's Pearson statistic, `phi² = chi² / n`. Bergsma's correction:
`phi²~ = max(0, phi² - (k - 1)(r - 1) / (n - 1))`, `k~ = k - (k - 1)² / (n - 1)`,
`r~ = r - (r - 1)² / (n - 1)`, and `V~ = sqrt(phi²~ / min(k~ - 1, r~ - 1))`, with r the table's
rows and k its columns that hold a count (this r is a count of rows, not Pearson's r). The
`max(0, ...)` is why some cells show exactly 0. Worked: a table of 100 rows, `30 10 10` over
`10 30 10` (r = 2, k = 3), has chi² 20, so phi² is 0.2 and uncorrected V is 0.45. Corrected,
phi²~ = 0.2 - (2 × 1) / 99 = 0.180, r~ = 2 - 1/99 = 1.99 and k~ = 3 - 4/99 = 2.96, so the
smaller of r~ - 1 and k~ - 1 is 0.99, and `V~ = sqrt(0.180 / 0.99) = 0.43`. A perfect two-by-two
table stays at 1.

## Sources

- Wikipedia, "Cramér's V", en.wikipedia.org/wiki/Cram%C3%A9r%27s_V: the measure, that
  uncorrected it overstates the association, and, under "Bias correction", Bergsma's (2013)
  corrected V, Journal of the Korean Statistical Society, 42(3), 323-328, as written above. The
  worked example was recomputed with SciPy's `chi2_contingency`.

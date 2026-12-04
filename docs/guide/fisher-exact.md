# Fisher's exact test

Level: Black Belt
Kind: Method
Runs as: `suite_tests: fisher_exact`
Source checked: yes

## What it is

The test of whether two category columns are related that needs no large counts. Keeping the
table's row and column totals as they are, it asks how likely a table this far from "unrelated"
is: the p-value is the summed chance of every table with those totals that is no more likely
than the one seen.

## When the Toolbox runs or proposes it

explore's test grid runs it in place of the chi-square test, or of the two-proportion z-test,
whenever an expected count of the table is under 5, and its note says so: "An expected count is
under 5 (the smallest is 2.3), so Fisher's exact test runs in place of the chi-square test."

## What it assumes, and how the Toolbox checks

Rows independent of each other. It asks nothing of the counts' size.

For a 2-by-2 table the Toolbox calls SciPy's `fisher_exact`. For a larger table SciPy has the
test only from version 1.15, so the Toolbox estimates the p-value: it draws 10,000 tables at
random with the same row and column totals (seeded), and gives the share no more likely than
the one seen, counting the one seen among them, as R's `fisher.test` does when it simulates.
The note says how many tables and which seed. With 10,000 tables the estimate's standard
error is at most 0.005, so it is nearly always within 0.01 of the exact p-value.

## Its effect size, and how to read it

The same as the test it stands in for: for a yes/no Target in two groups the difference in
shares of yes, then the odds ratio; in three or more groups the largest gap between two levels'
shares, then Cramér's V; for a category Target Cramér's V alone. Its statistic is the chance of
the table seen among all tables with its totals, not its p-value.

## What it can't tell you

Why the columns go together. With very few rows, every interval is wide: read it.

## Going further

The chance of a table with row totals `r` and column totals `c` is the hypergeometric
`prod(r_i!) prod(c_j!) / (n! prod(n_ij!))`. The Toolbox's own software checks hold its p-value
for a 2-by-3 table to the sum over every table, listed by hand, and for the job satisfaction
table on R's help page to R's p-value, 0.7827, within 0.01.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 7.3.3 How can we determine whether two
  processes produce the same proportion of defectives?,
  www.itl.nist.gov/div898/handbook/prc/section3/prc33.htm. Fisher's exact test for small
  samples.
- Wikipedia, "Fisher's exact test", en.wikipedia.org/wiki/Fisher%27s_exact_test. The test, the
  hypergeometric chance of a 2-by-2 table, the two-sided p-value as the sum over tables no more
  likely than the one seen, and its extension beyond 2 by 2, with Monte Carlo estimates.
- Weisstein, E. W., "Fisher's Exact Test", MathWorld, mathworld.wolfram.com/FishersExactTest.html.
  The chance of a table of any size with its row and column totals.
- SciPy's documentation of `scipy.stats.fisher_exact`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.fisher_exact.html. The 2-by-2 test
  the Toolbox calls.
- SciPy 1.15.0 Release Notes, docs.scipy.org/doc/scipy/release/1.15.0-notes.html. That
  `fisher_exact` takes tables other than 2 by 2 from version 1.15.
- R's manual page for `fisher.test`, on the R project's site at
  search.r-project.org/R/refmans/stats/html/fisher.test.html. Simulated p-values,
  conditional on the row and column totals, and the job satisfaction example's p-value, 0.7827.

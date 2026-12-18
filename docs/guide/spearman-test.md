# Correlation test (Spearman)

Level: Black Belt
Kind: Method
Runs as: `suite_tests: spearman`
Source checked: yes

## What it is

The rank test of whether two columns rise or fall together: Spearman's rho, Pearson's r of the
two columns' ranks, with its p-value. It asks whether one tends to be higher where the other is,
in a straight line or not, and a few extreme values can't move it far.

## When the Toolbox runs or proposes it

explore's test grid always runs it beside Pearson's correlation test, on every number Target
against a number Predictor, as that test's check, counted once with it; where the two disagree
at the 5% level, the claim says so. It also runs on its own for an ordered Target (such as a
rating) against a number or an ordered Predictor, the ordered column read by its levels' order.

## What it assumes, and how the Toolbox checks

Rows independent of each other, and a pattern that only rises or only falls. SciPy's p-value
is an approximation that its documentation calls accurate only for very large samples, over
500 rows; with fewer, read the p-value as near, not exact.

## Its effect size, and how to read it

Rho itself, from -1 to 1, with Fisher's z interval (see "Spearman's rho"). It is standardized
only. "Rating against staff on shift: Spearman rho 0.22 (95% interval 0.16 to 0.27). Spearman's
correlation test: rho = 0.22, df = 1,198, p = 1.3e-14."

## What it can't tell you

How much one column moves with the other, in its units, or why. A pattern that rises and then
falls can give a rho near 0.

## Going further

Rho is Pearson's r of the ranks, ties given their mean rank; its test is
`t = rho sqrt(n - 2) / sqrt(1 - rho^2)` on `n - 2` degrees of freedom. The Toolbox's own
software checks hold rho and p to SciPy's `spearmanr`.

## Sources

- Wikipedia, "Spearman's rank correlation coefficient",
  en.wikipedia.org/wiki/Spearman%27s_rank_correlation_coefficient. The measure as Pearson's r
  of the ranks, ties given their mean rank, and its t test on n - 2 degrees of freedom.
- SciPy's documentation of `scipy.stats.spearmanr`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html. The function the
  Toolbox calls, and its note that the p-value is accurate only for over 500 rows.

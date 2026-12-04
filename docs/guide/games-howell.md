# Games-Howell follow-up

Level: Beyond
Kind: Method
Runs as: `suite_tests: games_howell`
Source checked: yes

## What it is

The follow-up to Welch's ANOVA: where that test asks whether the levels' means are all alike,
Games-Howell compares every pair of levels: the difference in their means, with a p-value and a 95% interval that
each allow for how many pairs were compared. It is Tukey's follow-up for groups whose spreads
may differ, the follow-up to Welch's ANOVA as Tukey's is to the classic one.

## When the Toolbox runs or proposes it

explore's test grid runs it after every Welch's ANOVA, whatever that test's p-value, and writes
one Test ledger entry for each pair of levels. With k levels there are k(k - 1)/2 pairs: 3 for
three sites, 45 for ten.

## What it assumes, and how the Toolbox checks

The same as Welch's ANOVA: rows independent, each group's mean close to normal (Cochran's rule,
checked there). It doesn't assume the groups vary alike.

## Its effect size, and how to read it

Each pair's difference in means, in the Target's units, the second level less the first, with
its interval. With three sites: "south less east: $14.20 (95% CI $6.10 to $22.30), p = 0.0001."
The pair with the
largest gap gives Welch's ANOVA its effect in business units. Each p-value is already allowed
for every pair compared: don't adjust it again.

## What it can't tell you

Why two levels differ. Pairs the Report doesn't show still count: the allowance covers them all.

## Going further

For each pair, `t = (mean2 - mean1) / sqrt(s1^2 / n1 + s2^2 / n2)` on Welch's degrees of
freedom, as in Welch's t-test; the p-value is the studentized range distribution's for k groups
at `t sqrt(2)`, and the interval is `difference ± q(0.95; k, df) / sqrt(2) × standard error`.
SciPy has it only from version 1.16 (`tukey_hsd(..., equal_var=False)`), so the Toolbox writes
it on SciPy's `studentized_range` distribution; its own software checks hold each pair to that
formula worked by hand, and to SciPy's where SciPy has it.

## Sources

- SciPy's documentation of `scipy.stats.tukey_hsd`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.tukey_hsd.html: its `equal_var=False`
  setting performs Games and Howell's (1976) test, which doesn't assume equal spreads; SciPy's
  1.16.0 release notes, docs.scipy.org/doc/scipy/release/1.16.0-notes.html, that the setting
  was added then; and its source, github.com/scipy/scipy/blob/main/scipy/stats/_hypotests.py,
  for the formula: each pair's standard error from s² / n of each group, Welch's degrees of
  freedom, the studentized range's p-value at the difference over the standard error times
  √2, and the interval's half-width the studentized range's 95th percentile over √2 times the
  standard error.
- Wikipedia, "Tukey's range test", en.wikipedia.org/wiki/Tukey%27s_range_test. The studentized
  range, and Tukey's test as a t-test that allows for every pair compared.
- NIST/SEMATECH e-Handbook of Statistical Methods, 7.4.7 How can we make multiple comparisons?,
  www.itl.nist.gov/div898/handbook/prc/section4/prc47.htm. Why pairwise tests need an
  allowance for how many are made.

# Cramer's V for Mood's median test, bias-corrected

Level: Black Belt
Kind: Method
Runs as: `effect_sizes.moods_median_cramers_v`
Source checked: yes

## What it is

The effect size of Mood's median test. Mood's test counts, in each group, the values above the
median of all the values and those not above it, in a table of two rows and one column per
group. Cramer's V of that table says how far the groups' shares above the grand median differ,
from 0 (every group has the same share) to 1 (each group lies wholly above or wholly not above).
The Toolbox takes Bergsma's correction, as it does for Cramér's V between two columns:
uncorrected, V reads above 0 even where the groups differ by chance alone, and more so with many
small groups.

## When the Toolbox runs or proposes it

explore's test grid runs Mood's median test where a numeric Target has outliers, beside Welch's
t-test or Welch's ANOVA, and gives Cramer's V with it, after each group's median in business
units.

## What it assumes, and how the Toolbox checks

It assumes nothing about how the values are spread, and a few extreme values barely move it. No
analytic interval exists, so its interval is always the percentile bootstrap's, each group
resampled within itself and the interval centred on the estimate, in V squared (see "The
bootstrap interval"). It refuses data where no value lies above the grand median.

## Its effect size, and how to read it

"Half of all deliveries take over 3 days; of the north site's 200, 70% do, and of the south
site's 400, 40% (n = 600; Cramer's V, bias-corrected, 0.28, 95% interval 0.20 to 0.36)." Read the
shares first.

## What it can't tell you

How far apart the groups' medians are, or anything about the values far from the median.

## Going further

`V = sqrt(chi-square / (n (min(rows, columns) - 1)))` (Cramer 1946); with two rows it is
`sqrt(chi-square / n)`. The chi-square here is the table's, without Yates' correction. Values at
the grand median count as not above it, as in SciPy's `median_test`. Bergsma's correction is the
one in "Cramér's V, bias-corrected": with phi squared `chi-square / n`, a table of 2 rows and k
groups, `phi²~ = max(0, phi² - (k - 1) / (n - 1))`, and V the root of `phi²~` over the smaller
of `2 - 1 / (n - 1)` and `k - (k - 1)² / (n - 1)`, less 1. With 1, 2, 3, 7 against 4, 5, 6, 8
the grand median is 4.5, the table is 1 and 3 above, 3 and 1 not, and the chi-square is 2, so
uncorrected V = 0.5. Corrected, phi²~ = 2 / 8 - 1 / 7 = 0.107, over 2 - 1 / 7 - 1 = 0.857, so
V = 0.35. This V is the test's own; Cramer's V as an association between two category columns
has its own entry.

## Sources

- Wikipedia, "Cramer's V", en.wikipedia.org/wiki/Cram%C3%A9r%27s_V. The measure, its formula
  and its range of 0 to 1, as Harald Cramer published it in 1946, and, under "Bias correction",
  Bergsma's (2013) corrected V.
- Wikipedia, "Median test", en.wikipedia.org/wiki/Median_test. The test, also called Mood's
  median test: counts above, and at or below, the grand median, by Pearson's chi-square test.
- SciPy's documentation of `scipy.stats.median_test`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.median_test.html, and of
  `scipy.stats.contingency.association`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.contingency.association.html. The
  table, with values at the grand median counted below, and Cramer's V without Yates'
  correction, which the Toolbox's own software checks compare it with.

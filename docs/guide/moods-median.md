# Mood's median test

Level: Black Belt
Kind: Method
Runs as: `suite_tests: moods_median`
Source checked: yes

## What it is

A test of groups that reads each value only as above, or not above, the median of all the rows.
It makes a table of those two counts by group and runs the chi-square test on it, asking
whether the groups' shares above that median differ by more than chance. Since a value far
out counts the same as one just above the median, a few extreme values can't move it.

## When the Toolbox runs or proposes it

explore's test grid runs it beside Welch's t-test or Welch's ANOVA (and their usual rank test)
when a group of a number Target has extreme outliers: a value beyond its box plot's outer
fences, 3 times the spread of the group's middle half past its quartiles. Minitab's guidance
prefers Kruskal-Wallis's test when there are no outliers, and Mood's median test when there are.
It is a check beside the main test, counted once with it.

## What it assumes, and how the Toolbox checks

- **Rows independent of each other.**
- **Every expected count in its table is 5 or more**, as for any chi-square test; the Toolbox
  checks it and says when it fails.

Values equal to the median of all the rows count as "not above", SciPy's default. With two
groups SciPy applies Yates' correction. Like the other rank tests, the Toolbox reads it as a
**difference in distribution**: a difference in the shares above the overall median.

## Its effect size, and how to read it

Cramér's V of its 2-by-k table, corrected for chance, from 0 to 1, with a bootstrap interval
(see "Cramer's V for Mood's median test, bias-corrected"). "Delivery days by site: Cramer's V
(Mood's median), bias-corrected, 0.12 (95% interval 0.07 to 0.17). Mood's median test:
chi-square = 17.2, df = 2, p < 0.001, n = 1,200."

## What it can't tell you

How far apart the groups sit: it reads only above or not above one value. Nor why.

## Going further

The table holds, for each group, the count above the median of all the rows and the count not
above it; the statistic is the chi-square test's on that table. The Toolbox's own software
checks hold the statistic and p to SciPy's `median_test`.

## Sources

- SciPy's documentation of `scipy.stats.median_test`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.median_test.html. The test, its
  table of counts above and below the grand median, ties counted below by default, and Yates'
  correction with two groups.
- Wikipedia, "Median test", en.wikipedia.org/wiki/Median_test. The test as a Pearson's
  chi-square test of counts above, and at or below, the grand median.
- NIST/SEMATECH e-Handbook of Statistical Methods, 7.1.6 What are outliers in the data?,
  www.itl.nist.gov/div898/handbook/prc/section1/prc16.htm. Inner and outer fences, and
  values beyond the outer fences as extreme outliers.
- Minitab's help, "Overview for Mood's Median Test",
  support.minitab.com/en-us/minitab/help-and-how-to/statistics/nonparametrics/how-to/mood-s-median-test/before-you-start/overview,
  and "Data considerations for Kruskal-Wallis Test",
  support.minitab.com/en-us/minitab/help-and-how-to/statistics/nonparametrics/how-to/kruskal-wallis-test/before-you-start/data-considerations.
  Kruskal-Wallis's test when there are no outliers, Mood's median test when there are.

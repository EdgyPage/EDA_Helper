# Wilcoxon signed-rank test

Level: Black Belt
Kind: Method
Runs as: `suite_tests: wilcoxon`
Source checked: yes

## What it is

The rank test of paired differences, the rank-based check beside the paired t-test. Each
Unit's difference between its two rows is ranked by its size, ignoring its sign, and the test
asks whether the ranks of the differences above zero outweigh those below more than chance
would.

## When the Toolbox runs or proposes it

explore's test grid runs it beside the paired t-test, whenever that runs: the Run file names a
Unit key and every Unit has one row in each of the Predictor's two levels. It is that test's
check, counted once with it.

## What it assumes, and how the Toolbox checks

Pairs independent of each other, and differences spread about alike on both sides of their
centre (SciPy's hypothesis is differences spread evenly about zero). Differences of exactly zero
are left out, SciPy's default. The Toolbox reads it as a **difference in distribution**: it
asks whether the differences tend to fall more on one side of zero than the other, not only
whether their median does.

## Its effect size, and how to read it

The median of the paired differences, in the Target's units, with a percentile bootstrap
interval (2,000 resamples, seeded). "Handling minutes, after less before: median of the paired
differences 2.0 minutes (95% interval 1.0 to 3.0), 40 Units. Wilcoxon's signed-rank test: W = 150,
p < 0.001." A standardized effect isn't given.

## What it can't tell you

Why the two measurements differ, or where in the distribution they differ most.

## Going further

W is the sum of the ranks of the differences on one side of zero, the smaller of the two sums.
With 50 pairs or fewer and no ties or zeros SciPy gives an exact p-value; otherwise a normal
approximation. The Toolbox's own software
checks hold W and p to SciPy's `wilcoxon`.

## Sources

- Wikipedia, "Wilcoxon signed-rank test",
  en.wikipedia.org/wiki/Wilcoxon_signed-rank_test. The test, its statistic, its hypothesis of
  differences symmetric about zero, and dropping zero differences.
- SciPy's documentation of `scipy.stats.wilcoxon`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.wilcoxon.html. Its hypothesis, zero
  differences discarded by default, the smaller rank sum as its statistic, and its exact
  p-value for 50 differences or fewer, approximate otherwise.

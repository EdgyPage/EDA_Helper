# Cohen's d

Level: Black Belt
Kind: Method
Runs as: `effect_sizes.cohens_d`
Source checked: no

## What it is

The difference between two groups' means divided by their pooled standard deviation: how many
standard deviations apart the groups sit. It puts a difference in dollars and one in days on one
scale, so a reader can compare Targets measured in different units.

## When the Toolbox runs or proposes it

The Toolbox computes it, but a claim gives Hedges' g, the same measure with a correction for
small groups; with groups of more than a few dozen rows the two agree to two decimals. This
entry is for readers who meet d elsewhere and want to know how it relates.

## What it assumes, and how the Toolbox checks

The pooled standard deviation assumes the two groups vary about alike. The Toolbox doesn't check
this for d; where the spreads differ, read the difference in means in business units. Its
analytic interval is a normal approximation that leans on each group's mean being close to
normal. When a group has fewer than 30 rows, or is too skewed for its size by Cochran's rule (a
rule made for means, borrowed here), the Toolbox uses the percentile bootstrap interval instead
and says so. It refuses two groups that hold no spread within them, since there is nothing to
divide by.

## Its effect size, and how to read it

It is a standardized effect, so the Report gives it second: "Revenue at the south site is $18
higher a day (95% interval $9.50 to $26.50, n = 1,200); d = 0.24 (0.13 to 0.35)", that is, the
sites sit about a quarter of a standard deviation apart. The Toolbox never labels d with Cohen's
size words: what matters is the difference in dollars, which only the business can judge.

## What it can't tell you

Whether the difference matters to the business, or why the groups differ. A d from groups with
very different spreads describes neither group well.

## Going further

`d = (mean1 - mean2) / s`, with `s` the square root of `((n1 - 1) s1^2 + (n2 - 1) s2^2) / (n1 +
n2 - 2)`. Its standard error is the square root of `(n1 + n2) / (n1 n2) + d^2 / (2 (n1 + n2))`,
and the interval is d plus or minus 1.96 standard errors (Hedges and Olkin 1985). The Toolbox's
own software checks hold both to Borenstein and colleagues' worked example: means 103 and 100,
SDs 5.5 and 4.5, 50 in each group, give d = 0.5970 with a standard error of 0.2044.

## Sources

- Cohen, J. (1988). Statistical Power Analysis for the Behavioral Sciences, 2nd ed., Erlbaum,
  ch. 2. The measure.
- Hedges, L. V., & Olkin, I. (1985). Statistical Methods for Meta-Analysis. Academic Press. The
  standard error.
- Borenstein, M., Hedges, L. V., Higgins, J. P. T., & Rothstein, H. R. (2009). Introduction to
  Meta-Analysis. Wiley, ch. 4, equations 4.18 to 4.20. The formulas and the worked example the
  tests hold.
- Cochran, W. G. (1977). Sampling Techniques, 3rd ed., Wiley, section 2.15. When the bootstrap
  is used instead.

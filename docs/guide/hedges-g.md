# Hedges' g

Level: Black Belt
Kind: Method
Runs as: `effect_sizes.hedges_g`
Source checked: no

## What it is

Cohen's d with a small correction for small groups: d slightly overstates how far apart two
groups sit when they are small, and Hedges' g takes that out. Like d, it says how many standard
deviations apart two groups sit.

## When the Toolbox runs or proposes it

explore's test grid gives it as the standardized effect, second, after the difference in means,
beside Welch's t-test for a numeric Target and a Predictor with two levels.

## What it assumes, and how the Toolbox checks

The same as Cohen's d: two groups that vary about alike, which the Toolbox doesn't check (where
the spreads differ, read the difference in means), and, for its analytic interval, each group's
mean close to normal. When a group has fewer than 30 rows, or is too skewed for its size by
Cochran's rule (a rule made for means, borrowed here), the Toolbox uses the percentile bootstrap
interval instead and says so. It refuses two groups with no spread within them.

## Its effect size, and how to read it

"Revenue at the south site is $18 higher a day (95% interval $9.50 to $26.50, n = 1,200); g =
0.24 (0.13 to 0.35)." Read the dollars first; g lets a reader set this difference beside one in
another unit. The Toolbox never labels g with Cohen's size words.

## What it can't tell you

Whether the difference matters to the business, or why the groups differ.

## Going further

`g = J d`, with `J = 1 - 3 / (4 (n1 + n2) - 9)`, and g's standard error is d's times J (Hedges
1981; Borenstein et al. 2009, equations 4.22 to 4.24). With 50 in each group J is 0.9923, so the
correction matters only for small groups. The Toolbox's own software checks hold g = 0.5924 with
a standard error of 0.2028 on Borenstein and colleagues' worked example.

## Sources

- Hedges, L. V. (1981). Distribution theory for Glass's estimator of effect size and related
  estimators. Journal of Educational Statistics, 6(2), 107-128. The correction.
- Borenstein, M., Hedges, L. V., Higgins, J. P. T., & Rothstein, H. R. (2009). Introduction to
  Meta-Analysis. Wiley, ch. 4. The formulas and the worked example the tests hold.
- Cochran, W. G. (1977). Sampling Techniques, 3rd ed., Wiley, section 2.15. When the bootstrap
  is used instead.

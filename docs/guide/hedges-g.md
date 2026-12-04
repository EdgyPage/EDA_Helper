# Hedges' g

Level: Black Belt
Kind: Method
Runs as: `effect_sizes.hedges_g`
Source checked: yes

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
Cochran's rule (more than 25 times its squared skew in rows, a rule made for means, borrowed
here), the Toolbox uses the percentile bootstrap interval instead and says so. It refuses two
groups with no spread within them.

## Its effect size, and how to read it

"Revenue at the south site is $18 higher a day (95% interval $9.50 to $26.50, n = 1,200); g =
0.24 (0.13 to 0.35)." Read the dollars first; g lets a reader set this difference beside one in
another unit. The Toolbox never labels g with Cohen's size words.

## What it can't tell you

Whether the difference matters to the business, or why the groups differ.

## Going further

`g = J d`, with `J = 1 - 3 / (4 (n1 + n2) - 9)`, Hedges' (1981) close approximation to the exact
correction, and g's standard error is d's times J, since g's variance is J squared times d's
(Lin and Aloe 2021). With 50 in each group J is 0.9923, so the correction matters only for small
groups. The Toolbox's own software checks hold g = 0.5924 with a standard error of 0.2028 on the
worked example in the Cohen's d entry (d = 0.5970, standard error 0.2044).

## Sources

- Wikipedia, "Effect size", en.wikipedia.org/wiki/Effect_size, section "Hedges' g". The measure,
  its bias in small samples, and the correction J with its approximation
  `1 - 3 / (4 (n1 + n2) - 9)`.
- Lin, L., & Aloe, A. M. (2021). Evaluation of various estimators for standardized mean
  difference in meta-analysis. Statistics in Medicine, 40(2), 403-426. Freely readable at
  pmc.ncbi.nlm.nih.gov/articles/PMC7770064, sections 2.2 and 2.3. `g = J d`, J's exact form and
  its approximation, and g's variance as J squared times d's (equations 6 and 12). The worked
  example is the Toolbox's tests', recomputed from these formulas.
- Qing, C., & Valliant, R. (2024). Extending Cochran's Sample Size Rule to Stratified Simple
  Random Sampling. Slides, Federal Committee on Statistical Methodology conference,
  www.statspolicy.gov/assets/fcsm/files/docs/2024-conference-docs/H/H1.2_Qing.pdf, slide 5.
  Cochran's rule, more than 25 times the squared skew in rows for a mean's 95% interval, which
  sets when the bootstrap is used instead.

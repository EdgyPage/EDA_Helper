# Cohen's d

Level: Black Belt
Kind: Method
Runs as: `effect_sizes.cohens_d`
Source checked: yes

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
normal. When a group has fewer than 30 rows, or is too skewed for its size by Cochran's rule
(more than 25 times its squared skew in rows, a rule made for means, borrowed here), the Toolbox
uses the percentile bootstrap interval instead and says so. It refuses two groups that hold no
spread within them, since there is nothing to divide by.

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
and the interval is d plus or minus 1.96 standard errors (the large-sample form Lin and Aloe
give as Borenstein and colleagues'). The Toolbox's own software checks hold both to a worked
example: means 103 and 100, SDs 5.5 and 4.5, 50 in each group, give d = 0.5970 with a standard
error of 0.2044, as the formulas above give.

## Sources

- Wikipedia, "Effect size", en.wikipedia.org/wiki/Effect_size, section "Cohen's d". The measure,
  with the pooled standard deviation on n1 + n2 - 2, and Cohen's small, medium and large values,
  which the Toolbox doesn't use.
- Lin, L., & Aloe, A. M. (2021). Evaluation of various estimators for standardized mean
  difference in meta-analysis. Statistics in Medicine, 40(2), 403-426. Freely readable at
  pmc.ncbi.nlm.nih.gov/articles/PMC7770064, section 2.2. d's standard error, equation 6, the
  large-sample form cited to Borenstein and colleagues. The worked example is the Toolbox's
  tests', recomputed from these formulas.
- Qing, C., & Valliant, R. (2024). Extending Cochran's Sample Size Rule to Stratified Simple
  Random Sampling. Slides, Federal Committee on Statistical Methodology conference,
  www.statspolicy.gov/assets/fcsm/files/docs/2024-conference-docs/H/H1.2_Qing.pdf, slide 5.
  Cochran's rule, more than 25 times the squared skew in rows for a mean's 95% interval, which
  sets when the bootstrap is used instead.

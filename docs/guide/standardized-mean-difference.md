# The standardized mean difference between the Split's parts

Level: Black Belt
Kind: Method
Runs as: `split.split_of`
Source checked: yes

## What it is

One of the checks that the parts of the Split match. For a number column, it is the Training
part's mean less a held-out part's mean, divided by the two parts' pooled standard deviation:
how many standard deviations apart the two means sit. 0 means the means are equal; 0.1 means
they are a tenth of a standard deviation apart. Being a ratio, it reads the same for a column in
dollars as for one in days, and unlike a p-value it doesn't change with the number of rows.

## When the Toolbox runs or proposes it

Whenever the Split is made, in prepare, for each number column the Split checks (never a
Target): the Training part against the Validation part, and the Training part against the
Confirmation part. It always runs, and changes nothing by itself; where the Run file wrote a
rule for drawing again beforehand, a Split drawn at random is drawn again while any of them is
over 0.1, at most 20 times.

## What it assumes, and how the Toolbox checks

Only rows with a value count; a part with fewer than 2 such rows, or a column with no spread,
gives 0, which then says only that the difference couldn't be measured. The mean and standard deviation describe a skewed column's centre less well than its
median, which is why the KS statistic is measured beside it on every number column.

## Its effect size, and how to read it

It is itself an effect size, read against the 0.1 flag: "Distance to customer: 0.03, Training
against Validation; 0.14, Training against Confirmation, over the 0.1 flag." In a forward Split
(by whole years) a value over 0.1 is drift, the column moving over time, and the Report gives it
as a finding; in the other shapes it is a failed match.

## What it can't tell you

Whether the parts differ in spread or shape: two parts with the same mean and very different
tails give 0. The KS statistic and the energy distance catch those.

## Going further

With means m1 and m2 and standard deviations s1 and s2, it is (m1 - m2) / √((s1² + s2²) / 2),
Austin's form for checking that two groups match, the same idea as Cohen's d with a pooled
spread that gives each part equal weight whatever its size. Some in that literature take a
difference of 0.1 or more as a meaningful imbalance, though Austin notes there is no clear
consensus on the line.

## Sources

- Austin, P. C. (2009). Balance diagnostics for comparing the distribution of baseline
  covariates between treatment groups in propensity-score matched samples. Statistics in
  Medicine, 28(25), 3083-3107. Freely readable at pmc.ncbi.nlm.nih.gov/articles/PMC3472075,
  section 3.2. The formula (equation 1), that unlike a test it isn't swayed by the number of
  rows, the 0.1 line some researchers use, and that matching means can hide differences in
  spread.
- Wikipedia, "Effect size", en.wikipedia.org/wiki/Effect_size, section "Cohen's d". The
  standardized mean difference with a pooled standard deviation.

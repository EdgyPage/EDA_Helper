# Experiment designs and checks

Type: task
Status: open
Blocked by: 02, 10

## What to build

D37 Q10 and Q11's analysis, in `designs.py`:

- reading the design: A/B and A/B/n, full factorials (2-level and general), 2-level fractional
  factorials with the aliased terms found from the model matrix's rank and named, randomized
  blocks as a fixed term; the out designs named with their reasons;
- a number response: OLS on factors coded -1/+1, a Type II ANOVA through statsmodels'
  `anova_lm`, two-way interactions by default and three-way when named; a yes/no response: a
  Logit with differences in percentage points; each effect in the response's units with its
  95% interval; Lenth's PSE for an unreplicated design;
- the checks, each a warning: sample ratio mismatch (chi-square against the planned shares,
  p under 0.001), balance by the standardized mean difference past 0.1 (`split.py`'s, made
  public and taking any group coding), cell counts with empty cells named, standard errors
  clustered by `randomized_by` where it isn't the row, and the residuals' inputs;
- intent to treat where `compliance` shows rows didn't get their assignment.

## Files

- eda_helper/designs.py
- eda_helper/split.py
- tests/toolbox/test_designs.py (new), tests/toolbox/test_split.py
- docs/guide/: factorial-designs, aliasing, sample-ratio-mismatch, lenth-pse (new)

## Implements

D37 Q10, Q11.

## Done when

- On a synthetic 2^(4-1) design the aliased pairs are named and the planted effects found; a planted assignment skew trips the SRM warning.
- Scaling along rows (250,000 to 500,000) and along its count, each at most 2.5 times as long; memory flat as the count doubles.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


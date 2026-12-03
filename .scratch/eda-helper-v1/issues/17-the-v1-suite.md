# The v1 suite of tests, transforms and models

Type: grilling
Status: open
Blocked by: 06, 09, 10, 13, 24

## Question

HITL. From tickets 06, 09 and 10: which tests, transforms, association measures, models and pruning methods make v1; which run by default for each Target type; which are Proposals and which are always reported; how the naive baselines and the pruned models are compared on held-out data; and how a Run file picks from the suite. Include the control charts (I-MR, X̄-R, X̄-S, p, np, c, u), which need time order but no spec limits and must be written in numpy (ticket 06), against the user's wish for "as many models as you can create without business context" (ticket 09's lean shortlist is only a proposal).

## Comments

2026-12-03, the user (Q25): explore also shows variances, box plots and distribution fits
before and after each transform (which distributions are fitted, and how the fit is judged
and shown), and summarizes skewed data by medians and quantiles, never the mean alone. Each
model's performance is shown as the spread of its errors, per segment (ticket 25).

2026-12-03, the user (round of Q32–Q42): (Q40) best model per Segment and best overall, both reported.

2026-12-03, defaults the user accepted ("Accept B"), from the research tickets' open questions. The grilling session confirms them and settles what's left.

Tests:
- Welch's t-test and ANOVA always, never chosen by a pre-test.
- Rank-based tests chosen by sample size and a visual check, not a normality p-value.
- Anderson–Darling is the normality test shown; Ryan–Joiner dropped.
- Rank tests worded "differences in distribution", not "in medians".
- Games–Howell follow-ups; Type II sums of squares for unbalanced data; interactions not
  tested by default.
- Control charts: limits from the data in hand only; Western Electric rule 1 always, other
  run rules optional; chart constants computed in code, with their source cited.
Transforms and pruning:
- Box–Cox λ rounded to a standard value (log, sqrt, none, reciprocal) inside its CI.
- No `log1p` default with zeros: Yeo–Johnson instead.
- A Target transform is proposed from the model's residuals only.
- Default pruning looks only at the Predictors (VIF); Target-aware pruning only behind a split.
- No stepwise selection; the Statistics guide explains why.
- VIF flags at 5 and 10, each shown with its source.
- One association matrix across column types, each cell labelled with its measure; Cramér's V
  bias-corrected.
Models:
- Fits stream through all rows where they can, else a seeded 200,000-row sample stated in the
  Report.
- Rare categories pooled into "Other", recorded in the Lineage.
- A Gamma or log-OLS model for a skewed positive Target is proposed, never switched silently.
- Classifiers get calibration curves.
- A failed diagnostic gives a warning and a proposed alternative, never a silent switch.
- Missing values: complete cases with counts shown; "was missing" indicators proposed.

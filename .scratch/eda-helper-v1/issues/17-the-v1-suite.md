# The v1 suite of tests, transforms and models

Type: grilling
Status: resolved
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

2026-12-03, the user (Q80): "2 GB at peak, assume operating near 1 GB." All else
as proposed (Q79-Q87); Q79 is recorded on ticket 21.

## Answer

Settled with the user, 2026-12-03 (Q80-Q87), with the defaults accepted earlier. Every method
fits in about 1 GB in use, 2 GB at peak.

- **Model roster** (Q80), four tiers:
  - always run per Target: the baseline; the explanatory GLM-family model (OLS, Logit,
    MNLogit, ordered, Poisson or negative binomial by Target type); HistGradientBoosting; a
    shallow readable tree; for a numeric Target, quantile regression at the median and the
    90th percentile;
  - proposed when the data calls for it: Gamma GLM or log-OLS (skewed positive Target),
    negative binomial (overdispersed counts), robust regression (outliers), elastic net (many
    Predictors), a size-capped random forest;
  - available when the Run file names it: naive Bayes, LDA and QDA, kNN or linear SVM on a
    stated sample;
  - out: kernel SVM, uncapped forests, hierarchical clustering on raw rows, deep learning.
  Adding a model is one function, one row in the suite's table and one Statistics guide
  entry (the seam is ticket 16's).
- **Tests** (Q81): the ticket-06 grid runs on every Target × Predictor pair, every test in
  the ledger; the Report ranks each Target's Predictors by effect size in business units,
  each expanding to its test, assumptions and CI; Benjamini–Hochberg across them.
- **Distributions** (Q82): normal, lognormal, gamma, Weibull, exponential (positive), beta
  (0 to 1), Poisson and negative binomial (counts), judged by Q–Q plot, AIC rank and the
  Anderson–Darling statistic as a size, on a stated seeded sample of at most 200,000 rows,
  before and after each transform. Box plots per level of each categorical Target or
  Segment column, with Brown–Forsythe for equal variances.
- **Comparing models** (Q83): every model scored on the Validation part with the Segment
  measures (median and 90th-percentile error, or AUC and calibration) and skill against the
  baseline; full and pruned both shown, never picked by p-value; the chosen models (best
  overall, best per Segment) scored once on the Confirmation part.
- **Pruning** (Q84): per collinear group, drop the highest-VIF Predictor in turn until every
  VIF is under 10 (5 flagged); the Decision may keep another member; never pooled into a
  principal component.
- **Combination Predictors** (Q85): written by the user in the Run file (ratio, product,
  difference, sum) and made in prepare with their Lineage; explore proposes none itself but
  reports the pairs the shallow tree splits on together as candidates.
- **Control charts** (Q86): I-MR, X̄-R and X̄-S over subgroups at the Period grain, p and np,
  c and u; built for every Target with a date, for a Predictor when named; in explore and
  periods; limits from the data in hand, rule 1 always; a point beyond its limits is
  "unusual against this process's own spread", never a defect.
- **Picking from the suite** (Q87): the Run file's `suite` section only adds by name; no
  default is ever skipped.

# Finding segments where models fail, honestly

Type: research
Status: resolved
Blocked by: -
Findings: branch `research/24-finding-segments-where-models-fail` (632d0cd), file `.scratch/eda-helper-v1/research/24-finding-segments-where-models-fail.md`

## Question

AFK. With numpy, pandas, scipy, statsmodels and scikit-learn only, at up to millions of rows
in 2 GB: how to find groups of Units (segments) where a model performs worse, and what to
fit per segment. Cover: naive segments from category × time groupings, with minimum sizes;
supervised segments (shallow trees on the Predictors, model-based recursive partitioning,
subgroup discovery); unsupervised segments (k-means, Gaussian mixtures on the Predictors,
after transforms); cluster-then-predict and mixtures of regressions; slicing residuals or
errors to find where a model fails (error analysis); performance metrics robust to skew
(median absolute error, error quantiles, quantile regression, pinball loss) versus means;
comparing performance between segments honestly (intervals per segment, small n, multiple
comparisons across segments, segments found and scored on the same data, held-out scoring);
and how to tell "the model is wrong here" from "something unmeasured acts here" (a gap every
model shares, residual structure, heteroscedasticity by segment). Recommend a v1 approach.
Cite primary papers and the libraries' docs.

## Answer

Resolved by research, 2026-12-03, against scikit-learn 1.9.1, statsmodels 0.15.0 and SciPy
1.18.0. Memory figures are arithmetic from array shapes, not measurements.

- **Honest scoring:** segments found and scored on the same rows look worse than they are. A
  time-ordered three-way split: fit models on earlier seasons, find segments on the next,
  confirm only the short-list on the latest (Athey & Imbens 2016; Kriegeskorte 2009).
- **Metrics that don't wash out:** per segment, median absolute error, 90th-percentile error,
  the share of rows missing by more than the overall 90th percentile (with an interval), the
  signed median residual for bias, and a skill score against the segment's own median. Mean
  scores never rank segments (Gneiting 2011).
- **Naive segments:** every category × time group shown with row, Unit and period counts. A
  90th percentile needs ~35 rows before an interval exists; SliceLine's minimum is max(32,
  n/100). Proposal: rank only groups with ≥ 100 held-out rows and ≥ 5 Units (a judgement
  call for ticket 25).
- **Supervised segments:** a shallow tree on the held-out errors plus an exhaustive scan of
  single columns and pairs in pandas (Nushi 2018, Slice Finder, SliceLine, Atzmueller 2015).
  statsmodels has no MOB; a numpy sketch is deferred to v1.x and wasn't checked against R.
- **Unsupervised clusters:** describe "Units like this" but don't find failures; testing
  differences on the clustering variables stays invalid even on new data (Gao, Bien & Witten
  2022). Mixtures of regressions aren't in the libraries and can't place a new Unit without
  its outcome: out of v1.
- **Many segments:** Benjamini–Hochberg across segments, intervals that resample whole
  locations or Units, and a winner's-curse caution on the worst-looking one (Efron 2011).
- **Model wrong, or something unmeasured:** a segment becomes a Lead only if every model type
  shares the gap, no column predicts the residual, the gap persists into a later period, and
  data-quality checks are clean. Error is irreducible only relative to the current Predictors
  (Hüllermeier & Waegeman 2021). Template wording: "Lead for qualitative research, not a
  finding".
- **Versions:** relies on scikit-learn ≥ 1.6 for HGB's categorical default; the SciPy version
  that added `quantile_test` and `false_discovery_control` needs checking.
- The findings end with 11 open questions for ticket 25.

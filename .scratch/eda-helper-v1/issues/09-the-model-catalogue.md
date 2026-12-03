# The catalogue of classic models buildable without business context

Type: research
Status: resolved
Blocked by: -
Findings: branch `research/09-the-model-catalogue` (76bed80), file `.scratch/eda-helper-v1/research/09-the-model-catalogue.md`

## Question

AFK. For tabular data with a continuous, binary, multi-class, ordinal or count Target: list the classic statistical and statistical-learning models available in statsmodels and scikit-learn at ticket 01's versions (OLS, WLS, robust regression, GLMs: logistic, multinomial, ordinal, Poisson, negative binomial, Gamma; regularized: ridge, lasso, elastic net; GAM-like splines; k-nearest neighbours; naive Bayes; LDA and QDA; decision trees, random forest, gradient boosting (HistGradientBoosting); SVM; and the naive baselines: mean, median, majority class). For each: the Target type, assumptions and their diagnostics, what it says for explanation (coefficients, CIs, effect sizes, partial dependence) versus prediction, memory cost and whether it can stream (`partial_fit`) at a million rows, and how categorical and ordinal Predictors enter it. Add the unsupervised methods Periods need (k-means, Gaussian mixtures, hierarchical clustering). Cite each library's docs.

## Answer

Resolved by research, 2026-12-03, against scikit-learn 1.9.1, statsmodels 0.15.0 and SciPy
1.18.0. Memory figures are arithmetic from documented array sizes, not measurements.

- **The split:** statsmodels gives coefficients, CIs and p-values; scikit-learn gives none
  (its own guide points to statsmodels) and supplies held-out scores, permutation importance
  and partial dependence.
- **Memory at a million rows:** kernel SVM (n² to n³), hierarchical clustering on raw rows
  (n² memory) and uncapped random forests are out. HistGradientBoosting is the cheapest strong
  predictor (one byte per binned cell). statsmodels has no streaming fit; only SGD linear
  models, naive Bayes, MiniBatchKMeans and Birch `partial_fit`. Fit inference models on a
  disclosed subsample when needed, and lead with effect sizes, since every p-value is tiny at n
  = 10⁶.
- **Proposed v1 shortlist** (baseline / explanation / prediction): continuous, mean or median
  / OLS with HC3 (robust regression as an outlier check) / HGB; binary, majority / Logit with
  rare levels pooled / HGB; multi-class, majority / MNLogit (≤ ~6 classes) / HGB; ordinal,
  majority / OrderedModel (experimental, no constant) / HGB; count, mean / Poisson, else
  negative binomial if overdispersed / HGB with Poisson loss.
- **Periods:** cluster time buckets, not rows: Ward with chain connectivity for contiguous
  Periods, GMM with BIC as a cross-check (agrees with ticket 12).
- **Deferred, with reasons in the findings:** ridge, lasso, elastic net, GAMs, Gamma GLM,
  random forest, SVM, kNN, naive Bayes, LDA and QDA, a single tree, SGD, and robust and
  quantile regressors.
- **Version traps:** HGB `categorical_features="from_dtype"` (1.4, default 1.6);
  `LogisticRegression(penalty=)` removed in 1.10; `TargetEncoder` 1.3+.
- **Gaps:** no Brant, IIA or overdispersion test ships in statsmodels.
- **For ticket 17:** the user asked for "as many models as you can create without business
  context". This lean shortlist is the research's proposal, not a decision: the deferred
  models are ticket 17's question (which ship in v1, which only as a Proposal, which stay
  out).

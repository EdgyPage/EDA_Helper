# Tabular data augmentation: what helps, and when

Type: research
Status: resolved
Release: 0.3
Blocked by: -
Findings: branch `research/22-tabular-augmentation`, file `.scratch/eda-helper-v0.2/research/22-tabular-data-augmentation.md`

## Question

Which data augmentation and selection techniques make tabular models better, for which models
and Targets, and at what cost to calibration and honesty? Survey: random over- and
under-sampling, SMOTE and its variants (Borderline, SMOTE-NC for mixed columns, ADASYN), class
and sample weights, noise injection and jitter, mixup for tables, Gaussian copula and other
synthetic-row generators, bagging, and feature selection (filter, wrapper, embedded, the Markov
blanket); for each, the evidence on when it helps a strong learner (gradient boosting, the GLMs)
against when it only helps a weak one, its effect on calibrated chances, the leakage traps (doing
it before the Split, or inside cross-validation folds wrongly), its cost at 1,000,000 rows by 40
columns, and whether the five libraries can do it (scikit-learn's `NearestNeighbors` for SMOTE,
say, since imbalanced-learn isn't one of them). Sources by the user's rule.

## Answer

Resolved 2026-12-04 by research (commit `96699d9` on `research/22-tabular-augmentation`; never
merged). A table per technique (helps when, hurts when, calibration, leakage trap, cost at size,
doable with the five, sources), then a recommendation for ticket 23:

- **Every plain fit:** chances at the real prevalence, calibration checked on Validation; a yes/no
  threshold chosen on Validation, not by resampling.
- **Tried by default, kept if better on Validation:** balanced class weights for a class Target
  whose smallest class is under about 20%, corrected afterwards by a prior shift on the logit
  scale; where the 200,000-row cap binds and a class is rare, a sample that keeps every rare-class
  row and weights the rest; the Markov blanket (IAMB) and embedded Predictor lists beside "full"
  and "pruned".
- **Only when named:** random oversampling, or SMOTE and SMOTE-NC for weak learners, built on
  scikit-learn's `NearestNeighbors`.
- **Out:** Borderline-SMOTE, ADASYN, noise injection, mixup, synthetic-row generators, and any
  augmentation for number, count or ordered Targets.

Guardrails it adds to Q27's: resampling is redone inside Unit-grouped folds, never before them;
coefficients come from the plain fit; calibration is repaired, then checked.

What surprised: balancing gives a strong learner nothing that tuning its threshold doesn't, and it
breaks calibration (comparative studies of 2022); SMOTE matches deep generators, but a tuned model
gains nothing from synthetic rows; duplicated rows leak into histogram gradient boosting's own
early-stopping holdout, which weights avoid. The overnight sweep (Q29) can still try the named and
out-by-default techniques where the Run file asks, with the guardrails holding.

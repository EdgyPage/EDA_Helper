# Comparing runs: the paired difference

Type: grilling
Status: resolved
Release: 0.3
Blocked by: 44, 20

## Question

When two runs of one Study share the Clean dataset version and the Split, how does 0.3 state
whether the newer run's model scores differently, beyond 0.2's side-by-side section (44)?
Settle the paired difference on the same Validation rows, scored with each run's saved models
(20), its Unit-resampled interval, the wording (a difference on these rows, with both runs having
chosen on Validation), and what is refused when the runs don't share the data or the Split.

## Answer

Resolved 2026-12-05 by grilling (round 5, `.scratch/eda-helper-v0.2/round-5.md`, Q23 and Q24): the user answered "all as you said", so every recommendation is the decision.

### Q23 - What is compared, and how

It runs only when both runs read the same Clean dataset version and the same Split (the same
part per row). Compared are each Target's best model in each run, plus every model present in
both runs under the same name and Predictor list.
- Both runs' saved models predict the same Validation rows.
- Each error measure's difference (newer less earlier) is measured on the same 2,000 Unit
  resamples, so the interval is paired.
- It is computed inside the Toolbox from the Clean dataset's columns, not through the public
  `predict`, which reads Raw data.
- The Confirmation part is never used, so choosing a run on it can't happen.

### Q24 - The wording, and when the runs don't share the data or the Split

"On these 200,000 Validation rows, the newer run's gradient boosting misses by 0.4 days less at
the median (0.2 to 0.6). Both runs chose their models on these rows, so each run's own score may
be slightly flattering; the difference is a description of these rows."

When the data or the Split differ, nothing is refused. The section shows 44's side-by-side and
one sentence on why no paired difference is possible ("the runs read clean-orders-3 and
clean-orders-4").

# Adversarial validation

Level: Black Belt
Kind: Method
Runs as: `drift.adversarial_validation_of`
Source checked: yes

## What it is

Adversarial validation asks a model to distinguish rows in one Split part from rows in
another. It predicts which part the row came from. For example, a model might
learn that delivery distances differ between Training and Validation.

## When the Toolbox runs or proposes it

The Toolbox compares Training with Validation and Training with Confirmation separately.
For each pair it takes a seeded sample of at most 200,000 rows from the two parts combined.
The comparison reads Predictor values and uses the part name as its outcome. The Run
summary can record the Confirmation Predictors read without opening Confirmation for a
Target check.

## What it assumes, and how the Toolbox checks

The diagnostic uses separate fit and score sets. It holds out about one fifth of the
sampled rows from each part for the score set, with at least one from each part. Both
sets need complete Predictor rows from both parts. Very few rows from one part can
leave that comparison unavailable while the other comparison still has a score. The
table gives the reason for the affected comparison. The diagnostic samples rows individually.

## Its effect size, and how to read it

The area under the receiver operating characteristic curve (AUC) describes how well the
model distinguishes the two parts on held-out rows. An AUC of 0.82 means that, for pairs of
rows with one from each part, the model ranks about 82% correctly, with a tie counting as
half. An AUC near 0.50 means the parts look alike to this model.

Above 0.70, the Toolbox shuffles each Predictor and measures the resulting drop in AUC.
If shuffling delivery distance lowers the AUC from 0.82 to 0.64 on the same rows, its
importance for that shuffle is 0.18. The table ranks up to five Predictors by their mean
drop across five shuffles. This shows how much the diagnostic model relies on each
Predictor. Some drops can be zero or negative. For importance, at most 20,000 held-out
rows are sampled, with both parts represented.

## What it can't tell you

A difference in Predictors alone gives no measure of how well the run's model predicts the
Target in another part. A high AUC also gives no explanation for the shift.

## Going further

The population stability index compares one Predictor at a time. Adversarial validation
can use several Predictors together, so it can pick up changes in their combinations.
If rows from the same shipment enter both diagnostic sets, the model can learn patterns
specific to that shipment. That can make the AUC higher than it would be on new shipments.

## Sources

- Qian, H., Wang, B., Ma, P., Peng, L., Gao, S., and Song, Y. (2021). Managing dataset shift
  by adversarial validation for credit scoring. arXiv:2112.10078, section 3.1, describes
  distinguishing sample sources and interpreting the classifier's AUC.

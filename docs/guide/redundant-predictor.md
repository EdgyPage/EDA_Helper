# Redundant Predictor

Level: Black Belt
Kind: Method
Runs as: `predictor_record.predictor_record_of`
Source checked: yes

## What it is

A Predictor that does relate to the Target, but that a chosen model does without because its list
already holds a near-copy. A temperature recorded in Celsius and again in Fahrenheit is the plain
case: once a model has one, the other tells it almost nothing new. The record of a Target's
Predictors marks such a Predictor redundant and names the near-copy, so you can tell "left out
beside a near-copy" from "left out, and no relation was found".

## When the Toolbox runs or proposes it

`predictor_record.predictor_record_of` gives a class to each Predictor that a chosen model's list
leaves out. It calls one redundant when both of these hold on the Training rows:

- It shows a relation to the Target on its own, by the test grid or by mutual information, at an
  adjusted p-value of 0.05 or less.
- A Predictor in the chosen list is associated with it at 0.8 or more, or at -0.8 or less.

So a near-copy that didn't show a relation to the Target on its own isn't called redundant.

There is no Decision to make, and nothing is dropped by it. VIF pruning, which can propose
dropping a Predictor, is a separate step (see "Pruning Predictors by VIF").

## What it assumes, and how the Toolbox checks

- **The measure must suit the two Predictors.** Two numbers are compared by Pearson r. For a pair
  with a category the Toolbox uses the measure it uses elsewhere for those types, such as the
  correlation ratio (see "The correlation ratio, eta") or Cramér's V (see "Cramér's V,
  bias-corrected"), and reads the category whole. The record names the measure.
- **0.8 is a line drawn by choice.** It is a Toolbox choice, not a law, so the record gives the
  value beside it. The same line is used for every measure.
- **The comparison must be possible.** Where it can't be made, the record says it was unavailable.
- **Predictors are compared one by one, never as a combination.** One near-copy is enough. A
  Predictor that is the sum of three others may match none of them closely. It is then uncertain.

## Its effect size, and how to read it

Read the association with the near-copy. For example, "the chosen list holds a near-copy of it,
temp_c: Pearson r = 0.97" means the two rise and fall together almost in step. A value near -1 is
as much a copy: one falls as the other rises. Its relation to the Target is given apart from
this, with that relation's own evidence.

## What it can't tell you

- That the Predictor doesn't matter. It relates to the Target much as its near-copy does, and which
  of the two a model kept can turn on small differences in the rows.
- Which of the two to act on or measure. Choose the one that is easier to control or cheaper to
  record.
- That nothing would be gained by using both. Near-copies can still help a model together, and
  only a comparison on the Validation rows shows whether they do.
- Why the two move together.

## Going further

A correlation r between two numbers means that a straight line through one accounts for r squared
of the other's variance: 0.64 at 0.8, and 0.94 at 0.97. So at the 0.8 line about a third of the
second Predictor's variance is still its own, and it may hold something the first doesn't. The
correlation ratio's square is a share of variance too, so its 0.8 reads much the same way. Cramér's
V isn't one, so its 0.8 says only that the two categories go together closely.

A redundant Predictor isn't an irrelevant one. An irrelevant one has no relation to the Target,
alone or beside others; a redundant one could be useful if its near-copy were missing. The record
doesn't test that.

## Sources

- Wikipedia, "Feature selection", en.wikipedia.org/wiki/Feature_selection: that redundant and
  irrelevant are two different ideas, since a relevant Predictor may be redundant beside another
  it is strongly correlated with.
- Guyon, I., & Elisseeff, A. (2003). An Introduction to Variable and Feature Selection. Journal of
  Machine Learning Research, 3, 1157-1182. Sections 3.1 and 3.2, on when Predictors that look
  redundant still help each other, and section 7.1: with redundant Predictors, small changes in
  the rows can lead to different lists that predict equally well. The 0.8 line and the two tests
  are Toolbox choices.
- Wikipedia, "Coefficient of determination", en.wikipedia.org/wiki/Coefficient_of_determination:
  r squared as the share of the variance a straight line accounts for.

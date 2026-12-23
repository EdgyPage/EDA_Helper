# Target gate

Level: Black Belt
Kind: Method
Runs as: `target_gate.target_gate_of`
Source checked: yes

## What it is

A quick check, made before a search for models, of whether the Predictors show any sign of
predicting a Target. Two simple models are fitted on the Training rows and scored on the Validation
rows beside the baseline, which predicts without any Predictor. The first is a linear fit. The
second, the nearest-neighbour fit, reads the 25 Training rows most similar in their Predictors. It
predicts their mean Target, or for a Target of classes the share of each class among them. A shuffle
test then asks whether the better of the two beats the baseline by more than it does when the
Training Target is shuffled. If it doesn't, the search stops for that Target.

## When the Toolbox runs or proposes it

The explore Workflow makes it in its models step, before each Target's search. It reads the
Training and Validation rows, never the Confirmation rows. The Target stays in the record with its
scores and p whether or not the search goes ahead. After a stop, the Target still gets its plain
fits and any model `suite.pin` names.

To search without the check, set `rounds` to `off` in the Run file's `suite`. That skips it for
every Target in the run. The check isn't made where `suite.search` is `off` or every model is
pinned, as there is then no search to stop. A time-to-event Target has no search, so no check.

## What it assumes, and how the Toolbox checks

That with no relation, every shuffle of the Training Target is as likely as the real order. Rows
of one Unit tend to resemble each other, so where the rows have a Unit key whole Units are
shuffled, each taking the Target of a Unit with as many rows. Rows that depend on their
neighbours in time break this assumption, and the check doesn't test for that.

The check can't run in five cases: there is no Predictor, there are fewer than 25 Training rows,
there are no Validation rows, every Training row has the same Target value, or the Units that match
in size allow fewer than 20 different shuffles. It then says which case it met, and the search goes
ahead without it.

## Its effect size, and how to read it

Read three Validation scores side by side: the baseline's, the linear fit's and the
nearest-neighbour fit's. Lower is better. A number Target is scored by the median absolute error,
in the Target's own unit: half of the Validation rows are missed by no more than this. A Target of
classes is scored by the Brier score, the squared distance between the predicted chances and what
happened, summed over the classes, then the mean over the rows. It is 0 for a perfect prediction.

The gain is the baseline's score less the better model's. It is measured again on 99 shuffles.
p = (1 + shuffles that did at least as well) / 100, so the smallest p is 0.01. The search goes
ahead where p is at most 0.05.

For example, say the median absolute error is 4.1 for the baseline, 4.0 for the linear fit and 4.2
for the nearest-neighbour fit, and 30 of 99 shuffles did at least as well. Then p = 0.31. A gain
of 0.1 is ordinary for shuffled rows, so the search stops. If instead no shuffle had done as well,
p would be 0.01 and the search would go ahead.

## What it can't tell you

That a Target is unrelated to its Predictors. The check can miss a weak relation, above all on few
rows, and it can miss one that neither simple model can use.

It can also stop a strong relation that repeats in the same way in every Unit, as in a balanced
design where each Unit is measured under the same settings. Whole Units are shuffled, and swapping
Units that look alike changes little, so the shuffles do about as well as the real rows. The sign
is a simple model's score far below the baseline's beside a large p. Search without the check then.

A stop means these two models did not show clear evidence on these rows. It doesn't rule out every
model. When you have a reason to expect a relation, collect more rows or search without the check.

A Target that passes may still have no useful model. With no relation at all, about 1 Target in 20
passes by chance.

## Going further

Two models are used because each sees what the other can miss. A linear fit finds a steady rise or
fall. It is blind to a pure interaction, where a Predictor raises the Target at one level of
another Predictor and lowers it at the other level. The nearest-neighbour fit can find that
pattern, but it weakens as Predictors that don't matter are added, since they blur which rows are
similar. The better of the two is taken in every shuffle too, so having two tries earns the real
rows no advantage, as long as the rows, or their Units, can be swapped. Rows that follow their
neighbours in time can't be swapped this way, so p isn't valid for them.

Each model is fitted once. A shuffle changes only the Training Target, so the solved linear fit
and the list of nearest rows are used again for each one. Every Predictor column is first put on
the same scale (its mean taken away, then divided by its standard deviation), so no Predictor
counts for more because of its unit. For a Target of classes the linear fit has one line for each
class, with its predicted chances held between 0 and 1.

The Brier score here adds up every class, as Brier first defined it. For a yes/no Target it is
twice the more common form, which scores the chance of a yes alone.

## Sources

- scikit-learn User Guide, "Permutation test score",
  scikit-learn.org/stable/modules/cross_validation.html: shuffling the Target to test a model's
  score, and that a high p can mean either no dependency or a model that couldn't use it.
- Phipson, B., & Smyth, G. K. (2010). Permutation p-values should never be zero: calculating exact
  p-values when permutations are randomly drawn. Statistical Applications in Genetics and Molecular
  Biology, 9(1). Freely readable at arxiv.org/abs/1603.05766. The (b + 1) / (m + 1) form of the
  p-value.
- Wikipedia, "Brier score", en.wikipedia.org/wiki/Brier_score: Brier's original definition over
  several classes, twice the common form for two ("Original definition by Brier").

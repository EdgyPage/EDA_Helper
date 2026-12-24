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
Training Target is shuffled. If it doesn't, the search stops for that Target, unless a plain fit
(below) is shown to beat the baseline on these rows.

Where the rows have a Unit key (each customer is a Unit, say), the Target is shuffled in two ways:
whole Units are swapped, then the rows are shuffled inside each Unit. The check fails only if
neither way shows evidence.

A plain fit can overrule a failed check. Plain fits are the models explore fits before any search,
at their usual settings. Where one is shown to beat the baseline on the Validation rows, the search
goes ahead. "Shown" means that the whole paired interval of its gain over the baseline is above 0.
"Paired" means that both are scored on the same rows. Where several plain fits are compared, the
interval has a higher level than the run's ("Its effect size, and how to read it" says why).

## When the Toolbox runs or proposes it

The explore Workflow makes it in its models step, before each Target's search. It reads the
Training and Validation rows, never the Confirmation rows. The Target stays in the record with its
scores and p whether or not the search goes ahead. After a stop, the Target still gets its plain
fits and any model `suite.pin` names.

It reads at most 25,000 Training rows and 50,000 Validation rows, the rows the search's own first
round reads. Beyond that it takes a random sample, keeping each Unit's rows together, and says how
many rows it read. A Unit too large for the sample is left out, and the Report says how many were.
The check on a sample makes the same assumptions as on every row (see the next part), but a very
weak relation is easier to miss. The plain fits don't use this sample: each reads as many Training
rows as its own settings allow, and is scored on every Validation row.

To search without the check, set `rounds` to `off` in the Run file's `suite`. That skips it for
every Target in the run. The check isn't made where `suite.search` is `off` or every model is
pinned, as there is then no search to stop. A time-to-event Target has no search, so no check.

## What it assumes, and how the Toolbox checks

That with no relation, every shuffle of the Training Target is as likely as the real order. Rows
of one Unit tend to resemble each other, so with a Unit key no row's value is
moved to another Unit on its own:

- **Whole Units swapped.** Each Unit takes the Target values of a Unit with as many rows, in their
  order. This asks whether the relation shows between Units.
- **Rows shuffled inside each Unit.** Every Unit keeps its own Target values. This asks whether the
  relation shows within Units. It is made only where the first shows no evidence or can't run.

With one row in each Unit there is nothing inside to shuffle, so only the first is made.

Rows that follow each other in time break this assumption, and the check doesn't test for that. A
slow drift can make a Target look related to any Predictor that also drifts, so a Target with no
relation passes more often. If your rows are in time order, read a pass with care: it can be the
drift alone. Look at the Target and the Predictors over time. Where both drift, check whether the
relation also shows within one Period, such as a month. Setting `rounds` to `off` only leaves out the
check. It doesn't answer the drift.

One of the two shuffles may not be able to run. Whole Units can't be swapped where the Units that
match in size allow fewer than 20 different shuffles. The rows inside Units can't be shuffled where
every row of a Unit has the same Target value, or where the Units allow fewer than 20 different
shuffles. The other shuffle then decides alone, and the Report says so.

The check can't run at all in five cases: there is no Predictor, there are fewer than 25 Training
rows, there are no Validation rows, every Training row has the same Target value, or neither
shuffle can run. It then says which case it met, and the search goes ahead without it.

## Its effect size, and how to read it

Read three Validation scores side by side: the baseline's, the linear fit's and the
nearest-neighbour fit's. Lower is better. A number Target is scored by the median absolute error,
in the Target's own unit: half of the Validation rows are missed by no more than this. A Target of
classes is scored by the Brier score, the squared distance between the predicted chances and what
happened, summed over the classes, then the mean over the rows. It is 0 for a perfect prediction.

The gain is the baseline's score less the better model's. It is measured again on 99 shuffles.
p = (1 + shuffles that did at least as well) / 100, so the smallest p is 0.01. The search goes
ahead where p is at most 0.05. With a Unit key each kind of shuffle has its own 99 shuffles and its
own p, and the search goes ahead where either p is at most 0.05.

For example, say the median absolute error is 4.1 for the baseline, 4.0 for the linear fit and 4.2
for the nearest-neighbour fit, so the gain is 0.1. If 30 of 99 shuffles did at least as well, then p
= 0.31. Shuffles of these rows often gain 0.1 or more by chance, so these two models show no clear
evidence. If no plain fit is shown to beat the baseline either, the search stops. If instead no
shuffle had done as well, p would be 0.01 and the search would go ahead.

Now say the rows come from 12 machines, each run at the same 20 settings, so each machine is a Unit.
The baseline scores 4.1 and the nearest-neighbour fit 1.2, a gain of 2.9. Swapping whole Units gives
each value to a row with the same settings, so the relation is still there after the swap: 40 of 99
swaps did at least as well, and p = 0.41. Shuffling the rows inside each Unit gives the values to
rows with other settings, which breaks the relation: no shuffle did as well, and p = 0.01. Within a
machine, the settings help predict the Target, so the search goes ahead.

Where a plain fit overrules the check, read its gain over the baseline and the interval beside it.
The gain is in the score the search ranks models by: the median absolute error for a number, the AUC
for a yes/no Target, and the log loss for a Target of more classes. That isn't the Brier score the
two simple models are read by, so don't compare the two gains for a Target of classes. The interval
has a higher level than the run's, because each plain fit compared is one more chance to pass by
luck. With 3 of them in a run at 95%, each has a 98.3% interval: the 5% is shared among the 3.

## What it can't tell you

That a Target is unrelated to its Predictors. The check can miss a weak relation, above all on few
rows, and it can miss one that neither simple model can use. A plain fit that overrules the check
makes up for some of these misses, but not all. A stop can still be wrong, above all where only a
pair of Predictors together moves the Target and the rows are few.

A stop means that these two models did not show clear evidence on these rows, and that no plain fit
was shown to beat the baseline. It doesn't rule out every model. When you have a reason to expect a
relation, collect more rows or search without the check.

A Target that passes may still have no useful model. With no relation at all, about 1 Target in 20
passes by chance. With a Unit key two shuffles can each have a try, so up to about 1 Target in 10
passes, and more often where a Unit's rows follow each other in time. The plain fits can add to
this. On 630 made-up Targets with no relation, no shared Units and 400 Training rows, the two simple
models let 29 through (4.6%), and the plain fits 3 more (32 in all, 5.1%, 95% interval 3.6% to
7.1%). How much they add where rows share Units wasn't measured. The check leans this way on
purpose: a wrong pass spends time on a search and shows you models of a Target with no relation, but
a wrong stop hides a real relation.

## Going further

Two models are used because each sees what the other can miss. A linear fit finds a steady rise or
fall. It is blind to a pure interaction, where a Predictor raises the Target at one level of another
Predictor and lowers it at the other level. The nearest-neighbour fit can find that pattern, but it
weakens as Predictors that don't matter are added, since they blur which rows are similar. With many
such Predictors a pure interaction can defeat both models. A plain fit such as boosting can still
find it, which is why a plain fit can overrule the check. The better of the two models is taken
again in every shuffle, so having two models gives the real rows no advantage, as long as the rows,
or their Units, can be swapped. Having two kinds of shuffle does give them an advantage, since each
kind has its own p and either can pass. That is why the rate of chance passes is higher with a Unit
key. Rows that follow their neighbours in time can't be swapped this way, so p isn't valid for them.

Each of the two models is fitted once, and comparing the plain fits adds no fit. A shuffle changes
only the Training Target, so the solved linear fit and the list of nearest rows are used again for
each one. Every Predictor column is first put on the same scale (its mean taken away, then divided
by its standard deviation), so no Predictor counts for more because of its unit. For a Target of
classes the linear fit has one line for each class, with its predicted chances held between 0 and 1.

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

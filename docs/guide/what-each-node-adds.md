# What each Node adds in turn

Level: Green Belt
Kind: Method
Runs as: `steps_explore_node_gains._node_gains_of`
Source checked: yes

## What it is

A way to see how much better the prediction gets as each stage of a process is added. A Node here
is one dataset, such as the mixing records, the baking records or the orders. The Toolbox fits the
same model on the first Node's columns, then on the first two Nodes' columns, and so on, and scores
each fit on the same Validation rows. A Node's gain is how much better the score gets when its
columns join those of the Nodes before it.

## When the Toolbox runs or proposes it

explore runs it for each number, yes/no or category Target whose Predictors are in several Clean
datasets, after its model is chosen. It needs no Decision and chooses nothing. The last fit is the
chosen model itself, so the added fits are at most one fewer than the Nodes, and the Run plan counts
them. A Node that the chosen model reads no column of isn't a step, and the Report names it.

Three kinds of Target get no such table: a time to event, one whose chosen model is the baseline,
which reads no Predictor, and one with a single Unit in its Validation part, which leaves nothing to
resample. A time to event has none because a gain needs both fits scored on the same resamples, and
this version doesn't yet compare two fits that way by Harrell's C, its models' score.

A Causal graph sets the order if it has a Node for every dataset the chosen model reads. Where the
Run file names several such graphs, the first one sets it. With no such graph, it is the order in
which the Nodes' values were known: those that never change, then those known the longest before the
row's cutoff, then the Target's own dataset. The Report then gives the times that set it, such as 48
hours before the outcome for the bakes and 6 for the mixes, each a median over the Training rows.
Where the graph draws no order between two datasets, time orders them too. A column made from
several Nodes, such as an interaction, joins with the last of them.

## What it assumes, and how the Toolbox checks

- **The same rows at every step.** Every fit reads the same Training rows and is scored on the same
  Validation rows, so only the columns differ.
- **Settings that suit each step.** Every step uses the chosen model's settings, which were chosen
  with every Node's columns. A model tuned for the first Nodes alone might score better there, so
  an early Node may be worth more than shown. The settings can hide a later Node's gain too: a tree
  of one split reads one column, so a Node added after that column may change no prediction. The
  Report says so where every prediction is the same as the step before's.
- **An order that makes sense.** The Report says what set the order. Check that it is how your
  process runs, or draw the graph and name it in the Run file.

## Its effect size, and how to read it

A gain is in the units of the score: the median miss for a number Target, the AUC for a yes/no
Target and the log loss for a Target of several classes. Above 0 is always better. Its interval is
paired: both fits are scored on the same resamples of Units, so it is for the difference itself. For
example, the bakes alone miss an order's value by a median of $7.10. Adding the mixes gives a gain
of $0.05 (95% interval -$0.10 to $0.20, n = 300 Validation rows): the median miss falls by $0.05, to
$7.05. The interval holds 0, so the mixes are not shown to add to the prediction. Adding the orders'
own columns gives a gain of $1.90 ($1.20 to $2.60), so the median miss falls to $5.15. The orders are
shown to add to the prediction on these Validation rows, which also chose the model.

## What it can't tell you

- **What a Node is worth on its own.** A gain depends on the Node's place in the order. Where two
  Nodes tell the same thing, the first may get the gain, and the second may then seem to add little.
- **What a change would do.** It says how well the columns predict, not that changing anything at
  the Node would change the Target. That is a question for an effects run or an experiment.
- **That a Node is useless.** Not shown to add means these rows don't show a gain. The gains inside
  the interval fit these rows, and a 95% interval can still miss the true gain.
- **How the model will do on new rows.** The model was chosen on these Validation rows. Read its
  score on the Confirmation part for that.

## Sources

- Wikipedia, "Bootstrapping (statistics)",
  en.wikipedia.org/wiki/Bootstrapping_(statistics): the percentile interval from resamples, and
  resampling whole groups where rows within a group are related, here the rows of a Unit.
- Berg-Kirkpatrick, T., Burkett, D., & Klein, D. (2012), a paper on testing whether one language
  model scores better than another, EMNLP, 995-1005, aclanthology.org/D12-1091.pdf. Section 2.2:
  the paired bootstrap, which compares two models' scores on the same resamples of the same test
  rows, after Efron and Tibshirani (1993).

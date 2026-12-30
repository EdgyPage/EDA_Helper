# Successive halving

Level: Green Belt
Kind: Method
Runs as: `halving.run_halving`
Source checked: yes

## What it is

Successive halving starts by comparing many model settings on a small Training
sample. It gives candidates with lower Validation loss more Training rows in
later rounds. A candidate is one model with its choices from the earlier
search stages and one set of model settings.

## When the Toolbox runs or proposes it

The guided search compares model settings after choosing how to prepare the Predictors and fit each
group of models. Every eligible model starts with its default settings, but the approximate kernel
SVM can start with fewer kernel columns (see the memory limit below). The Budget's minutes are read
as a count of fits, 60 for 20 minutes, the same on every computer, and each setting is counted in
fits of its model at its defaults (see "The search budget"). The search draws additional
settings from each model's recommended ranges as the first round's allowance covers them. With the
same seed and unchanged planning choices and data, it repeats the draws. A positive range that spans
tenfold or more gives equal attention to equal factors, such as 0.1 to 1 and 1 to 10. Other ranges
give equal attention to equal steps. Pinned models skip this comparison.

Three rounds offer up to 25,000, 75,000 and 200,000 Training rows. Each round keeps the preceding
Training sample and may repeat it if more rows cannot fit. Where a round repeats both its Training
and Validation rows, it reads the earlier score again and makes no fit. The first two rounds use the
same sample of up to 50,000 Validation rows. The last uses all Validation rows. These fits are not
saved, so a run stopped during the rounds starts them again. If a planned fit exceeds the remaining
allowance, the Toolbox names it in a warning and continues.

The approximate kernel SVM has a memory limit here. The search tries only settings whose fit is
estimated to need at most 1 GB of memory, and the Report says how many kernel columns that allows.
Its plain fit has no such limit. Where your computer is short of memory, lower the model's `rows` or
`components` in `suite.settings`, which the plain fit reads too. To keep the model out of the
search, pin it with no choices in `suite.pin`: `"pin": {"approximate_kernel_svm": {}}`.

## What it assumes, and how the Toolbox checks

The early samples should represent the Training and Validation parts. When
several rows belong to one Unit, such as several events for one order, the
sample takes the Unit's rows in that part together. This can leave a sample
short of its row limit. Suppose every available Unit has more than 25,000
Training rows. The Toolbox warns and holds all candidates until a round has
eligible rows in both parts. A larger Unit can join the Training sample when
it fits under a later round's limit. A Unit with more than 200,000 Training rows
stays out of every round's Training sample. All candidates in a round use
the same rows.

## Its effect size, and how to read it

A usable fit gives a Validation loss and an interval for that loss. For example,
if a model predicts delivery time, the median absolute miss might be 2 minutes,
with an interval of 1.8 to 2.4 minutes. The measure is median absolute error,
and those minutes measure prediction error in the Target's units. Lower loss
means better predictions by the chosen measure. The lowest losses in a round
advance. One third of the scored candidates advance, rounded up. Exact ties
follow the order the candidates entered the round. For example, nine scored
candidates send three to the second round and one to the last. Each scored result
shows the score and interval from its last usable round. Check the round numbers
before comparing results. A fit that gives no usable score and interval gets a
warning with its settings, round and stated cost. Find candidates that never
score in the warnings. If a later round has no usable score, the last usable
score stands unless the fit was refused for missing chances. That refusal
removes the candidate and its earlier score from consideration.

## What it can't tell you

A setting may work better with more Training rows and score poorly on the
first sample. Compare scores within a round, where candidates used the same
rows. Choosing among candidates can flatter the winner's Validation score.
Use the separate Confirmation part to judge its performance on new rows.

## Sources

- Li, L., Jamieson, K., DeSalvo, G., Rostamizadeh, A., & Talwalkar, A. (2018).
  Hyperband: A Novel Bandit-Based Approach to Hyperparameter Optimization.
  Journal of Machine Learning Research, 18(185), 1–52.
  jmlr.org/papers/v18/16-558.html. Section 3.1 describes successive halving.

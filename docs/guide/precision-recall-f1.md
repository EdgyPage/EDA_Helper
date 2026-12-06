# Precision, recall and F1

Level: Green Belt
Kind: Method
Runs as: `suite_models.class_statistics_of`
Source checked: yes

## What it is

Three shares for one class of a Target, each row called its most likely class (see the entry
on the confusion matrix). Precision is the share of rows called that class that really are
it: of the orders called late, how many were late. Recall is the share of rows of that class
the model called it: of the late orders, how many it called late. F1 is the harmonic mean of
the two, 2 × precision × recall / (precision + recall), high only when both are.

A model can buy one with the other: calling more orders late finds more of the late ones
(recall rises) and raises more false alarms (precision falls).

## When the Toolbox runs or proposes it

explore gives them for every model on the Validation part and for the chosen models on the
Confirmation part: for a yes/no Target, of the class yes; for a Target of several classes, of
each class, on that class's row of the scores.

## What it assumes, and how the Toolbox checks

That the most likely class is the call that matters (a chance of 0.5 or more is yes). Each has an
interval at the run's confidence level, made by resampling whole Units, from the same resamples as
the model's other measures, and each row is weighted by the Split's stratum weight
(`split_stratum_weight`). Where no row is called the class, precision has nothing to count and is
left empty (NaN), as is F1 when neither share can be counted; the baseline, which calls every row
the commonest class, often leaves the rarer classes' precision empty. The interval is left empty the
same way when some resample calls no row the class, though the estimate is given: a class called
rarely can have a precision with no interval.

## Its effect size, and how to read it

Shares from 0 to 1: "of orders logit calls late, 0.64 were late (95% interval 0.60 to 0.68),
and it calls 0.58 of the late orders late (0.54 to 0.62)". Read precision as how far a call can
be trusted and recall as how much is found; which matters more depends on what a missed late
order costs against a false alarm.

## What it can't tell you

Anything about the rows not of the class: recall of late says nothing about on-time orders
called late, which the confusion matrix shows. F1 weighs precision and recall the same, which
a business rarely does.

## Sources

- Wikipedia, "Precision and recall", en.wikipedia.org/wiki/Precision_and_recall: introduction
  and section "Definition", precision as true positives over every row called positive, and
  recall as true positives over every row that is positive.
- Wikipedia, "F-score", en.wikipedia.org/wiki/F-score: section "Definition", F1 as the harmonic
  mean of precision and recall, 2PR / (P + R).

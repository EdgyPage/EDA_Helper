# Prediction sets

Level: Green Belt
Kind: Method
Runs as: `conformal.calibrate_sets`
Source checked: yes

## What it is

A prediction set lists the classes whose estimated chances for a row meet a cutoff. At 90%
coverage, about nine in ten new rows should have their actual class in their own set.
A set can hold one class, several classes, every class, or no classes.

## When the Toolbox runs or proposes it

For a class Target, the Toolbox reads what chance the fitted model gave the actual class
of each Validation row. Those chances determine a cutoff for the coverage share in
`suite.coverage`, which defaults to 0.9. For each new row, the `prediction_set` includes
every class with a chance at or above the cutoff.

## What it assumes, and how the Toolbox checks

The coverage target applies when the model's chances for actual classes behave alike on
Validation and new rows. On Confirmation, the Toolbox checks what share of actual
classes the sets include. A Unit can hold related rows, such as several packages in one
shipment. The Toolbox resamples those rows together and uses an exact binomial interval
when each row is its own Unit. See Conformal prediction intervals for how the Toolbox
reports coverage when the data give too little evidence for an uncertainty interval.

## Its effect size, and how to read it

Suppose the calibrated cutoff is 25% and the model gives one shipment a 55% chance of
arriving on time, 25% of arriving late, and 20% of arriving early. Its set holds on time
and late. The size of a set tells you how many outcomes it leaves open.

## What it can't tell you

The coverage share applies across new rows. A single shipment's set may still miss its
actual class. A set with several classes leaves the choice of what to do to the analyst.

## Going further

For Mondrian calibration, each value of a Grouping column, called a level, gets its own
cutoff if it has at least 500 Validation rows. A smaller or unseen level uses the pooled
cutoff calculated from all usable Validation rows together, and the Toolbox records why.
With several Grouping columns, the Toolbox uses the lowest applicable cutoff to keep
every class included by any of those cutoffs.

## Sources

- Angelopoulos, A. N., and Bates, S. (2023). Conformal Prediction: A Gentle Introduction.
  Foundations and Trends in Machine Learning, 16(4), 494–591, arxiv.org/abs/2107.07511.
  Sections 1.1 and 4.1 describe calibrating prediction sets and checking coverage by group.

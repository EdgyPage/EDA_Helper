# A kernel SVM (out of the suite)

Level: Black Belt
Kind: Method
Runs as: `suite_models: kernel_svm`
Source checked: no

## What it is

A support vector machine that bends its boundary between classes, or its line through a number
Target, by measuring how alike every two rows are (a kernel). It can follow curved shapes a
straight boundary misses.

## When the Toolbox runs or proposes it

Never: it is out of the suite. Naming it in the Run file's suite is refused, with what to run
instead. Its fit compares every row with every other, so its time and memory grow with the square
of the rows or faster: at a million rows that is far past the work computer's memory. Gradient
boosting, which always runs, follows bent shapes in memory that grows with the rows, not their
square, and the linear SVM runs when named.

## What it assumes, and how the Toolbox checks

Nothing is checked, since it never runs. Were it run, it would need each Predictor scaled to the
same spread and a kernel and its width chosen by hand or by folds.

## Its effect size, and how to read it

None: it has no coefficients, and the suite gives it no scores.

## What it can't tell you

Anything in this Toolbox. Its chances, where other software gives them, come from an extra fit on
folds and can disagree with its own class calls.

## Going further

The kernel trick lets the SVM work as if the rows were mapped into many more columns, through the
table of every two rows' likeness: n rows make n² entries, a million million at a million rows, 8
TB at 8 bytes each, which its solver works through piece by piece in time between n² and n³.

## Sources

- Wikipedia, "Support vector machine": kernels and their cost.
- scikit-learn's documentation, "Support Vector Machines": the fit's time growing between the
  square and the cube of the rows.

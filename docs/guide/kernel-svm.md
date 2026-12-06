# A kernel SVM (out of the suite)

Level: Black Belt
Kind: Method
Runs as: `suite_models: kernel_svm`
Source checked: yes

## What it is

A support vector machine that bends its boundary between classes, or its line through a number
Target, by measuring how alike every two rows are (a kernel). It can follow curved shapes a
straight boundary misses.

## When the Toolbox runs or proposes it

Never: it is out of the suite. Naming it in the Run file's suite is refused, with what to run
instead. Its fit compares every row with every other, so its time grows with the square of the rows
or faster, and the table of those comparisons at a million rows is far past the 1 GB (2 GB at peak)
the Toolbox is built to stay within, so the fit could only work through it a piece at a time. The
approximate kernel SVM (`"add": ["approximate_kernel_svm"]`) runs when named in its place: it bends
its boundary or line the same way, comparing each row with a few hundred rows picked at random
rather than with every other, in memory that grows with the rows, not their square. Gradient
boosting, which always runs, also follows bent shapes.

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
TB at 8 bytes each. scikit-learn's solver holds a part of it in a cache (200 MB by default) and
works out the rest as it goes, in time between n² and n³ times the columns. The approximate
kernel SVM's entry shows how a few hundred rows picked at random stand in for the full table.

## Sources

- Wikipedia, "Support vector machine", en.wikipedia.org/wiki/Support_vector_machine: sections
  "Nonlinear kernels" and "Kernel trick", a kernel k(xᵢ, xⱼ) for every two rows standing for a
  map into many more columns; section "Issues", its chances are not calibrated.
- scikit-learn's user guide, "Support Vector Machines" (section 1.4),
  scikit-learn.org/stable/modules/svm.html: "Complexity" (1.4.4), the solver's time between
  n_features × n² and n_features × n³; "Tips on Practical Use" (1.4.5), scaling the columns,
  the 200 MB kernel cache, and C and the kernel's width chosen by a grid search on folds; and
  (1.4.1.2) its chances from an extra five-fold fit, which may disagree with its class calls.

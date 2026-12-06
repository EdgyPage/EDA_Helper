# The approximate kernel SVM

Level: Beyond
Kind: Method
Runs as: `suite_models: approximate_kernel_svm`
Source checked: no

## What it is

A support vector machine that bends its boundary between classes, or its line through a number
Target, as a kernel SVM does, at a cost that grows with the rows, not with their square. Rather than
comparing every row with every other, it compares each row with a few hundred rows picked at random,
and turns how alike a row is to each of them into that many new columns. A straight boundary or line
drawn in those columns is a bent one in the Predictors.

## When the Toolbox runs or proposes it

explore runs it only when the Run file's suite names it (`"add": ["approximate_kernel_svm"]`), for a
Target of any type, beside the always-run models, never in place of one. It keeps its own stated,
seeded sample of at most 50,000 Training rows, since its new columns are held for every row it
reads; the Report states that sample's size, how many rows it was drawn from, and its seed. Each
design column is scaled to the same spread, then 300 new columns are made from 300 rows picked from
that sample, scaled as well, and fed to the linear SVM for a yes/no, category or ordered-category
Target, its chances calibrated on three folds as that model's are, or to the linear SVR for a
number. Its settings are `components` 300 (from 100 to 1,000), the new columns; `rows` 50,000 (from
10,000 to 200,000), the most Training rows it reads; and `gamma` "scale", how fast likeness falls
with distance, set from the data as 1 over the product of the number of design columns and their
variance, which comes to about 1 over the number of design columns since each is scaled. Its new
columns take the rows times the columns times 8 bytes: 120 MB at the defaults.

The Run file's `suite.settings` may change them under `"approximate_kernel_svm"`. More
`components` follow finer bends, at memory and time that grow with them, and fewer give a coarser
kernel; more `rows` give the new columns more to learn from, at memory that grows with the rows
times the columns, and fewer save memory but loosen the fit; a larger `gamma` makes likeness fall
faster with distance and follows the Training rows more closely, and a smaller one gives a
smoother fit. A value outside its range runs as written, with a warning, and the Run plan warns
when the new columns would pass 600 MB or 1 GB.

## What it assumes, and how the Toolbox checks

- That nearness on the scaled Predictors means likeness on the Target, as kNN's does. A category is
  one 0/1 column for each level after the first.
- That a few hundred rows picked at random stand in for all of them. More `components` follow finer
  bends, at more memory and time.
- Every class with rows in the sample, or the model isn't fitted, and a warning proposes merging the
  class with one like it; the run goes on.
- A fit that stops before it settles gives scikit-learn's warning, shown with the model.

## Its effect size, and how to read it

No coefficients with intervals: its new columns stand for no one Predictor. Read its Validation
scores beside gradient boosting's, which also bends, and the straight-line models': AUC, calibration
and skill against the baseline for classes; the mean absolute error, the root mean squared error and
skill against the baseline for a number; each with its interval at the run's confidence level. A
score above the linear SVM's or the linear SVR's says the bends help.

## What it can't tell you

Which Predictor matters, how much it moves the Target, or what would happen were one changed.
Nor what the exact kernel SVM would give: its columns approximate that model's likeness, from a
sample.

## Going further

The RBF kernel scores two rows' likeness as exp(−gamma × their squared distance). With n rows
read and k rows picked (the `components`), Nyström's method works out the k × k table of the
picked rows' likenesses and its inverse square root, and maps each row's likeness to those k rows
through it, so the new columns' products approximate the full n × n table of likenesses. It takes
time n × k × the design columns, plus k³ for the table, and memory (3 + K) × n × k numbers,
where K is the Target's classes (1 for a number): the k columns, the linear SVM's own copy of
them at two numbers a cell, and the working copies the fit makes, about one per class. The exact
kernel SVM holds or works through the n × n table (see that entry). The linear SVM or SVR then
fits a straight boundary or line in the k columns.

## Sources

- Wikipedia, "Low-rank matrix approximations", en.wikipedia.org/wiki/Low-rank_matrix_approximations:
  section "Nyström approximation", approximating the kernel table from a sample of its columns.
- scikit-learn's API reference, "sklearn.kernel_approximation.Nystroem",
  scikit-learn.org/stable/modules/generated/sklearn.kernel_approximation.Nystroem.html: the RBF
  kernel, n_components sampled rows, and the map through the inverse square root of their
  table.
- scikit-learn's user guide, "Kernel Approximation" (section 6.7),
  scikit-learn.org/stable/modules/kernel_approximation.html: "Nystroem Method for Kernel
  Approximation", feeding the mapped columns to a linear model, in place of a kernel SVM, for
  large data.
- scikit-learn's API reference, "sklearn.svm.SVC",
  scikit-learn.org/stable/modules/generated/sklearn.svm.SVC.html: gamma "scale", 1 over the
  product of the number of columns and their variance.

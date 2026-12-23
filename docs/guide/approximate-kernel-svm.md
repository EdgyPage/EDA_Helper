# The approximate kernel SVM

Level: Beyond
Kind: Method
Runs as: `suite_models: approximate_kernel_svm`
Source checked: yes

## What it is

A support vector machine that bends its boundary between classes, or its line through a number
Target, as a kernel SVM does, at a cost that grows with the rows, not with their square. Rather than
comparing every row with every other, it compares each row with a few hundred rows picked at random,
and turns how alike a row is to each of them into that many new columns. A straight boundary or line
drawn in those columns is a bent one in the Predictors.

## When the Toolbox runs or proposes it

explore runs it only when the Run file's suite names it (`"add": ["approximate_kernel_svm"]`), for a
Target of any type, beside the always-run models. By default it samples up to 50,000 Training
rows. If class balancing adds rows, the model includes them before applying its `rows`
setting. Above that limit it draws a random sample without replacement.
Each design column is scaled to the same spread. The model makes one kernel column per row
picked from the sample, then scales these columns too. By default it asks for 300 columns.
At 50,000 rows and 300 columns they take 120 MB, at 8 bytes per value.

For a yes/no, category or ordered-category Target, the linear SVM uses the new columns.
To turn its distances into chances, it splits the sample into three parts, called folds.
It fits on two parts and calibrates on the third, taking each part in turn. With too few
rows per column the solver can take many iterations to converge. The Toolbox limits the
columns to a quarter of the rows in the smallest of these fits, rounded down. The limit
is at least 100. The search draws only up to the limit.

The sample the model actually fits determines this limit. For example, 1,200 rows
give 800 rows per fit and a limit of 200 columns. Suppose 1,080 say no and 120 say yes.
Random oversampling brings both classes to 1,080 rows. With all 2,160 rows, each fit
uses 1,440 rows and the limit rises to 360 columns. If you set `rows` to 803, the
model samples 803 of the 2,160 rows. The smallest fit uses 535 rows and the limit
falls to 133 columns.

The Model card shows the real Training row count, the sample size that set the limit,
the seed, how many columns the fit used, why it used fewer than requested and how many
iterations the solver took in each fold. For a number or count, the linear SVR uses
the columns without this limit. For any Target, the model can make only one column
per sampled row.

These are the model's defaults and ranges.

- `components` 300 (100 to 1,000) sets how many kernel columns the model requests.
- `rows` 50,000 (10,000 to 200,000) limits the number of Training rows the model reads.
- `gamma` "scale" controls how fast likeness falls with distance. The default is 1 over
  the product of the number of design columns and their variance. This comes to about
  1 over the number of design columns since each is scaled.

The Run file's `suite.settings` may change them under `"approximate_kernel_svm"`. More
`components` follow finer bends, at memory and time that grow with them, and fewer give a coarser
kernel; more `rows` give the new columns more to learn from, at memory that grows with the rows
times the columns, and fewer save memory but loosen the fit; a larger `gamma` makes likeness fall
faster with distance and follows the Training rows more closely, and a smaller one gives a
smoother fit. A value outside its range gives a warning. The same column limit applies to
settings in the Run file. The Run plan warns when the new columns would pass 600 MB or 1 GB.

The guided search leaves out settings whose fit it estimates would need more than 1 GB of memory,
so it may not try the most `rows` with the most `components`. The plain fit, the one made at the
settings above or those in `suite.settings`, has no such limit. Where memory is short, lower `rows`
or `components` in `suite.settings`. To keep the model out of the search as well, pin it with no
choices of its own: `"pin": {"approximate_kernel_svm": {}}` under `suite` (`suite.pin`). It is then
fitted once, at those settings.

## What it assumes, and how the Toolbox checks

- That nearness on the scaled Predictors means likeness on the Target, as kNN's does. A category is
  one 0/1 column for each level after the first.
- That a few hundred rows picked at random stand in for all of them. More `components` follow finer
  bends, at more memory and time.
- Every class with rows in the sample, or the model isn't fitted, and a warning proposes merging the
  class with one like it; the run goes on.
- A fit stops when it converges, which means more passes over the rows would barely change it.
  The Model card calls these passes iterations. A fit that reaches the limit of 1,000,000 passes
  first gives scikit-learn's warning, shown with the model, and its Model card says it stopped
  without converging.
  For classes, the card names each calibration fold whose fit stopped there.

## Its effect size, and how to read it

No coefficients with intervals: its new columns stand for no one Predictor. Read its Validation
scores beside gradient boosting's, which also bends, and the straight-line models': AUC, calibration
and skill against the baseline for classes; the mean absolute error, the root mean squared error and
skill against the baseline for a number; each with its interval at the run's confidence level. A
lower error is better, and so are a higher AUC and a higher skill. Calibration is better the closer
the predicted chances are to the shares that turn out so. A better score than the linear SVM's or
the linear SVR's is a reason to look for bends. It doesn't show that bends are why: the two models
also differ in other ways, and where their intervals overlap the gap may be chance.

## What it can't tell you

Which Predictor matters, how much it moves the Target, or what would happen were one changed.
Nor what the exact kernel SVM would give: its columns approximate that model's likeness, from a
sample.

## Going further

The RBF kernel scores two rows' likeness as exp(−gamma × their squared distance). With n rows
read and k rows picked (the columns actually used), Nyström's method works out the k × k table of the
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
- scikit-learn's user guide, "Kernel Approximation",
  scikit-learn.org/stable/modules/kernel_approximation.html: "Nystroem Method for Kernel
  Approximation", feeding the mapped columns to a linear model, in place of a kernel SVM, for
  large data.
- scikit-learn's API reference, "sklearn.svm.SVC",
  scikit-learn.org/stable/modules/generated/sklearn.svm.SVC.html: gamma "scale", 1 over the
  product of the number of columns and their variance.

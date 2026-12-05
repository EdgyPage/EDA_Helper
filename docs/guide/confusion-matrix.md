# The confusion matrix

Level: Green Belt
Kind: Method
Runs as: `suite_models.confusion_matrix_of`, `suite_models.predicted_classes_of`
Source checked: yes

## What it is

A table of a model's right and wrong calls for a Target of classes, such as yes/no or
priority low, medium or high. Each line of the table is one actual class, and each column
one predicted class: the cell where the line "yes" meets the column "no" counts the rows of
data that were yes and that the model called no. Beside the counts, each cell is given as a
share of its line, so the shares in a line sum to 1, and the share on the diagonal, the class
called as itself, is that class's recall (see the entry on precision, recall and F1).

A model gives each row a chance of each class, not a class. The Toolbox calls each row its
most likely class: for a yes/no Target, yes where the chance of a yes is 0.5 or more, and no
otherwise. Setting that cutoff instead from what each kind of miss costs, such as calling yes
at a chance of 0.2 when a missed yes costs five times a false alarm, isn't done yet: that
comes in a later version of the Toolbox.

## When the Toolbox runs or proposes it

explore makes one for every model of a yes/no Target or a Target of several classes, on the
Validation part, and again for the chosen models on the Confirmation part. The Report shows
the Validation part's matrices collapsed under the scores, and the Confirmation part's open.

## What it assumes, and how the Toolbox checks

That the most likely class is the call that matters. Where a missed yes costs far more than a
false alarm, the matrix at 0.5 understates how useful a model is, and its chances (read
through its AUC and calibration curve) say more. The counts are rows as they are: where the
Split drew a small stratum beyond its share (`split_stratum_weight`), the scores are weighted
to the mix of all the data and the matrix is not, so a recall in the scores can differ a
little from the matrix's share.

## Its effect size, and how to read it

Counts of rows and shares of each actual class: "Of 820 late orders, logit called 590 late
(0.72) and 230 on time (0.28)". Read each line on its own: a model can call one class well and
another poorly, which a single score hides.

## What it can't tell you

How sure the model was: a row called yes at a chance of 0.51 and one at 0.99 count the same.
Nor which cutoff between yes and no is best for the business; that needs the cost of each kind
of miss.

## Sources

- Wikipedia, "Confusion matrix", en.wikipedia.org/wiki/Confusion_matrix: lead, rows for actual
  classes and columns for predicted ones, or the other way round, both conventions in use; and
  section "Confusion matrices with more than two categories", the matrix is not limited to two
  classes.
- scikit-learn's API reference, "sklearn.metrics.confusion_matrix",
  scikit-learn.org/stable/modules/generated/sklearn.metrics.confusion_matrix.html: entry i, j
  counts the rows known to be in class i and predicted in class j, and its `normalize="true"`
  gives each line's shares, as the Toolbox's shares are.

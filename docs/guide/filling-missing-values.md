# Filling missing values

Level: Green Belt
Kind: Method
Runs as: `missing_data.fitted_fill`, `missing_data.fitted_search_fill`
Source checked: yes

## What it is

A way to keep the rows a model would otherwise leave out because a Predictor is missing. A
model can only read a row that has a value in every Predictor it reads. A fill gives each
missing value one: for a number Predictor, the mean, the median or the mode (the most common
value) of the Predictor's values on the Training part; for a category Predictor, missing as its
own level, "(missing)", read like any other level. Where that level holds few Training rows
it is pooled into "Other", as any rare level is; where the Training part misses none of the
category, its missing rows in the other parts are still left out. For each number Predictor
filled on Training, the model reads a missing indicator, a column named for the Predictor,
such as `price_was_missing`: 1 on the rows where the value was filled, 0 where it was measured.
The indicator lets the model learn that the filled rows differ, rather than treating the filled
value as if it had been measured. Each indicator, and each category's "(missing)" level, is one
more term in a model's Predictor list, and the model checks count it.

## When the Toolbox runs or proposes it

explore's models step fills values for the models alone; the Clean dataset keeps its missing
values as measured, and the test grid, effect sizes, distributions and collinearity read only
the values measured. By default, every category Predictor's missing values are read as their
own level. Name a manual fixed fill for a number Predictor in the Run file's `columns.fills`
("mean", "median" or "mode"; "missing_level" for a category). A row missing a number Predictor
that isn't filled is left out of every model, and counted.

Where the rows left out would come to more than 10% of the Training rows a model would read if
no Predictor were missing (those holding the Target, holding the Unit key where there is one,
and not left out by the Split), explore proposes the median fill, each with its indicator, for
the number Predictors that cost the rows, ranked by how many Training rows each one costs. It
proposes the median as a long tail doesn't pull it as it pulls the mean. A number Predictor's
fill is used only once a Decision accepts the Proposal, or the Run file names it; to fill with
the mean or the mode instead, answer the Proposal with each column's fill, such as
`{"price": "mean"}`. A change to the fills runs explore again from the models step.

When explore uses the guided Search for fills, it can try dropping incomplete rows, filling
number Predictors with the Training mean, median or mode, or giving category Predictors
their own "(missing)" level.
Each filled number Predictor has a missing indicator where it varies on the Training rows a
model reads; a category's missing rows take its "(missing)" level instead.
For number Predictors complete on those Training rows, a selected numeric fill can still
supply a value on later rows. The model fits no indicator for that Predictor because it never
varies on the Training rows the model reads. Those later filled rows count toward coverage.

The Search keeps a fill only when its Validation loss is lower than the loss from dropping
rows. Both losses use the same rows with a measured Target and a prediction from each fit.
The comparison reports how many additional rows the fill could score. Ties favor dropping
rows. The Run file's `suite.budget` gives the guided Search an allowance of work. The Search
can also try iterative imputation when that allowance covers its stated cost and the
Training data supports the fit.

## What it assumes, and how the Toolbox checks

That the fill is worked out without looking at the rows the models are scored on. The Toolbox
works out each fill on the Training part only, after the Split. A fixed fill applies the same
Training value to every missing entry. Iterative imputation can estimate a different value
for each row using its other Predictor values and the fit from Training.

That the filled rows may differ from the rest. The missing indicator lets each model see which
rows were filled, so a gap between them shows in the indicator's own coefficient rather than
being hidden in the Predictor's. An indicator is read only where it varies on the Training rows
a model is fitted on. With no filled row among them, or only filled ones, it would hold the
same value on every row and tell the model nothing. All 0, it has nothing to fit; all 1, a
linear model or a logit couldn't tell it apart from the model's own constant term. That
happens when the Training part never misses the Predictor, or misses it only on rows another
Predictor's missing value leaves out. The fill
still applies without the indicator, and the Report warns, naming each indicator left out.

A fill that doesn't suit its column is refused, naming the column: a mean, median or mode for a
category, or its own level for a number.

## Its effect size, and how to read it

A fill has no effect size of its own; it changes how many rows the models read and says so.
Every n a model's score states counts the rows holding a filled value: "n = 196,400 rows (8,210
with a filled value)": 8,210 of the 196,400 rows hold a value a fill gave, a number's fill or a
category's "(missing)" level, and that value is never counted as measured. Each filled
Predictor's Lineage says what filled it and on how many rows. When the Predictor has an
indicator, the Lineage names it too. For example, the Training median 12.4 filled 34,100
missing prices, and `price_was_missing` marks those rows.

## What it can't tell you

What the missing values would have been. A filled value is a stand-in: the median makes the
filled Predictor's spread look narrower than it is, as a mean or a mode fill does too, so read
its coefficient with that in mind. Nor does a fill say why the values are missing; the
Statistics guide's "Missingness and the Target" measures whether the rows missing a Predictor
differ in the Target.

## Sources

- Little, R. J. A., & Rubin, D. B. (2019). Statistical Analysis with Missing Data (3rd ed.).
  Wiley. Chapter 4: single imputation, including replacing missing values with the mean.
- scikit-learn's user guide, "Imputation of missing values", scikit-learn.org/stable/modules/impute.html.
  The simple imputer can use a mean, median, most frequent value or constant. A missing indicator
  keeps track of which values were filled.
- Hastie, T., Tibshirani, R., & Friedman, J. (2009). The Elements of Statistical Learning
  (2nd ed.). Springer. Section 9.6: missing values in prediction models, filling them, and a
  category's missing values read as a level of their own.

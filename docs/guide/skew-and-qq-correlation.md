# Skew and the Q–Q correlation

Level: Green Belt
Kind: Method
Runs as: `suite_transforms.power_transform_table`
Source checked: yes

## What it is

Two measures of a number column's shape, which together say whether a power transform would draw in
its tail. The **skew** measures how lopsided the values are: 0 for a symmetric spread, above 0
for a long tail to the right (a few very large values, as revenue often has), below 0 for one to
the left. The **Q–Q correlation** is the correlation of the column's normal Q–Q plot, its sorted
values against where a bell curve would put them: 1 when the plot is a straight line, lower the
more it bends.

## When the Toolbox runs or proposes it

prepare's transform step measures both for every number Predictor, reading that Predictor alone,
never a Target, and shows them in one table, before and after the power transform that would
straighten the column most. The transform would help when the skew is beyond ±1 and its λ changes
something and raises the Q–Q correlation; the table gives the reason either way.

prepare proposes no transform (it did before version 0.7). A linear model asks for errors that are
close to normal, not for Predictors that are: a skewed Predictor can fit well as it is, and a
symmetric one can still have a curved effect. What decides is how well a model then predicts, which
prepare can't see, since it never reads a Target. explore tries each skewed column as it is and
transformed, and keeps the transform only where a model predicts better with it (see "Guided
search").

To add a transform yourself, before prepare's transform step or after it, write a Decision for it in
`run.json`, then run `run.go()`. For the log of `revenue`, add this under `decisions`, with your own
reason and date:

- `"transform:revenue": {"answer": "change", "reason": "Read it on a log scale.", "date":
  "2026-12-30", "new_value": 0, "made_in_bulk": false, "stale": false}`

`new_value` is λ: 0 for the log, 0.5 for the square root, -1 for the reciprocal. `answer` is
"change" because you give the λ yourself. `made_in_bulk` and `stale` are marks the Toolbox keeps on
each Decision: leave both `false`. `run.decide` can't add this Decision, since it answers only a
Proposal prepare has already made.

prepare then makes `revenue_log` beside `revenue`, which stays. A column with a zero or a negative
takes Yeo–Johnson at that λ instead (see "Box–Cox" and "Yeo–Johnson"). There, λ 0 is log(value + 1)
for the values at or above zero, whose results swing with the column's units. A Run file from before
0.7 that accepted a transform still makes it.

## What it assumes, and how the Toolbox checks

Nothing: both are descriptions, not tests. The Toolbox uses them rather than a normality test's
p-value on purpose. With hundreds of thousands of rows, a normality test calls almost every
column not normal, however slight the departure, so its p-value says more about the number of
rows than about the shape. The size of the skew and the straightness of the plot don't grow
with the rows. Both are worked out on a seeded sample of at most 200,000 values, stated with
its seed.

## Its effect size, and how to read it

Both are sizes. "revenue's skew is 2.31 and its Q–Q correlation 0.912" says a long right tail;
after the log, "skew 0.05, Q–Q correlation 0.998" says nearly symmetric and nearly a straight
line. A skew beyond ±1 is a common rule of thumb for a highly skewed spread; between 0.5 and 1
is moderately skewed, and the Toolbox leaves it be.

## What it can't tell you

Whether a model needs the transform: a Predictor's shape matters to a straight-line model only
through leverage and curvature, which explore's models and plots show. Nor whether the values
are right: a skew can come from a data error as easily as from the business.

## Going further

The skew here is the adjusted Fisher–Pearson coefficient, the third moment about the mean
divided by the cube of the standard deviation (both dividing by n), times sqrt(n (n - 1)) /
(n - 2) to correct for the sample's size (SciPy's `skew` with `bias=False`). The Q–Q
correlation is the probability plot correlation coefficient (the plot's positions are
Filliben's), which can be compared with a table of critical values as a test of normality;
the Toolbox reads it as a size, not a test.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, section 1.3.5.11, "Measures of Skewness and
  Kurtosis", www.itl.nist.gov/div898/handbook/eda/section3/eda35b.htm: the skew g1 and its
  adjusted form G1, with the factor sqrt(N (N - 1)) / (N - 2).
- NIST/SEMATECH e-Handbook of Statistical Methods, section 1.3.3.21, "Normal Probability Plot",
  www.itl.nist.gov/div898/handbook/eda/section3/normprpl.htm, and section 1.3.3.23,
  "Probability Plot Correlation Coefficient Plot",
  www.itl.nist.gov/div898/handbook/eda/section3/ppccplot.htm: the plot, its straightness, and
  its correlation as a measure of fit and, against critical values, a test.
- Oracle's documentation, "Skewness",
  docs.oracle.com/cd/E36352_01/epm.1112/cb_statistical/ch02s02s03s01.html: a skew above 1 or
  below -1 as highly skewed, and between 0.5 and 1 either way as moderately skewed.
- SciPy, `scipy.stats.skew`, docs.scipy.org/doc/scipy/reference/generated/scipy.stats.skew.html,
  and `scipy.stats.probplot`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.probplot.html, which the Toolbox
  calls: G1 with `bias=False`, and the plot's correlation r with `fit=True`.

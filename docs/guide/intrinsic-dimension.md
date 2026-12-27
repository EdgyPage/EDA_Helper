# Intrinsic dimension (TwoNN)

Level: Beyond
Kind: Method
Runs as: `reduction.fit_neighbour_space`
Source checked: yes

## What it is

About how many separate directions the rows really spread in, however many columns describe them.
Ten sensors that all follow one oven's temperature are ten columns, but the rows spread in about
one direction, so their intrinsic dimension is about 1. The Toolbox estimates it with TwoNN (two
nearest neighbours), which reads only how far each row is from its nearest and its second-nearest
row.

## When the Toolbox runs or proposes it

The explore Workflow measures it each time it fits k-nearest neighbours (kNN), on the Training rows
that model keeps, or a seeded sample of 5,000 of them where there are more. Where class balancing
adds rows to the fit, the model keeps those too, so they are measured with them. The Model card
gives the number.

kNN reads one column for each number Predictor and one for each level of a category after the first,
all scaled to the same spread: its scaled design. Where that has more than 15 columns, the guided
search also tries kNN on a few principal components in place of the columns, and the intrinsic
dimension rounded up is the most it keeps. The Toolbox chose 15 as a cut-off, since reducing a design
of few columns made kNN worse on some of the data it was tried on. It isn't a point where kNN starts
to fail.

## What it assumes, and how the Toolbox checks

That the rows are spread about evenly around each row, as far as its second-nearest row. Repeated
rows are counted once, and a row whose two nearest rows are equally far is left out, since it gives
no ratio to read. Where no row gives one, the card shows no intrinsic dimension. With many true
directions the estimate reads low: in the Toolbox's own trials, 40 independent columns read as
about 25 to 28, on 500 rows and on 5,000 alike. The
search may then keep too few components and lose something kNN needs. It uses the components only
where they are shown better on the Validation rows, and the plain fit always reads every column.

## Its effect size, and how to read it

The number itself, in directions. For example, an intrinsic dimension of 2.9 on 33 columns says the
rows spread in about three directions. That counts directions and measures no share of the
variation, so it doesn't say how much of it three components hold. A number close to the count of
columns says the rows spread in about as many directions as there are columns.

## What it can't tell you

Whether those directions predict the Target, which plays no part in it. It also doesn't say which
columns matter, and a high number doesn't rule kNN out: the Validation scores decide.

## Going further

For each row, TwoNN takes the distance to the second-nearest row over the distance to the nearest.
In many dimensions the two are nearly equal, so the ratio is close to 1; in few, it is often much
larger. The estimate is the number of rows over the sum of the logs of those ratios, the value
under which the ratios seen are most likely (maximum likelihood). The paper that
introduced TwoNN fits a line to the ratios instead and leaves out the largest tenth, so its
figure can differ a little, most where some rows lie far from the rest.

## Sources

- Facco, E., d'Errico, M., Rodriguez, A. and Laio, A. (2017), "Estimating the intrinsic dimension
  of datasets by a minimal neighborhood information", Scientific Reports 7:12140,
  doi:10.1038/s41598-017-11873-y. Freely readable at arxiv.org/abs/1803.06992. The ratio of the two
  nearest distances, its link to the intrinsic dimension, the need for evenly spread rows only as far as the
  second-nearest, and the line fit without the largest tenth.
- Denti, F., Doimo, D., Laio, A. and Mira, A. (2021), "Distributional Results for Model-Based
  Intrinsic Dimension Estimators", arxiv.org/abs/2104.13832. The maximum likelihood estimate from
  the sum of the logs. It takes one from the number of rows, which changes little on many rows.

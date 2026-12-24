# kNN: k nearest neighbours

Level: Black Belt
Kind: Method
Runs as: `suite_models: knn`
Source checked: yes

## What it is

A model that keeps rows and, for a new row, finds the 25 kept rows nearest to it on the
Predictors: it predicts their mean Target, or each class's share among them. It learns no formula,
so it follows any shape the data has, and explains none of it.

## When the Toolbox runs or proposes it

explore runs it only when the Run file's suite names it (`"add": ["knn"]`), for a Target of any
type, beside the always-run models, never in place of one. It keeps its own stated, seeded sample
of at most 20,000 Training rows, since every prediction searches all the rows it keeps; the Report
states that sample's size, how many rows it was drawn from, and its seed.

On each Target, the guided search compares kNN's Predictor lists by kNN's own Validation scores. kNN
reads one column for each number Predictor and one 0/1 column for each level of a category after the
first, all scaled to the same spread: its scaled design. Where that has more than 15 columns, one of
the lists is the reduced list: every Predictor, read through a few principal components in place of
the columns. The Toolbox chose 15 as a cut-off, since reducing a design of few columns made kNN
worse on some of the data it was tried on. The reduced list keeps as many components as the rows'
intrinsic dimension rounded up, or as hold 90% of the variance if that is fewer. kNN keeps every
column unless another list is shown better on the same Validation rows. The plain fit always reads
every column. The Model card says which it read, with the intrinsic dimension and the relative
contrast. Neither number rules the model out.

Before the search tries kNN's settings, it checks that the nearest rows say anything about the
Target: do they predict the Validation rows better than on at least 95 of 99 shuffles of the
Training Target? Where they don't, kNN is left out for that Target, with no rank, and its Model card
says why. With a Unit key it is left out only where two kinds of shuffle both find nothing, as the
Target gate does (see "Target gate" and "The shuffle test"). Being left out doesn't show that kNN
can't work: the check can miss a weak relation. A Target with no relation can also pass by chance.
For a yes/no Target the check reads the Brier score, which judges the predicted chances themselves,
where the leaderboard's AUC judges only the order they put the rows in.

To rank kNN anyway, pin it in the Run file: `"pin": {"knn": {}}` under `suite`. A pinned kNN skips
the search, so you give up the search's choices for it: it is fitted with the plain fit's settings
and Predictor list unless the pin names others. `rounds` set to `off` skips the check for every
Target.

Its settings, which the Run file's `suite.settings` may change under `"knn"`, are `neighbours` 25
(from 5 to 200), the rows each prediction reads: more smooth each prediction over a wider crowd
and miss local detail, and fewer follow the nearest few rows, noise among them; and `rows` 20,000
(from 5,000 to 100,000), the most Training rows it keeps: more give each row nearer neighbours,
but every prediction searches them all, at memory and time that grow with them. A value outside
its range runs as written, with a warning, and the Run plan warns when the rows it keeps would
pass 600 MB or 1 GB.

## What it assumes, and how the Toolbox checks

- That nearness on the Predictors means likeness on the Target. Each design column is scaled to
  the same spread first, so no Predictor counts more for its units. A category is one 0/1 column
  for each level after the first, so its levels are not all equally far apart: the first level
  differs from any other in one column, two other levels differ in two, and scaling stretches a
  rare level's column most.
- Few Predictors: with many, every row is far from every other, and the nearest rows are hardly
  nearer than the rest. The Model card's relative contrast measures this. Gradient boosting,
  which always runs, measures no distances.
- Rows independent of each other; the scores' intervals resample whole Units.

## Its effect size, and how to read it

No coefficients. Read its Validation scores beside the other models': median and 90th-percentile
miss, or AUC and calibration, and skill against the baseline, each with its interval at the run's
confidence level.

## What it can't tell you

How a Predictor moves the Target: it has no coefficients. Anything about rows unlike those it
kept.

## Going further

Distances are Euclidean on the scaled design. Finding the nearest rows reads every kept row for
each prediction unless a search tree can prune them, which scikit-learn tries only for 15
design columns or fewer; the Toolbox lets scikit-learn hold at most 64 MB of distances at once,
in place of its 1 GB default.

## Sources

- Wikipedia, "K-nearest neighbors algorithm",
  en.wikipedia.org/wiki/K-nearest_neighbors_algorithm: lead and "k-NN regression", the mean of
  the k nearest rows or a vote among them; "Parameter selection", scaling the columns first;
  "Dimension reduction", with many columns every row is almost equally far from every other.
- scikit-learn's user guide, "Nearest Neighbors" (section 1.6),
  scikit-learn.org/stable/modules/neighbors.html: the regressor's mean of the neighbours'
  values, and the brute-force search chosen over a tree above 15 columns.
- scikit-learn's API reference, "sklearn.neighbors.KNeighborsRegressor",
  scikit-learn.org/stable/modules/generated/sklearn.neighbors.KNeighborsRegressor.html: uniform
  weights and Euclidean distance by default.
- scikit-learn's API reference, "sklearn.config_context",
  scikit-learn.org/stable/modules/generated/sklearn.config_context.html: `working_memory`, the
  MiB of temporary arrays, 1,024 by default.

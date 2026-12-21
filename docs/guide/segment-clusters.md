# Groups of rows alike in their Predictors (k-means clustering)

Level: Beyond
Kind: Method
Runs as: `segments.cluster_segments_of`
Source checked: yes

## What it is

A way to sort the Validation part's rows into a few groups whose number Predictors are alike,
with no Target and no model's misses involved: "rows like these". Each group is a Segment,
named by its number and its Predictors' medians, such as "group 2 of rows alike (staff about 9,
distance about 80)". The Toolbox finds 5 groups by k-means: it places 5 centres among the rows,
puts each row with its nearest centre, moves each centre to the middle of its rows, and repeats
until they settle. It groups rows, so one Unit's rows, such as one customer's orders, can fall
in different groups.

## When the Toolbox runs or proposes it

Explore groups the rows by their number Predictors. For each group the Report shows
how far the top five models on the Validation Leaderboard miss, or all ranked models
if fewer than five. Each class has its own ranking.

The group describes rows with similar Predictors. It gets no rank or p-value.
You can read each model's errors for the group in its Segment table. The table
of best models gives the group the same model as its overall row because the
Toolbox does not pick a separate winner for an unranked group.

## What it assumes, and how the Toolbox checks

That distance between rows means something across Predictors measured in different units.
Each Predictor is first centred on its median and divided by its interquartile range (the
spread of its middle half), so a skewed one's long tail doesn't decide the groups. A row
missing any of the Predictors is left out of every group, and the Report counts it. The groups
are found on a seeded sample of at most 100,000 rows, which the Report states with its seed,
and then every complete row is placed with its nearest centre. A category column can't be
sorted this way, and the Toolbox refuses one; it makes naive Segments instead when the Run
file names it a Grouping column.

## Its effect size, and how to read it

There is none of its own: a group is read by the measures in the guide's entry on how far the
models miss in each Segment, as a description. "Group 2 of rows alike (staff about 9, distance
about 80), 1,200 Validation rows from 30 Units: the chosen model's median error is 12 minutes (95%
interval 10 to 15) against 4 overall." That says this model misses more for rows like these; it
isn't a ranked finding.

## What it can't tell you

That the groups differ in their Predictors. They were made to differ in them, so a test of
those differences tends to find them, even on new data (Gao, Bien and Witten 2022). Nor are
they the "true" groups of the data: another number of groups, or other Predictors, gives other
groups. And they can't say where models miss: that is the tree on the errors and the
scan's job.

## Going further

k-means makes the summed squared distances from each row to its centre as small as it can find,
from a seeded start; scikit-learn's MiniBatchKMeans updates the centres from batches of rows,
which takes less work than reading every row each time, and it runs from the best of 3 starting
placements. A model's misses in each group could be tested in the ordinary way, since the
misses played no part in making the groups, while the Predictors that made them could not; the
Toolbox still keeps the groups as description and gives them no p-value.

## Sources

- Wikipedia, "k-means clustering", en.wikipedia.org/wiki/K-means_clustering: the method, its
  steps, what it makes as small as it can, and that the result depends on the start.
- scikit-learn's user guide, "Clustering", scikit-learn.org/stable/modules/clustering.html, its
  sections on K-means and Mini Batch K-Means: the version the Toolbox runs, updating the centres
  from batches of rows.
- scikit-learn's documentation, "MiniBatchKMeans",
  scikit-learn.org/stable/modules/generated/sklearn.cluster.MiniBatchKMeans.html: `n_init`, the
  starting placements tried, the best of them run.
- Gao, L. L., Bien, J., and Witten, D. (2022). Selective inference for hierarchical clustering.
  Freely readable at arxiv.org/abs/2012.02936. Testing the differences between groups a
  clustering made gives far too many false alarms, even when other data are used to make the
  groups and to test them (shown there for hierarchical clustering).

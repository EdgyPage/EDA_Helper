# Location clusters, the groups of places where rows gather

Level: Black Belt
Kind: Method
Runs as: `locations.fit_location_clusters`
Source checked: yes

## What it is

Location clusters gather a location's places into a few groups, each around a centre, so the
places in a group are near one another. Each row gets the number of the group its place is
nearest. The number is a category, not a measure. It answers: do rows in one cluster of
places differ from rows in another?

## When the Toolbox runs or proposes it

Only when named: the Run file's `location_clusters` setting, kept where
`columns.features.holidays` is, gives a location's name and how many clusters to look for,
such as `{"store": 8}`. Explore finds them on the Training part's places alone, then places
every row, in every part, in its nearest cluster.

## What it assumes, and how the Toolbox checks

That the places fall in groups. It looks for at most 20 clusters, and at most as many as there
are distinct places, cutting the count you name to fit without a warning. Each place is put
on a sphere before the clusters are found (k-means on the points of a unit sphere), so places
either side of the date line are near. K-means starts from random centres; the Toolbox seeds
it, so a run finds the same clusters again. It starts four times and keeps the tightest result,
since one start can settle on a poor grouping.

## Its effect size, and how to read it

A model reads the cluster as any other category: each cluster's coefficient, or its share of
the importance, says how far that cluster's rows sit from the rest, such as "rows in cluster 3
wait 0.4 days longer than those in cluster 0".

## What it can't tell you

Why a cluster differs, or whether the groups are real: k-means always returns as many
clusters as asked for, even where the places are spread evenly. A cluster's number carries no
order, and it may change when Training's rows change.

## Going further

K-means is a simple clustering, and favours round groups. Clustering by density finds groups of any shape and
leaves lone places out, at more cost; the grid cell needs no fit at all.

## Sources

- scikit-learn's user guide, "Clustering", its parts on K-means and DBSCAN, at the oldest and the
  newest version the Toolbox supports, scikit-learn.org/1.5/modules/clustering.html and
  scikit-learn.org/1.9/modules/clustering.html. K-means as Lloyd's algorithm, that you name the
  number of clusters, that it can settle on a poor grouping and so is started several times, that it
  favours round groups, and that clustering by density finds any shape and leaves lone places out.
- scikit-learn's documentation of `KMeans`,
  scikit-learn.org/1.5/modules/generated/sklearn.cluster.KMeans.html. The starts and the seed the
  Toolbox sets.

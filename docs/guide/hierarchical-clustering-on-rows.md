# Hierarchical clustering on rows (out of the suite)

Level: Black Belt
Kind: Method
Runs as: `suite_models: hierarchical_clustering`
Source checked: yes

## What it is

A method that groups rows by joining the two closest rows or groups, again and again, until one
group is left, and draws the joins as a tree. Cutting the tree at some height gives groups of
alike rows.

## When the Toolbox runs or proposes it

Never on rows: it is out of the suite. Naming it in the Run file's suite is refused, with what to
run instead. It needs the distance between every two rows, n(n − 1)/2 of them: at a million rows
about 4 TB, far past the 1 GB (2 GB at peak) the Toolbox is built to stay within. The Toolbox
finds groups of rows another way: Segments come from where the models miss (see the Segments
entries), and the periods Workflow cross-checks its Periods by joining neighbouring weeks, a few
hundred summaries rather than a million rows, by Ward's method.

## What it assumes, and how the Toolbox checks

Nothing is checked, since it never runs on rows.

## Its effect size, and how to read it

None: the suite reads nothing from it.

## What it can't tell you

Anything in this Toolbox about rows. Groups it would find are alike on the columns it was given,
which need not be the groups that matter for a Target.

## Going further

SciPy's linkage reads the condensed table of distances, one for each pair, 8 bytes each: 10,000
rows take 400 MB, a million 4 TB. On a few hundred weekly summaries the same table is a few
hundred kilobytes, which is where the Toolbox uses Ward's method, through scikit-learn's
AgglomerativeClustering, allowed to join only neighbouring weeks.

## Sources

- Wikipedia, "Hierarchical clustering", en.wikipedia.org/wiki/Hierarchical_clustering: the
  agglomerative method, each row starting as its own group, drawn as a dendrogram; section
  "Complexity", Ω(n²) memory and O(n³) time, "too slow for even medium data sets"; Ward's
  linkage.
- SciPy's documentation, "scipy.cluster.hierarchy.linkage",
  docs.scipy.org/doc/scipy/reference/generated/scipy.cluster.hierarchy.linkage.html: it reads
  a condensed distance matrix of n choose 2 distances, and its Ward method.
- scikit-learn's API reference, "sklearn.cluster.AgglomerativeClustering",
  scikit-learn.org/stable/modules/generated/sklearn.cluster.AgglomerativeClustering.html: Ward's
  linkage, and a connectivity matrix that lets only neighbouring rows join.

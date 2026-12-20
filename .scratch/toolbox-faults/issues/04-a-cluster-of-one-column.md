# 04: A cluster of one column

Type: task
Status: resolved
Blocked by: -

## What happened

0.5 ticket 02's every-model profile stopped in describe's Report:
`report_describe._cluster_questions` raised IndexError on a collinear cluster of one column.
`pruning_proposals` can return one column that overlaps with no other column flagged beside
it. The question then had a Target and no Predictors, and `wording.joined_as_list([])` fails.

## The task

A cluster of one column suggests no question; the others are unchanged. A fast test holds it.

## Answer

`report_describe._cluster_questions` skips a cluster with no Predictors; its docstring says
why. Question numbers stay consecutive, and the Clusters section still lists the cluster.
Test: `test_a_cluster_of_one_column_suggests_no_question`, which failed with the IndexError,
then passed.

## Comments

- Spec review: met. Left, low: when only one-column clusters exist and no pair held, the
  section's "no columns overlap in a cluster" is loose, though the Clusters section above lists
  the cluster. It is rare enough to leave until a reader meets it.

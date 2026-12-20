# 04: A cluster of one column

Type: task
Status: claimed
Blocked by: -

## What happened

0.5 ticket 02's every-model profile stopped in describe's Report:
`report_describe._cluster_questions` raised IndexError on a collinear cluster of one column.
`pruning_proposals` can return one column that overlaps with no other column flagged beside
it. The question then had a Target and no Predictors, and `wording.joined_as_list([])` fails.

## The task

A cluster of one column suggests no question; the others are unchanged. A fast test holds it.

## Answer

## Comments

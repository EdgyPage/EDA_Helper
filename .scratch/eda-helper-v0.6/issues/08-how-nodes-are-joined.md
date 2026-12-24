# 08: How explore reads several Nodes

Type: grilling
Label: wayfinder:grilling
Status: open
Blocked by: 03, 06

## Question

Which join does explore use, what is offered from each Node, how is a Unit's tracing between datasets
checked and shown, and what does the user confirm? Settle what happens to rows whose keys don't match,
and to a dataset that doesn't fit its Node.

## Comments

- 2026-12-24, maintainer, from [06](06-planted-interactions-across-nodes.md). Leaning: the last value and the summaries
  compete as two lists on Validation, neither replaces the other. 06 tested all or none, so the build ticket
  measures the competition first. A respelled key cost 5.7 points and a mixed dataset 3.3, with the fault known;
  whether 03's checks detect them isn't tested.
- 2026-12-24, the user: the Toolbox marks suspicious keys and mixed datasets and repairs nothing
  ([D13](../decisions.md#d13---the-toolbox-marks-suspicious-data-and-never-repairs-it)). On the join, the user pictures
  a Node's prediction of the Target becoming a Predictor at the next Node; the maintainer is measuring it against the
  plain join (`06/chain.py` on 06's research branch). What "fixed" means for a dataset with no times is to be explained.

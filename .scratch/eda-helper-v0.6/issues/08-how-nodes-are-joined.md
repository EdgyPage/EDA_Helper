# 08: How explore reads several Nodes

Type: grilling
Label: wayfinder:grilling
Status: resolved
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
- 2026-12-24, maintainer. The relay is measured (`e744322f`, the last section of
  [06's findings](../research/06-planted-interactions-across-nodes.md)). It beats the Target's own dataset by 5.8 points
  but carries none of a pair with no main effect; raw columns beat it by 4.0 more, and in 46 of 48 planted Studies.
  Leaning: join the raw columns, and use the user's order only to show, Node by Node, how much each one adds.

## Answer

Resolved with the user, 2026-12-24 (D13, D16, D17 in [the decision log](../decisions.md)).

- **The join:** the Target's own rows, plus each other dataset's columns, read from rows with the same key as
  written and known before the row's cutoff, its outcome time by default. The last value first; summaries later, as a
  competing list.
- **Time:** a tie doesn't count. A date with no hour is known at the end of its day. A table with no dates stays out
  until its values are said to be fixed.
- **No match:** the row stays, with a missing value, and the Report says why.
- **Tracing:** the Report shows each link's evidence and marks what looks wrong. Nothing is repaired, split or asked for
  as a Proposal.
- Built in 16 to 19.

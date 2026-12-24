# 55: The leaderboard read by Predictor count, with each model's smallest competitive list

Type: task
Status: open
Blocked by: 27, 52, 53

## What to build

[D26](../decisions.md#d26---no-screen-is-assumed-every-one-is-measured-and-models-are-read-by-their-size)'s
last clause and D27's prediction aim, as [27](27-verifying-the-noise-funnel.md) measured
them ([findings](../research/27-noise-funnel.md), part 3 and "Size"). A **result change**
([D07](../decisions.md#d07---a-speed-up-should-move-no-number)) in what the Report shows
only: no pick, score or fit moves. It is stated in `CHANGES.md` and opens the version item
for 0.5.0 (D01).

- **Buckets.** The leaderboard and the Report put each searched model in a bucket by the
  count of Predictors it reads: 1-2, 3-4, 5-8, 9-16, 17+ (doubling, as the ticket's Comment
  proposed). For each bucket: its best model by Validation, with its paired Validation
  interval against the overall best (loss less the best's), and whether it lies within it.
  Count the Predictors each fit actually reads. Alongside each fit show the best score
  among fits with strictly fewer Predictors, even within the same bucket (D26). When
  none used fewer, say so. Reuse 53's measured fits and make no new ones.
- **Each model's smallest competitive list.** For each model, the smallest of its lists
  whose Validation loss is within one SE of its best list's, shown beside its best with
  the paired interval. It is never the pick (18 and 27 both found it too often worse on
  Confirmation to pick).

What 27 measured (round 1's fits of the rounds, 175 samples past the gate):

- The overall best fell in 1-2 in 32 samples, 3-4 in 16, 5-8 in 10, 9-16 in 26, 17+ in 91.
  A shorter bucket held a model within the best's interval often: always 1-2 on `e_clear`
  and `e_tie`, 3-4 on `d` (16 of 20), 1-2 on the orders' order value (13 of 23).
- The smallest list within one SE was smaller than the model's best in 0.19 (kNN) to 0.63
  (shallow tree) of 160 samples, and of those held on Confirmation (within one SE of the
  best list's) in 0.65 (kNN) to 1.00 (logistic); 0.75 for gradient boosting.

## Files

- `eda_helper/steps_explore_models.py`: the buckets and the smallest lists, from the scores
  and paired intervals the search has (no new fits; a paired interval per bucket and per
  model).
- The leaderboard's and the Report's writers.
- `tests/toolbox/test_steps_explore_search.py`: the buckets' edges; a model on a planted
  short relation shows its short list within its best's interval.
- `CHANGES.md` (the line below), the Statistics guide entry "one-SE rule", and this ticket.

## Done when

- The tests pass. The byte check shows every Workflow's numbers equal; the differences are
  the new columns and sentences, listed here.
- `CHANGES.md` carries the line below; the version item for 0.5.0 is opened for the user.
- The beginner reader has read the leaderboard's new columns, and its report is linked
  here.

`CHANGES.md` line:

- **Models are read beside their size.** The leaderboard groups models by how many
  Predictors they use, and shows, for each model, the shortest list that scores about as
  well as its best on rows it hasn't seen. Nothing is picked differently.

## Comments

- 2026-12-23, maintainer. First, as a commit of its own, bring `docs/guide/guided-search.md` and
  `docs/guide/leaderboard.md` in line with 56: a Family, no longer a stand-in's group, takes its
  Predictor list from its own fits; the runner-up check covers interactions alone; the leaderboard
  has the "family's list" column ([56's reader](../reports/56-beginner-reader.md), stop 10).
- 2026-12-23, maintainer. A model's lists here are those its fits were scored on, whatever its Family
  chose. A measurement of 56's rule runs beside this ticket and may change which list a Family takes,
  not which fits are scored: read the saved scores and don't copy the rule.
- The byte check and the slow Report tests run in this ticket's finish.

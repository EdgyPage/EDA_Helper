# 04: Finding Segments that need their own model

Type: research
Status: claimed
Blocked by: 01, 03

## Question

How are Segments found by how the Target responds, and when is a split worth its rows?

[D13](../decisions.md#d13---the-users-own-categories-and-a-route-that-lets-the-data-speak), [D14](../decisions.md#d14---what-a-routed-row-gets), [D15](../decisions.md#d15---each-segment-may-have-its-own-kind-of-model) and [D21](../decisions.md#d21---splits-nest). Compare grouping places by their slopes with model-based partitioning, which
tests whether a model's slopes hold along every column. That paper has been
[read in full](../research/03-methods-for-breaks-and-segments.md#model-based-partitioning-read-in-full-13). Open:

- Kinds that differ less than the probe's, whose stores shared no top Predictor at all.
- **The trigger is the residuals, at places the breaks suggest** ([D33](../decisions.md#d33---a-model-splits-when-its-residuals-say-so-at-places-its-breaks-suggest)). After the one model with its bends, test on
  each side of each candidate place whether the residuals centre on 0 along every column. Measure its false splits over many places and
  columns, with rows that share a Unit, on yes/no Targets, and where the change is weak: a weaker takeover was found in 57 of 100.
  A probe at 5,000 rows: one model with a bend caught as much as two where the same columns drive both sides (99 and 99), and
  two were needed where another column takes over (97 against 50).
- **The Segments as one optimization,** the user's framing, 2026-12-26: "a combination of models based on the spread of the data almost like
  a linear optimization problem of finding the best performance among each segment of data families. we're just trying to define
  the families rigourously". Written out: choose the Segments and a model for each so that the total loss, plus a charge for each Segment, is
  least. Once the Segments are fixed the rest is easy, since each takes its own best model. The Segments are the hard part. So
  compare keeping splits one at a time with growing every candidate split first and then choosing the best set of them together,
  by pruning the tree from its leaves. The charge is what keeps noise from buying Segments: settle it by the 5% limit.
- **What makes a family rigorous:** every row is in exactly one, its rule reads only columns known before the outcome, the residuals ask for it
  (D33), it is better on Validation, and it holds on Confirmation.
- Splits on any column, a made one such as "weekend" included, and splits inside splits.
- **Breaks or Segments first?** A limit that differs by store looks like several breaks when stores are pooled.
- One model whose slopes vary by store, held back, as the rival. It led at 30 rows a store.
- The fewest rows for a Segment, and how a store with few is placed or sent to the all-rows model.
- Segments by what the columns look like, offered as a candidate where a store's kind shows in them.
- Many splits tried: how false Segments are held at 5% over a whole run.

**Most worth testing,** from [the methods read](../research/03-methods-for-breaks-and-segments.md#most-worth-testing):

1. Model-based partitioning with each store's own level removed first. Without that, it invents Segments.
2. Whole stores moved between regressions, from many starts. Never single rows, which finds groups in noise and can't place a new row.
3. The model with slopes held back, which both must beat.

**What another session already measured,** on `research/v07-joint-search` (Codex, 2026-12-27), with small ridge models on data of its own.
Start from it and don't repeat it:

- Residuals times each column, summed by store, order the stores, and cutting that order finds the best two-way grouping without trying the 2,047.
- Four splits so chosen, and a second split offered only where the first's own part still shows a contrast, matched the naive grid or beat it
  (+0.48, 0.26 to 0.74) with 96.5% fewer fits. The average residual alone, as the ranking, did no better than chance.
- A check on Validation rows kept apart cut false routes from 93% of controls to about 1%, and cost about 6 points of the gain.
- **It loses where the first split hides:** where a store's difference shows only on weekends it was 7.6 points below the grid.

**Left for this ticket:** 01's generator and 03's breaks as candidate places, rows that share a Unit, three kinds and more, the fewest rows, the hidden
first split, false finds over a whole table, and what the check on Validation should cost.

## Done when

One procedure is written down with its figures on 01's set, the rows it needs, its cost, and where it fails.

## Comments

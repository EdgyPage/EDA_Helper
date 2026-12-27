# 04: Finding Segments that need their own model

Type: research
Status: open
Blocked by: 01, 03

## Question

How are Segments found by how the Target responds, and when is a split worth its rows?

[D13](../decisions.md#d13---the-users-own-categories-and-a-route-that-lets-the-data-speak), [D14](../decisions.md#d14---what-a-routed-row-gets), [D15](../decisions.md#d15---each-segment-may-have-its-own-kind-of-model) and [D21](../decisions.md#d21---splits-nest). Compare grouping places by their slopes with model-based partitioning, which
tests whether a model's slopes hold along every column. That paper has been
[read in full](../research/03-methods-for-breaks-and-segments.md#model-based-partitioning-read-in-full-13). Open:

- Kinds that differ less than the probe's, whose stores shared no top Predictor at all.
- **A break or a split?** The user, 2026-12-26: "there should be two different models produced with one using sub 85% dock and the other
  over 85%". On a probe at 5,000 rows, one model with a bend caught as much as two models where the same columns drive both sides (99 and
  99), and two models were needed where another column takes over past the point (97 against 50). So a break's place is a
  candidate split, and it becomes a Segment only where the *other* columns' slopes change there too. Test that rule.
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

## Done when

One procedure is written down with its figures on 01's set, the rows it needs, its cost, and where it fails.

## Comments

# 41: The one search, measured whole

Type: research
Status: open
Blocked by: 32

## Question

**Do readable and other models want the same Segments?** ([D49](../decisions.md#d49---three-sets-readable-any-and-mixed)) A tree bends and splits by itself, so its Segments may be fewer. Compare Segments grown once and pruned for each set, with Segments grown for each kind apart, in points
caught and in fits.

03, 04 and 28 were each measured alone. Do they still hold as one search that calls itself, and in what order should it try things?

It touches no product code, so it runs on `research/v07-41-one-search` before 0.6 is done.

- **Put together** [the one search](../map.md#the-one-search) from 03's `shapes.py`, 04's `segments.py` and 28's `rule.py`, with 32's rule for replacing. Nothing new is invented where one of them has an answer.
- **The order of moves.** Terms first and then splits, splits first, or whichever the residuals favour each round. A break that differs by store looks like several breaks when stores are pooled, and a split looks needed where a bend was missed.
- **Rounds.** After a move is taken, are the residuals read again, and for how many rounds? Codex's loop caught 94.0 with up to four and 89.1 with one, on 360 Studies of its own.
- **What a child starts from:** its parent's terms refitted, nothing, or both as rivals.
- **One budget for false finds.** Each step was held to 5% alone. A search that asks many times at many branches must hold 5% over the whole table.
- **Grow and prune:** how deep, and what growing below a split that didn't pay costs.
- **One Segment reached two ways,** a store's weekends or the weekend's store, is one branch. Count how often it saves work.

## Rivals

On the same tables: the three procedures run once each in a row without recursion, 04 alone, Codex's residual loop, the strongest naive grid (D34), and a plain model on every column. The last also on the public tables of Codex's
study 51, where it beat Codex's guided search in 19 of 20 repeats. Our search has never been run on real data.

## Tables

01's generator, fresh seeds. Add what no single ticket needed: a ratio that breaks inside one kind of store, slopes that reverse by store, a bend at a different place in each store, a weekend that matters in one kind of store, and nothing planted.

## Done when

- The order, the rounds, the start, the depth and the budget are each written down with their figures, and rules were committed before the main run.
- It matches the strongest grid (D34) with less search (D35), and finds something in at most 5% of tables with nothing planted, counted over the whole search. A miss goes to the user with its figures.
- **If the recursion adds nothing over the three in a row, say so.** Then 40 and 14 are built the simpler way.
- The procedure is written as steps that 40, 10 and 14 can build from.

## Comments

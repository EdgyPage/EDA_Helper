# 04: Finding Segments that need their own model

Type: research
Status: resolved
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

## Answer

Fit one model, and read what it leaves over along every *other* column. Split only where those sums say so. The steps and constants are in the first Comment, and the results in the last.

1. One model for all rows, with 03's shapes, each store's own level held apart. 2. In one pass a column, sum what is left over times every other column; the largest sum over all of them, against repeats with one random sign a Unit, is the trigger, at 20%. A column's own bend isn't counted. The sums are taken again with their signs
turned by each yes/no column, to find a split hidden behind it. 3. Places come from those sums and from 03's breaks: a row, or an order of stores cut once and then whole stores moved. 4. Each constant added costs 2 error variances. 5. Repeat inside each part, then settle a category's groups together. 6. Prune from the leaves up:
a split stays if it loses less on Validation. 7. Each part gets 03's whole search. The routed model must beat one model and one with slopes held back. 8. Unseen and unplaced stores take the all-rows model.

Against four naive grids on the same tables, at 5,000 rows and 20% signal, it caught 98.7% of what the true function catches. It **matches** the best of them (+0.2 points, -0.2 to +0.6) and exceeds the other three, for about 1/50 of the CPU time. The true Segments were found in 84%, beside the best grid's 88%, which these tables can't tell apart. It splits 0.7% of
tables where one model is right (0.4 to 1.0). Cost grows far slower than the grid's with columns and stores, but not with rows.

A Segment needs about 400 rows to be found nearly always, 800 where its split is hidden, and a small store 8 rows to be placed. It fails on hidden splits and single odd stores in small tables, and adds a needless part where a bend sits inside one kind of store.

## Comments

- 2026-12-27, measuring, **the procedure and the rules, written before the main run.** The Toolbox is not changed. The code is in
  `04-scripts` (on branch `research/v07-04-segments`): `segments.py` is the procedure, `tables.py` the Studies, `grid.py` the rival, `cells.py` the main run, `growth.py` the cost, `checks.py` what the other session
  said, and `summary.py` the tables. It was developed on seeds that start with 40. No table of seed 404 has been made. From here on nothing in the procedure changes, and if a fault forces a change, it is said here and
  everything is run again.

  **The idea the rest stands on: 03's one pass, for every other column at once.** A row's score for a column is what the one model leaves over times the column. Where that model is right, the scores sum to about 0 over any rows picked
  without looking at the Target. So one pass along a column sums the scores of *all* the others past every place, and one pass over a category sums them in every level. No grouping of stores is tried to find that they differ.

  **The procedure.**

  1. **One model for all rows,** by 03's whole procedure with both its mends. Each category's levels are fitted first and kept as they are in every step until the last, so a store's own level never looks like a Segment. A level with fewer
     than 20 rows gets the average level, in every model.
  2. **The trigger, in one part of the rows** (all of them at first). For every column to split along, and every term of the model (its level, each column, each bend or curve of step 1), take the largest sum of scores: past 24 evenly spread rows of a number,
     or over the levels of a category (as a sum of squares, put on the same scale). Repeat 999 times with one random sign a Unit, the same for all. It fires above the 80th percentile of the largest over all of them, a 20% level.
     - **Along its own column, a change of level or slope isn't counted.** That is a jump or a bend, and 03's to find. So one model with a bend is kept where the same columns drive both sides, and a split is asked for only where another column's slope changes.
     - **The hidden split.** Every sum is taken a second time with the scores' signs turned by each yes/no column in turn, centred (weekend among them). A store's difference that cancels over the week adds up there. Nothing says beforehand which column hides it.
  3. **The places,** only along columns whose sums passed, at most 6 columns and 3 terms each.
     - *A number:* the row where the scores' sum peaks, and the column's own breaks and takeoff points from step 1. The best of them by the loss of two models is then moved by halving steps, about 15 fits.
     - *A category:* its levels in the order of their scores, cut once where the sum peaks. Then whole levels move to the group whose model fits them better, until none moves.
     - *A hidden one:* the same with the turned scores, and each side is allowed two models, one for each value of the column that hid it. The two splits are weighed as one.
     - *A category's groups that a column measured once a level tells apart* (a store's size), with 3 levels or more in each, are written as a cut on that column. A new store can then be placed.
  4. **The charge.** A split is worth the fall in the squared error over the error variance, less 2 for each constant it adds (each column's slope, the level, and the place). The split worth most is made, if any is worth more than 0. Then
     steps 2 to 4 again inside each part, until no trigger fires or no split is worth its charge.
  5. **Chosen together.** Where one category was split more than once in a row, its levels move between all those groups at once until none moves.
  6. **The proof on Validation, from the leaves up.** A split stays if its parts, themselves already pruned, lose less than their own one model on the Validation rows they hold. So a first split that is worth nothing by itself is kept by what is under it.
     The bar is "less", with no margin: the trigger and the charge have already answered for noise, on Training.
  7. **A level with too few rows to take part** (under 20) joins a side only if that side's model fits its few Training rows better than the other's by 4 error variances, else it has no Segment. Rows with no Segment, and levels never seen, take the all-rows model.
  8. **Each part that is left gets 03's whole procedure** on its own rows.
  9. **The rivals.** The one model, and one model whose level and slopes vary by every category's levels, held back as far as the rows ask (restricted maximum likelihood, one amount for each category). The routed model is used if it loses less on Validation than both. Otherwise the better of the two is.

  **Fewest rows in a part:** 60 Units, or 5 rows for each constant of its model if that is more.

  **What development settled** (seeds 40):
  - *The level of the trigger and the bar of the proof trade against each other.* On 540 tables where one model is right, no margin and a trigger at 20% split 2 (0.4%), at 50% 7 (1.3%), with no trigger at all 22 (4.1%). On 170 small tables with kinds planted, 20% caught 1.2 points more than 5% (standard error 0.4), 50% 0.4 more
    than 20% (0.5, so not shown), and a bar of half a standard error 1.9 less (0.5). I took 20% and no margin.
  - *The charge.* 7 for each constant in place of 2 lost 9 points in the small tables, and 1 lost 0.9.
  - *Ordinary yes/no lines fired the trigger along their own column,* in 9 of 12 tables with a yes in 10%. A logistic line isn't quite the generator's curve. Leaving a column's own slope to 03 ended it.
  - *A store with 3 rows wrecked every model through its own level,* at -365% caught on those stores. The 20 rows of step 1 are for that.
  - *Placing small stores,* 3 to 19 rows, 192 tables: never 23% caught on them, always at the nearest model 30, by the margin of step 7 33.
  - *Growing first and pruning after* gave the same as one split at a time wherever no split was hidden. The gain is all in looking for the hidden ones: 80 against 73 on 120 tables, half of them with a store's difference that cancels.

  **The Studies.** Seeds start with 404. Validation is a third of Training, as the Toolbox's 60/20/20, and 4,000 rows are fresh. "weekend" and the month are made from the date, which is taken out.
  - *01's plans with kinds of rows* (6) and *this ticket's own* (10), made from 01's columns: four kinds of store; three single stores that differ; another column takes over past the 85th or the 50th percentile of a load; a weak takeover at the 50th; a takeover inside
    one kind of store; a hidden weekend (one kind of store follows staff hours at the weekend and the other way in the week, 0 over the week); a crossed weekend (both kinds do, each the other way round, so neither the store nor the weekend shows by itself); one odd weekend; and a kind that shows in the store's size.
  - *Main:* these 16 plans, number and yes/no, at 5,000 rows and 20% signal (20 a plan and type), 1,200 rows (10), 2,500 rows (5), 5% signal (5); 7 of them with 4 rows a Unit (10), skewed and spreading errors and a yes in 10% (5 each).
  - *Where one model is right:* nothing planted (200 a type); a line, one bend, a late bend, a jump, a log, store levels, one kind of store, the same every day, and two columns of which one bends (60 each a type); and nothing, one kind of store and the same
    every day again at 1,200 rows, 4 rows a Unit, a yes in 10%; skewed and spreading errors; 20 more columns. 2,900 tables in all.
  - *Also:* slopes that differ in every store, and two kinds that barely differ, where the held-back model should win; three stores cut to 4, 8, 15, 30 or 60 rows, scored on those stores' rows; three stores never seen; 400, 800 and 1,600 rows.
  - *Ways compared on the same tables:* without looking for hidden splits; one split at a time; and a proof at 1.645 standard errors.
  - A ratio is offered as a column in the one plan that plants it, as 07 would. Both methods get it.

  **The rival: the naive grid** (`grid.py`). Every tree of up to two splits in a row, over every column: all 2,047 groupings of the stores, each cut on a number at every twentieth of its rows (every tenth beside a store grouping), and every pair of these, one inside the other. In each part every form: a line in all columns, alone or with a log, root, square or inverse of
  a column, or a bend or jump at any tenth. 4 to 120 million fits a table.
  - *It is made strong on purpose.* The planted 85th and 50th percentiles are places it tries. It has the same one model, store levels, rivals and final search in each part, so only the choice of the split differs. Its losses come from sums of products, so its seconds aren't padded. For a yes/no Target it uses the regression at the one model's fit, and the final models are exact.
  - *Four ways to choose,* since it isn't plain which is best: the lowest loss on Validation; that on half of Validation, then the other half as proof at 1.645 standard errors, as the other session did; the lowest Training loss with steps 2, 4, 6 and 9 of the procedure ("same rules"); and the same with ln(rows) in place of 2 ("heavier charge").
  - *Its share:* the first 3 Studies of each of the 16 plans at 5,000 rows for each type (96), the first at 1,200 (32) and of the two plans for the rivals (4), and 28 where one model is right. Every Study is drawn by its own seed, so the first ones are a random subset. It runs after the main run.

  **How it is judged** (D34, D35).
  1. *Percent caught* on the fresh rows, 100 being the true function. The paired difference, the procedure's less the grid's, with a 95% bootstrap interval over Studies. **Matches:** wholly above -0.5. **Exceeds:** wholly above 0. **Worse:** wholly below -0.5. Else **not decided**. The verdict is
     that of the 96 Studies, against whichever of the four grids catches most there. All four are shown, and each group of plans, Target type and size.
  2. *A split where one model is right:* at most 5% of tables, absolute. **Shown met** where the whole Wilson interval is. A split counts if the routed model is the one used.
  3. *The true Segments:* as many as planted, and 95% of the fresh rows in the right one. A rate beside the grid's. "One odd weekend" always counts as missed: neither method can write "all rows but those" as one part, and needs three where two were planted.
  4. *Tables where a grid loses to a smaller search:* by over 0.5 to the better of the two single models it also had.
  5. *Cost:* fits and CPU time as rows, number columns and stores double, 4 Studies an axis, methods by turns. A fit is a regression solved; for the procedure a pass over the rows counts as one too.

  **What it can't decide:** with 96 Studies a single plan has 6, a lead only. Rates move by whole Studies. The generator's columns hardly go together, but for `amount`, `hours` and what follows them.

- 2026-12-27, **the results.** The Toolbox is unchanged. **In short: on fresh rows the procedure matches the best of four naive grids and exceeds the other three, for about 1/50 of the processor time at 5,000 rows. It splits 0.7% of tables where one model is
  right. Over the marked tables it doesn't exceed that best grid, and most tables are ties. Its weak spots are hidden splits and single odd stores in small tables, and bends that sit inside one Segment.**

  **What ran.** The main run, 5,165 Studies, about an hour; the grid, 160 Studies, 70 minutes; then the checks and the cost. 2 processes at Idle. No job failed, and nothing in the procedure changed. On the grid's 160 Studies the procedure gave the same
  figures as in the main run. All tables are in [04-tables](../research/04-tables/).
  - One table in `summary.py` was put right after the results: the ways compared had different sets of tables under "split where one model is right". They now share 1,480.

  **1. Against the grid: percent caught on fresh rows,** paired, 95% intervals. "Heavier charge" caught most on the marked tables, so by the rule the verdict is against it.

  | Studies | n | Procedure | Grid, heavier charge | Difference | | Less "same rules" | Less "free" | Less "audited" |
  |---|---|---|---|---|---|---|---|---|
  | **16 plans, 5,000 rows, 20%** | 96 | 98.7 | 98.5 | +0.18 (-0.23 to +0.63) | **matches** | +0.57 (+0.15 to +1.02) | +2.81 (+2.08 to +3.58) | +16.4 (+13.6 to +19.5) |
  | Number | 48 | 99.2 | 99.2 | -0.08 (-0.31 to +0.06) | **matches** | +0.29 (-0.06 to +0.70) | +1.66 | +15.1 |
  | Yes/no | 48 | 98.2 | 97.8 | +0.43 (-0.36 to +1.31) | **matches** | +0.85 (+0.10 to +1.65) | +3.96 | +17.7 |
  | Kinds of store | 42 | 98.5 | 98.0 | +0.43 (-0.38 to +1.42) | **matches** | +0.64 (-0.07 to +1.44) | +3.19 | +7.3 |
  | Another column takes over | 18 | 99.3 | 99.0 | +0.36 (+0.15 to +0.63) | **exceeds** | +1.40 (+0.54 to +2.60) | +3.22 | +29.7 |
  | A split inside a split | 18 | 99.1 | 99.0 | +0.07 (-0.08 to +0.24) | **matches** | +0.21 (+0.03 to +0.40) | +2.04 | +19.9 |
  | A hidden first split | 12 | 97.7 | 98.4 | -0.74 (-2.12 to 0.00) | not decided | -0.36 (-2.03 to +1.05) | +2.51 | +30.4 |
  | 1,200 rows | 32 | 88.4 | 81.7 | +6.78 (+2.95 to +11.08) | **exceeds** | +1.85 (-0.24 to +4.19) | +12.8 | +21.7 |

  - **Mostly ties.** Against the best grid 8 of the 96 are better by over half a point and 6 worse. No grid is best everywhere: at 1,200 rows "same rules" is, and there the procedure **matches**.
  - **Where it wins:** cuts on a number, since it places them at any row, and small tables. **Where it loses:** 5 of its 6 losses to the best grid come from a part too many, 3 of them a cut along the ratio or `amount` where a bend sits in one kind of store.
  - **More search can do harm.** The grid that takes the lowest Validation loss loses to a single model it also had in 7 of 96 tables, 13 of 132 in all, and finds the true Segments in 11 of 96. The procedure never lost to a single model by over half a point there, 0 of 132.
  - For scale, in the main run: at 5,000 rows the one model caught 54.7 and the held-back one 80.9, against 98.8 (640 Studies).

  **2. The true Segments found.** Procedure 81 of 96, 84% (76 to 90); grid with the heavier charge 84, 88% (79 to 93): -3.1 points (-9.4 to +3.1), **not decided**. "Same rules" 57, "free" 11, "audited" 2. In the main run:

  | | 5,000 rows, 20% | 5,000, 5% | 2,500, 20% | 1,200, 20% |
  |---|---|---|---|---|
  | Caught, 16 plans | 98.8 (98.6 to 98.9) | 87.4 (85.3 to 89.4) | 95.8 (94.9 to 96.6) | 86.9 (85.3 to 88.4) |
  | True Segments, number | 275/320, 86% (82 to 89) | 54/80, 68% (57 to 77) | 58/80, 72% (62 to 81) | 104/160, 65% (57 to 72) |
  | True Segments, yes/no | 271/320, 85% (80 to 88) | 43/80, 54% (43 to 64) | 55/80, 69% (58 to 78) | 78/160, 49% (41 to 56) |

  - All 40 tables of "one odd weekend" are in these counts as missed, as the rules say: 546 of the other 600 are right, 91%. It still caught 99.1.
  - Of those 54 misses, 13 used a single model and 36 made three parts or more.
  - 4 rows a Unit: 98.3 caught, 128 of 140 right. Skewed 99.1, spreading 99.0, a yes in 10% 98.1.

  **3. A split where one model is right,** at most 5% wanted: **19 of 2,900, 0.7% (0.4 to 1.0). Shown met.** Number 9 of 1,540, yes/no 10 of 1,360.
  - Nothing planted: 1 of 200 each for number and yes/no, 0.5% (0.1 to 2.8), shown met. No cell of 60 had more than 2 (a yes/no line). A cell of 60 with 0 or 1 reaches 6 or 9%, so single cells aren't shown.
  - The trigger fired in 675, 23% (22 to 25), a little above its 20%, most in small tables (28%). Validation then turned nearly all away.
  - It is a count of splits only. Shapes and relations found falsely are 03's, and add to it.

  **4. What the proof costs.** Same tables, the way less the procedure as chosen:

  | Way | 5,000 rows | 1,200 rows | True Segments, 5,000 and 1,200 | Split where one model is right |
  |---|---|---|---|---|
  | As chosen | 98.8 | 86.9 | 546/640, 182/320 | 13/1,480, 0.9% |
  | Proof at 1.645 standard errors | -1.26 (-1.54 to -1.00) | -10.1 (-11.7 to -8.6) | 459, 91 | 0 |
  | No look for hidden splits | -3.08 (-3.98 to -2.24) | -2.19 (-3.23 to -1.26) | 463, 160 | 16, 1.1% |
  | Neither, and one split at a time | -3.15 (-4.07 to -2.29) | -2.33 (-3.37 to -1.38) | 463, 160 | 15, 1.0% |

  - **The better trade is to let Training say whether anything is there, and Validation only whether it helps.** A strict proof on Validation buys less than one false split in 100 tables, for 1 to 10 points.
  - **The hidden split.** With the crossed weekend, not looking for it costs 48 points at 5,000 rows and 25 at 1,200; with the hidden one 1.5 and 9.9. On the other 14 plans looking costs nothing (-0.02, -0.05 to +0.02).
  - Growing first and pruning after added nothing measurable beyond that.

  **5. Cost, as growth.** 4 Studies an axis, two kinds of store.

  | Doubling | Procedure, CPU seconds | Each doubling | Power | Grid, CPU seconds | Each doubling | Power |
  |---|---|---|---|---|---|---|
  | Rows, 1,250 to 10,000 | 0.26, 0.41, 0.92, 1.6 | 1.5, 2.3, 1.7 | 0.90 (0.82 to 1.03) | 31, 30, 33, 32 | 1.0, 1.1, 1.0 | 0.02 (-0.07 to 0.09) |
  | Number columns, 5 to 40 | 0.43, 0.77, 1.9, 5.9 | 1.8, 2.4, 3.2 | 1.26 (1.18 to 1.33) | 30, 186 (5 and 10) | 6.2 | 2.64 (2.49 to 2.77) |
  | Stores, 3 to 48 | 0.80, 0.81, 0.84, 0.94, 1.2 | 1.0, 1.0, 1.1, 1.3 | 0.14 (0.10 to 0.19) | 3.0, 3.8, 32 (3 to 12) | 1.3, 8.4 | 1.73 (1.63 to 1.81) |

  - Fits and passes: 126 to 236 at every size. The grid's: 40 million at 5 columns and 12 stores, 4.3 times that at 10 columns, 19 times from 6 stores to 12.
  - **With columns and stores the grid falls far behind. With rows it doesn't:** the procedure grows about in step with them and this grid hardly at all, since I gave it sums of products once and nearly all its time goes to the fits. At 10,000 rows it still takes 20 times the CPU.
  - The procedure's cost in columns bends towards the square of their number, as each is read along every other.
  - Peak memory 26, 52, 103 and 207 MB at 1,250 to 10,000 rows: rows times the 999 draws. For 50,000 rows, draw them in blocks [inferred: about 1 GB otherwise].

  **6. How many rows it needs,** 40 tables a cell, 20% signal:

  | True Segments found | 400 rows | 800 | 1,600 | 5,000 |
  |---|---|---|---|---|
  | Two kinds of store | 10 | 28 | 39 | 38 |
  | Another column past the 50th percentile | 21 | 36 | 39 | 39 |
  | A hidden weekend | 0 | 5 | 18 | 37 |

  - So a Segment needs about 400 rows at a 20% signal to be found nearly always, and 800 where the split is hidden. The floor of 60 Units only stops nonsense. Two close kinds need about 2,500 each: 3 of 10 at 2,500 rows, 32 of 40 at 5,000.
  - **Small stores,** three of twelve, scored on their own rows, two and three kinds together, 40 tables a cell:

  | Training rows each | 4 | 8 | 15 | 30 | 60 |
  |---|---|---|---|---|---|
  | Chosen, caught | 14 | 37 | 43 | 80 | 90 |
  | Less the one model | -12 (-33 to +2) | +11 (+5 to +17) | +17 (+2 to +29) | +52 (+41 to +62) | +61 (+51 to +70) |

  - **Under 8 rows, send a store to the all-rows model.** The procedure as run has no such floor, so ticket 14 should add it.
  - **A store never seen** gets what the one model gives, 42 with two kinds and 10 with three. Where its kind shows in its size, 86 against 42.

  **7. The rivals.** Where every store has a slope of its own, the procedure caught 93.6 against 88.6 held back at 5,000 rows, by grouping stores that are near enough. With two kinds that barely differ it caught 97.4, against 96.7 for one model. At 1,200 rows it lost to one model there, 93.3 against 94.9, since Validation picked the held-back model too often.

  **8. What the other session found, on 01's tables and with my code.**
  - *Reproduced:* cutting the order of the scores gives the best score of all 2,047 groupings (largest gap 3e-15, 280 tables). The average residual alone found no kind in 280. Without a proof, picking by Validation splits where nothing is there: 15 of 28. The strict audit stops that (0 of 28) and costs much.
  - *Different:* unproven false splits were 54% here and 93% there. The audit cost 13.6 points here, free grid against audited, and about 6 there. The loss on hidden splits, 7.6 points there, is 0.7 here and not decided.
  - *Added:* moving whole stores after the cut found two close kinds in 37 of 40 tables against 35, and the closer ones in 12 against 5. It reached the least loss of all groupings in 37 of 40 close tables. With three kinds only in 23 of 40, but no kind was ever cut in two.
  - *Can't be found by ordering at all:* the crossed weekend, 0 of 40. Only the turned scores see it.

  **9. Where it fails.**
  - **A bend inside one Segment** (a ratio with a bend in one kind of store): exact in 23 of 40. The other 17 had a part too many, 14 of them along the ratio. The pooled model holds a watered-down bend, and the split inside the kind mends it. It still caught 97.7. *Likely mend, not measured:* run 03 again inside a part before splitting it further.
  - **Small tables:** three single odd stores right in 1 of 20 at 1,200 rows, two close kinds in 2, a hidden weekend in 9. The worst single tables catch 25 to 45, about as the one model would.
  - **"All rows but those"** takes three parts, not two. Joining parts that turn out alike isn't in the procedure.
  - **A split hidden behind a number,** or behind a category of three levels or more: not looked for. Only yes/no columns turn the scores.

  **What weakens this.**
  - The plans were known when the procedure was made, and ten of the 16 I wrote myself after choosing the hidden-split step or beside it. A new kind of table is untested.
  - The generator's columns hardly go together, so a split along the wrong one of two related columns is hardly tested.
  - The grid is mine. Beside a store grouping it cuts numbers only at tenths, and for yes/no it ranks splits by one regression step. Its audit has half of Validation, and the other session gave it 800 rows.
  - The final model in each part is 03's, not the Toolbox's full search, and boosting took no part.
  - Not run: missing values, a break whose place differs by store, dates other than weekend and month, over 10,000 rows, over 50 levels, time order in the Split.

  **What 12 to 17 should know.**
  - **12:** the search needs each level's sums of products once. With them, moving stores between groups reads no rows again.
  - **13:** give a category's level with under 20 rows the average level in every model, the all-rows one too. Without it, 3 rows wrecked the predictions for such stores.
  - **14:** build steps 1 to 8. Add the floor of 8 rows for placing a store. Try 03 again inside each part. Offer every yes/no column as one that may hide a split. Write a store grouping as a cut on a column measured once a store, where one tells the groups apart. Log the trigger's size where it fired and nothing was kept: 1 table in 5 will have that, and it is no finding.
  - **15:** the router must beat both rivals on Validation, with no margin. Ask more of the held-back model before it replaces the one model in small tables. The all-rows model takes unseen and unplaced stores.
  - **16:** say "could not tell" below about 400 rows a Segment, not "no Segments". Two parts whose models are alike should be shown as alike.
  - **17:** a new store gets a Segment only where the rule is on a column it has. Else it is the all-rows model, with the flag.

  **For the user:** nothing is blocked. D34's match is met. "Exceeds" is met against three of the four grids, but against the best one only where another column takes over. In small tables a different grid is the best, and there it matches.

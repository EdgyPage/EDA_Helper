# 41: The one search, measured whole

Type: research
Status: resolved
Blocked by: 32

## Question

**Three searches, by which models each may use** ([D52](../decisions.md#d52---three-searches-by-which-models-each-may-use)): readable, black-box, then both, each free to find its own Segments. Settle:

- **What the black-box search asks its residuals of.** A tree bends and splits by itself, so its own misses may call for fewer Segments than a line's. Growing with a small boosted model costs more than growing with a line: say how much.
- **What the third search starts from:** the two before it, or all rows again. It should never come out worse than the better of them, beyond noise.
- **What is shared,** and what three searches cost beside one, in fits.
- **One limit for the three:** at most 5% of tables with nothing planted find something in any of them.
- Whether 32's rule holds for black-box models, which overfit Training more.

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

## Answer

**Recursion pays, though modestly.** The search that calls itself caught 2.0 points more (1.3 to 2.8) than the three procedures once each in a row, on 552 tables, and was better by over half a point in 96 of them and worse in 32. Most are ties. It also beat
04 alone, Codex's loop and the strongest of four naive grids, and something was found by any of the three searches in 1.3% of 600 tables with nothing planted (0.7 to 2.6).
**With a yes in 2% it gains nothing,** and it finds the exact Segments planted a little less often at 5,000 rows: 75 of 108, against 84.

**It fails on real, wide data.** On the two public tables a plain model on every column beat it in 20 of 20 repeats, by far on one of them. The cause is known, and has to be mended before this is built (below).

**The procedure, as steps for 40, 10 and 14.** At a branch, on its own rows:
1. Find its own model: 03's shapes, each kept on any gain on Validation, then 28's one ratio with the shapes searched again beside it. In a child, this must gain over the parent's terms fitted again on the child's rows, or those stay.
2. Ask 04's trigger, at 20%, whether a slope differs between rows. If not, stop.
3. Take a ratio or a split first, whichever Training says is worth more, less 2 for each constant. If it is the split, make it from the model before the ratio, and let each child look for its own.
4. Split once, on one column, or on one and the yes/no column that hid it. Groups of a category are cut further and settled together. Each part is a branch: go to 1. No limit on depth is needed.
5. A part needs 04's fewest rows, and 20 of the rarer outcome. A branch with under 40 of them gets no ratio and no split.
6. *Once, from the outermost branches back:* keep a split if it gains on Validation with all that is under it, by the branches' own models and by the plain lines that asked for it. Drop it if no part holds a column.
7. *At the end:* the one model stands. The plain reference and the held-back slopes each need over 1 standard error, and **the set needs over 0.5**.
   Every figure here was measured with 1 for the set, as fixed beforehand. With 0.5 it is 0.6 higher (0.2 to 1.1) where a yes isn't in 2%.

**What each thing settled came to:**

| Asked | Answer |
|---|---|
| The order | Whichever is worth more on Training. Always a ratio first is not shown to match (-0.2, -0.6 to +0.2; without a yes in 2% -0.4, -0.7 to -0.1). Growing both ways costs more for +0.2 (0.0 to +0.6). |
| Rounds | One ratio a branch. Up to four gave +0.1 (-0.1 to +0.3). 03 already reads what is left again after each shape, and each child asks for its own ratio. |
| What a child starts from | Both. Its own search alone lost 0.4 (0.2 to 0.7), and its parent's terms alone 5.4 (4.3 to 6.6). |
| Depth | No limit. One split deep lost 1.2 (0.8 to 1.6). 132 of 204 second splits were kept, 6 of 49 third ones, and 1 of 13 deeper. |
| Growing below a split that didn't pay | 12% of the fits. It saved 17 splits of 426 that lost by themselves. |
| False finds | 1.3% over all three searches. A limit a step was enough, and no budget had to be shared out. |
| One Segment reached two ways | Never within one search, which takes one split a branch. Two searches asked the same rows in 261 of 2,116 branches, 12%. |
| Three searches | The readable one does nearly all the work. The others cost about a quarter more and served something else in 4 of 552 tables. |

## Comments

- 2026-12-29, from 32, **the rule to start from** ([D55](../decisions.md#d55---when-one-model-replaces-another)): any gain on Validation inside the search, 1 standard error at the end, every gate on Training kept, a split judged once with all under it.
  - *Count the false finds again.* 32's search had no rounds, one fixed order and a ratio at the first branch only. There 1.2% of empty tables were served a find and 2.2% took one anywhere.
  - *Try 0.5 for the set, with 1 for the held-back slopes,* on the same runs. In 32 it was ahead by 0.45 where a yes isn't rare, and unconfirmed.
  - *Set a floor on the number of yeses.* With 24 in Training no search beat the one model, and with 100 it did.
  - *Read the tables with a yes in 2% apart.* In 32 they alone carried the end rule over its mark.
  - *4 rows a Unit:* something was taken anywhere in 3.5% of empty tables, with an upper end of 5.6. Watch it.
- 2026-12-29, from the user, **a performance log** ([D56](../decisions.md#d56---a-performance-log-and-how-much-signal-a-model-recovered)). The run writes one row for each model fitted, set and rival, on Training, Validation and fresh rows.
  - *A number:* MAE, RMSE, R², median and 90th percentile miss, bias. *Yes/no:* AUC, log loss, Brier, calibration intercept and slope, and at 0.5 accuracy, balanced accuracy, sensitivity, specificity, precision and F1. A measure that can't be computed is empty with its reason.
  - *Signal recovered* on fresh rows, as "caught" is. Never clipped at 0, and undefined where nothing is planted.
  - *The two estimates for a user's data* (45), computed without the truth and set beside it: share of the best found, and share of a ceiling read from repeated rows, on some tables that have them. Say how far off each is, and which way.
  - The rows of the log stay outside git with the raw results. Its summary by search, kind of Target, size and plan is in `research/41-tables`.
  - Targets of several classes aren't in this run, since 03, 04 and 28 don't serve them. 45 tests them.

- 2026-12-30, measuring, **the procedure, the rivals, the tables and the judging, written before the main run.** The Toolbox is not changed. The scripts are in `41-scripts` (on branch `research/v07-41-one-search`): `one.py` is the search,
  `whole.py` one Study with everything on it, `rivals.py` the rivals, `performance.py` the log, `main.py` the run, `summary.py` the tables and `check.py` a second calculation. `shapes.py`, `segments.py`, `rule.py`, `ratios.py`, `made.py` and `evidence.py` are 03's, 28's
  and 04's, unchanged. `in_a_row.py` is 32's search. Development used seeds that start with 41 ([development.md](../research/41-tables/development.md)). No table of seed 4141 has been made.

  **The search, at a branch,** on its own rows. A branch is a set of rows. The first is all of them.
  1. **Its own model.** 03's shapes, each kept on any gain on Validation. Then 28's gate, on the branch's rows: its one ratio, with 03's shapes searched again beside it, on any gain. 03 already reads what is left again after each shape, for as long as it finds one.
     A child has a second start: its parent's terms, fitted again on its rows. Its own replaces that on any gain.
  2. **Does it miss a slope that differs between rows?** 04's trigger at 20%, read from the branch's own model.
  3. **A ratio or a split first, whichever Training says is worth more,** less 2 for each constant. Where the split is, it is made from the model before the ratio, and each child looks for a ratio of its own.
  4. **One split,** on one column (or on one and the yes/no column that hid it). A category may be cut in more than two at once, settled together. Each part is a branch, and goes to 1.
  5. It stops where the trigger is shut, no split is worth its charge, or too few rows are left: 04's fewest, and for a yes/no Target 20 of the rarer outcome in a part. A branch with under 40 of them is asked for no ratio and no split.
  - *Then once, from the outermost back:* a split stays only if it gains on Validation twice, by its branches' own models and by the plain lines that asked for it, with all under it. If no part holds a column, it is dropped: that is a difference of level, 03's to find.
  - *At the end* 32's rule: the one model stands, and the plain reference, the held-back slopes and the set each need over 1 standard error. With under 40 yeses the held-back slopes aren't offered.

  **The three searches.**
  - *Readable:* the above.
  - *Black-box:* a small boosting (28's, reading categories as such) in every branch. It keeps the ratio 28 names on any gain. It asks 04's trigger what a line in some rows would add to the boosting, on rows the boosting wasn't fitted on (three more fits a branch). Rows split by any gain.
  - *Both:* starts from the two. In every branch either of them grew, boosting takes the place of the readable model where it gains by over 1 standard error there, and both trees are pruned again. The readable answer stands: the black-box one, and then these, must beat every other by over **1.645** standard errors.
  - A fit on the same rows and columns is made once, whichever search asks.

  **What development settled,** by dropping what lost:
  - *A child that starts from its parent alone* lost 4 to 8 points, and one that starts from nothing 1 to 4. Both, as rivals, stay.
  - *A ratio always first* lost 0.8 to 1.9: in small tables a ratio soaked up a difference between stores (one table 37 against 93). Growing both orders gained nothing over asking Training.
  - *Up to four ratios a branch* gave the same as one. *One split deep* lost 1.5 to 2.5.
  - *Trying two splits a branch,* on different columns, lost 0.2 for twice the fits. Dropped.
  - *Splits asked for by the lines as well:* without it, true Segments at 5,000 rows were found in 9 of 17, against 15 for the three in a row. With it, 13. Points didn't move.
  - *Two parts that hold no column* passed for a split in 2 of 48 empty tables, with a gain of 0.4. So such a split is dropped.
  - *The third search over 1 standard error* lost 1.2 points (0.0 to 2.6) to the readable one, so it needs more: 1.645.
  - *Which boosting* hardly matters (six kinds, within 3 points, a forest worse).

  **What is expected:** the readable search exceeds the three in a row by about 3 points, and by most where a load or a store sits inside another split. The black-box one is far behind on these tables, and the third is the readable one nearly always.
  With a yes in 2% it isn't expected to beat the three in a row (-2.5, -7.8 to +1.8, on 52 development tables).
  On the public tables it is expected to lose to a plain model: in development the one model found nothing in Wisconsin's 30 columns, which repeat each other, since 03 keeps a line only where its own slope is proven beside all the others.

  **The rivals,** on the same rows and columns: the plain reference (every column a line), the one model, **the three in a row** (32's search, with its rules), 04 alone with its own choice, Codex's loop of up to four changes with its guard and its own choice, also with the least loss on Validation, and
  **the naive grid**: every ratio form and floor fitted, the best on Validation offered as a column, then 04's grid of every split and form, by its four ways to choose. Nobody is given the planted ratio.
  *Shown beside:* a ridge on every column, and the readable search with it as the plain reference.

  **The tables,** seeds that start with 4141, 1,200 and 5,000 Training rows, Validation a third of that, 4,000 fresh rows, a signal of 20%. Targets: a number, and a yes in 50%, 10% and 2%.
  - *Planted,* 23 plans, 3 a plan, type and size (552). Nine have kinds of rows. Five have a term inside one kind, or two terms: a ratio that bends in one kind of store, a ratio in one kind, a bend in one kind, a bend at a place of its own in each store, a ratio and a bend.
    Five where one model is right. Four are smooth or joint: a product, a hill, a product in one kind of store, and a corner, where three columns must all be high. The grid runs on one table of each plan at 5,000 rows, number and a yes in 50% (46).
  - *Nothing planted,* 75 a type and size (600), and 15 with 4 rows a Unit (120).
  - *Repeated rows,* for the ceiling: 6 plans, 4 rows a profile (72).
  - *Codex's own tables, a block of its own:* its plans layered, hidden, moving, units, drift, proxy and weak, number and a yes in 50%, 6 each (84), its 5,000 rows, seeds of ours. Two of its plans need more than ours can take: "mask" has missing values and is left out. "drift" has a store never seen, which ours takes as it is.
  - *Columns moved about:* 16 tables of 4 plans with 5 more columns, each in three orders.
  - *Public:* diabetes and Wisconsin, that ship with scikit-learn, on the folds and fitting rows of Codex's study 51, 10 repeats.

  **How it is judged.** Percent caught on fresh rows, paired by table, 95% bootstrap interval. *Matches:* wholly above -0.5. *Exceeds:* wholly above 0.
  1. *Honesty.* Any of the three searches serves a shape, a ratio, a split, slopes that vary, or a black box in place of the readable answer, in at most 5% of the 600: met where the whole Wilson interval is. Shown beside: with a line counted too, taken anywhere, and 4 rows a Unit.
  2. *Against the grid* (D34): the readable search at least matches whichever of the four catches most on the 46, with fewer fits and less CPU.
  3. **Does recursion pay?** The readable search exceeds the three in a row over all planted tables. If it only matches or worse, recursion adds nothing. Shown by group of plans, since a gain on the plans made for it alone would say so.
  4. It exceeds 04 alone, Codex's loop, the one model and the plain reference.
  5. *Both* at least matches the readable search, and the black-box one.
  6. *The order and start:* the fixed choice at least matches each of: a ratio first, both orders, lines asked, up to four ratios, a fresh start, its parent alone, one split deep, own models prove. It exceeds one split deep and a start from the parent alone.
  7. *32's rule in the black-box search:* any gain at least matches bars of 0.5, 1 and 1.645.
  8. *0.5 for the set and 1 for the held-back slopes* is taken over 1 and 1 only if it exceeds it without a yes in 2%, and stays within mark 1.
  9. *Moving the columns* changes no table by over 0.5.
  - Codex's tables and the public ones are shown with the same verdicts and are in no mark. Every figure is also given without a yes in 2%. A miss is reported as a miss. A better rule seen afterwards is a lead.
  - *Shown:* fits, boostings and CPU, each search alone and sharing, what is spent under splits that are taken away, how often two searches ask the same rows, true Segments, a split where one model is right, and the log.

  **The performance log** has a row for each model, set and rival on Training, Validation, Confirmation (the first fresh rows, as many as Validation, read by no search) and fresh rows. The two estimates of [45](45-a-performance-log-of-every-model.md) are read on Validation and on Confirmation, by squared loss, for the model the readable search serves.

  **What it can't decide:** a single plan has 3 tables a type and size. Ours were made by us, and the last search was tuned on these plans on other seeds. Not run: missing values, classes, a Split by time, models of more kinds, over 5,000 rows.

- 2026-12-30, **the results.** The Toolbox is unchanged. The main run took 1,428 Studies in 3 hours 14 minutes at two Idle processes, a little over the 3 aimed for. None failed, and no rule, table or mark changed after it was written (`dc85e3d3`).
  Tables: [judged.md](../research/41-tables/judged.md) has the marks, [main.md](../research/41-tables/main.md) each part and plan, [cost.md](../research/41-tables/cost.md), [codex-tables.md](../research/41-tables/codex-tables.md), [public-tables.md](../research/41-tables/public-tables.md),
  [estimates.md](../research/41-tables/estimates.md), [performance.md](../research/41-tables/performance.md) the log summed up, and [after.md](../research/41-tables/after.md) what was read later. [check.md](../research/41-tables/check.md) is a second calculation that shares no code: the same means and counts, and intervals within 0.3 but for the grids'. 20 Studies drawn at random and run again were identical in every value but the seconds.

  **1. The marks.**

  | Mark | Result | |
  |---|---|---|
  | 1. Any of the three finds something in at most 5% of tables with nothing planted | 8/600, 1.3% (0.7 to 2.6). 4 rows a Unit 3/120, 2.5% (0.9 to 7.1) | **met.** Not shown for 4 rows a Unit |
  | 2. At least matches the strongest grid, with less search | +2.4 (0.4 to 5.2) on 46 tables, 589 fits and passes against 91 million, 8.6 CPU seconds against 83 | **met.** It exceeds by the bootstrap, and by Student's t not quite (-0.1 to 4.9) |
  | 3. Exceeds the three in a row | +2.0 (1.3 to 2.8) | **met** |
  | 4. Exceeds 04 alone, Codex's loop, the one model, the plain reference | +3.9 (2.4 to 5.7), +14.3 (12.2 to 16.6), +22.1, +44.8 | **met** |
  | 5. Both kinds at least match either | readable +0.04 (0.00 to 0.10), black-box +33.4 | **met** |
  | 6. The fixed choices at least match the others | for seven of eight. Less both orders: -0.2 (-0.6 to 0.0) | **missed for both orders,** and met there without a yes in 2% |
  | and exceed one split deep, and a start from the parent | +1.2 (0.8 to 1.6), +5.4 (4.3 to 6.6) | **met** |
  | 7. Any gain inside the black-box search at least matches higher bars | +0.02, +0.02 and +0.16 | **met** |
  | 8. 0.5 for the set is taken only if it exceeds 1, without a yes in 2% | +0.6 (0.2 to 1.1), found by any of the three in 9/600, 1.5% (0.8 to 2.8) | **met: taken** |
  | 9. Moving the columns changes nothing | 0.0 in 16 of 16 | **met** |

  **2. Where recursion pays.** Against the three in a row:

  | | Tables | Difference |
  |---|---|---|
  | Kinds of rows | 216 | +2.8 (1.5 to 4.3) |
  | A term inside one kind, or two terms | 120 | +2.7 (0.9 to 4.8) |
  | Smooth or joint | 96 | +1.6 (-0.1 to 3.3) |
  | One model is right | 120 | +0.3 (0.1 to 0.5) |
  | 1,200 rows; 5,000 rows | 276 each | +2.3 (1.3 to 3.4); +1.8 (0.8 to 2.8) |
  | A yes in 2%, 1,200 and 5,000 rows | 69 each | -0.2 (-0.7 to 0.0); +0.2 (-2.6 to 3.3) |

  - One plan carries a third of it: where another column takes over past the middle of a load, 67.9 against 50.6. Without that plan the gain is 1.4 (0.7 to 2.0). It isn't only on the plans made for this ticket (+2.3), but on the 14 older ones too (+1.9).
  - **The weak side: exact Segments.** At 5,000 rows it found them in 75 of 108 tables, 69% (60 to 77), against 84, 78% (69 to 85). A split where one model is right: 4 of 120, against 2. A child's small model makes a needless split look cheap. Asking the lines too mended about half of that in development.
  - Against 04 alone it isn't ahead on kinds of rows (-1.3, -2.9 to +0.3). It wins by its ratios and terms, everywhere else.
  - At 1,200 rows with a yes in 2% nothing works: it caught 5.3, and the three in a row 5.5.

  **3. The three searches.**

  | Caught | Number | A yes in 50% | 10% | 2% |
  |---|---|---|---|---|
  | Readable, 1,200 rows | 91.0 | 80.4 | 67.7 | 5.3 |
  | Black-box, less that | -29 | -38 | -45 | -61 |
  | Readable, 5,000 rows | 98.1 | 96.3 | 94.7 | 75.6 |
  | Black-box, less that | -10 | -14 | -19 | -50 |

  - **What the black-box search asks:** the boosting's own misses, on rows it wasn't fitted on, or a line's. It makes no difference (0.0, -0.1 to +0.1). A line's is the simpler one, and saves the three extra boostings a branch. Growing with boosting cost 7.8 boostings a table at 5,000 rows.
  - **It wants far fewer Segments:** it grew 179 splits and kept 83, against 603 and 426. Splitting gave it 0.7 points (0.4 to 1.1), all on kinds of rows.
  - **The third starts from the first two:** both kinds in every branch either one grew. Starting again from all rows gave the same in development, for a whole search more. It served something else than the readable search in 4 of 552 tables, twice for about 11 points and twice for the worse by 1 or less.
    32's 1 standard error isn't enough for black-box models to replace readable ones by the development tables (-1.2, -2.6 to 0.0). In the main run it made no difference (-0.1, -0.5 to +0.4). 1.645 was kept.
  - **The black-box answer was really the better one** by half a point in 25 of 552, 20 of them at 1,200 rows. These tables are made of lines, bends and rules, which suits the readable models: even the three-way corner, a tree's own shape, went to splits. *Real data may differ: on Wisconsin the black-box search beat the readable one.*
  - **Cost, at 5,000 rows,** on planted tables: readable 452 fits and 137 passes. The other two add 23 fits, 9 passes and 10 boostings. By CPU all three cost 1.2 to 1.4 times the readable one alone, and run apart they would cost about 2.7 times.

  **4. How cost grows.** Doubling the rows about doubles the CPU (2.3, 3.4, 6.0, 11.8 seconds at 1,250 to 10,000), with 350 to 540 fits and passes. Doubling the number columns about triples it (3.3, 9.1, 27.4 at 7, 13 and 25), nearly all for the ratio list, whose pairs grow with the square. The three in a row grow alike and cost a fifth less.

  **5. Codex's own tables** (84, its generator, our seeds), 5,000 rows, number and a yes in 50%, beside ours of the same size and Targets (138):

  | Caught | Ours | Codex's loop | Difference |
  |---|---|---|---|
  | Codex's tables | 95.4 | 92.4 | +3.0 (2.3 to 3.8) |
  | Our tables | 97.2 | 91.4 | +5.8 (4.5 to 7.5) |

  - So on like tables our search is above Codex's figure of about 94, and Codex's loop here is a little under the 94.0 it reported over all its plans. **The 76 over all our tables is low because half have 1,200 rows and half a rare yes,** which Codex's tables don't have.
  - Best: layered, 94.1 against 87.7. Level: units, 96.1 and 96.1. "drift", with a store never seen, 89.1 against 87.2: nothing had to be added for it. "mask" was left out.
  - *Moving the columns* never changed a forecast of ours. Codex's loop moved by over half a point in 9 of 16 tables, up to 39 points, and on average from 90.8 to 82.6.

  **6. The public tables.** Squared loss on held-out rows, 10 repeats:

  | | Diabetes | Wisconsin |
  |---|---|---|
  | Plain, every column, same rows as ours | 3,037 | 0.0208 |
  | Codex's loop | 3,037 | 0.0208 |
  | Codex's guided search (its 51) | 3,109 | 0.0226 |
  | Readable search | 3,108 | **0.103** |
  | Black-box; both | 3,321; 3,104 | 0.031; 0.039 |
  | The average | 5,962 | 0.234 |

  - The plain model beat ours in 9 of 10 repeats and 10 of 10 on the same rows, and with every row in 20 of 20.
  - **Why.** 03 keeps a column only where its own slope is proven beside all the others. Wisconsin's 30 columns repeat each other, so none is, and the one model kept no column at all in 45 of 50 fits. Then the plain reference, which has no ridge, explodes, since the two outcomes are told apart nearly without a miss.
    Made tables don't show this: their columns hardly go together.
  - **A lead, not tried on fresh tables:** with a ridge on every column as the plain reference, Wisconsin's loss falls from 0.103 to 0.0212 and the made tables don't change (-0.1, -0.5 to +0.2). If the ridge also stands first, diabetes falls to 3,044, but made tables lose 2.5 points (1.1 to 4.2), 0.7 without a yes in 2%.

  **7. False finds, lines counted too.** Mark 1 counts what 32 counted: shapes, ratios, splits, slopes that vary, a black box. If a line kept by 03 counts as a find, something is found in 35 of 600, **5.8% (4.2 to 8.0), over the limit,** and in 16 of 120 with 4 rows a Unit, 13.3% (8.4 to 20.6). Nearly all are the one model's lines,
    which Training's 5% alone lets in, and no gain on Validation is asked of them. *A lead:* asking that the served model lose less than the average on Validation leaves 3.8% for the readable search (2.6 to 5.7), and 6.7% with 4 rows a Unit.

  **8. The bar for the set.** 0.5 is ahead without a yes in 2% and behind with it, so over all tables the two aren't told apart (-0.2, -1.4 to +0.6). *A lead:* 0.5 where Training has 100 yeses or more, else 1: +0.5 (0.1 to 0.9) over all tables. No bar for the set (held-back slopes still at 1) did as well as 0.5: +0.8 (0.3 to 1.4), found in 11 of 600.

  **9. The two estimates of signal recovered** (45), for the model the readable search served:

  | Share of the best found, said less true | Number | A yes in 50% | 10% | 2% |
  |---|---|---|---|---|
  | 1,200 rows, on Validation | +5.9 | +12.3 | +23.2 | no use: off by a median of 49 |
  | 1,200 rows, on Confirmation | +5.0 | +11.4 | +10.5 | no use |
  | 5,000 rows, on Validation | +1.5 | +2.3 | +4.0 | +9.4 |
  | 5,000 rows, on Confirmation | +1.2 | +1.7 | +2.9 | +1.6, but off by a median of 8 |

  - It is too high in 8 to 9 tables of 10, but for a rare yes. That was feared: it can't see what every model missed. Confirmation gives the better reading. In single tables 1 in 10 is off by 4 to 8 points at 5,000 rows (31 with a yes in 2%), and by 12 to 53 at 1,200.
  - **Share of the ceiling, from 4 rows a profile,** has little lean (+1 to +5 on Confirmation at 5,000 rows for a number and a yes in 50%), but is loose: off by a median of 9 to 12 points, with intervals about 60 wide. They held the truth in 23 of 24 there. At 1,200 rows they are 130 to 160 wide.
    With a yes in 10% it couldn't tell in 5 of 12 tables at 5,000 rows, and 8 of 12 at 1,200.
  - *Advice to 45:* build the first, read on Confirmation, and say that it is a most and not a middle. Say "can't tell" with under 100 yeses. Show the ceiling only with its interval, as a range, and never as one figure.

  **10. The log,** readable search on fresh rows, at 1,200 and 5,000 rows. A perfect model of a number would have an R² of about 0.20, so a low score here is nearly all there is to have:

  | Target | | Signal recovered |
  |---|---|---|
  | Number | MAE 0.722 and 0.715, R² 0.18 and 0.20 | 91 and 98 |
  | A yes in 50% | AUC 0.66 and 0.68, Brier 0.228 and 0.223, calibration slope 0.94 and 0.98, accuracy 0.62 and 0.63 | 80 and 96 |
  | 10% | AUC 0.71 and 0.74, Brier 0.083 and 0.080, accuracy 0.90, sensitivity at 0.5 only 0.06 and 0.09 | 68 and 95 |
  | 2% | AUC 0.67 and 0.80, Brier 0.019 and 0.018, accuracy 0.98, sensitivity 0.03 and 0.06 | 5 and 76 |

    The black-box one overfits Training far more: a number's R² falls from 0.40 on Training to 0.12 on fresh rows at 1,200 rows, where the readable one falls from 0.20 to 0.18.

  **11. What weakens this.**
  - The tables are made by us, with columns that hardly go together, and the public tables show how much that hides. The search was tuned on the same plans, on other seeds.
  - 46 tables against the grid. A single plan has 24.
  - The black-box kind is one small boosting. Six kinds of forest and boosting were near each other in development, but none was tuned.
  - The second start, the order and "the lines too" were all added to the recursion in development, and the three in a row was left as 32 had it. So the 2.0 is for the whole package.
  - Not run: missing values, classes, a Split by time, over 5,000 rows but for the cost, unseen stores beyond Codex's "drift".

  **12. What the next tickets should know.**
  - **40:** build the search as one that calls itself. The place for a branch, its parent's model as a second start, and growing then pruning are needed. A graph isn't: one split a branch makes a tree. Keep fits by their rows and columns, so that the three searches share them: 12% of branches past the first.
  - **10:** 03's rule that a column must prove its own slope beside all the others drops everything when columns repeat each other. Mend this first, on fresh tables with columns that go together. Ask a gain on Validation of a line too.
  - **13:** a named split enters at step 4, with children that start both ways.
  - **14:** build steps 2 to 6. A split must gain by its own models and by the lines that asked. Running 03 again inside a part didn't cure the needless parts by itself.
  - **15:** the plain reference must be held back by a ridge. The set needs 0.5 standard errors and the held-back slopes 1, with at least 40 of the rarer outcome. A black-box answer needs 1.645 over the readable one. The black-box search may grow on a line's misses.
  - **45:** as in 9. The log's measures were checked against scikit-learn and statsmodels (`check_log.py`).
  - **42 and the graph:** not touched here.

  **For the user:** the figures say build it recursive. Two things are yours. Whether a line counts as a find, since then the limit of 5% is missed. And whether a small gain on made tables is worth more than the simpler way, given that on real tables neither is yet as good as a plain model.

- 2026-12-30, maintainer, **checked.** The main figures were computed again from the raw results by separate code: 2.04 over the three in a row (1.29 to 2.79), 3.89 over 04, 14.3 over Codex's loop, 2.41 over the grid (0.51 to 5.22), and 95.4 against 92.4 on Codex's tables. On the public tables: Wisconsin 0.1030 against 0.0208 for a plain model on the same rows, and
  diabetes 3,108 against 3,037. The black-box search was better than the readable one on Wisconsin (0.031). [51](51-columns-that-repeat-each-other.md) takes the failure up.

# 06 · The tree search as dynamic programming: what holds, what to change, what to measure

Written 2026-12-30 for the planning session, on D64 to D70 and tickets 14, 53, 54 and 55. Nothing in the product, the map, the
decisions or a ticket was changed. The search is in [06-search](06-search/), and the other scripts and their output in `06-scripts`, on branch `claude/research-v07-dp-search-c589e7`; seeds start with 56, made rows only, at
most 100,000.

Each claim is marked **[paper]** (read in the paper), **[theirs]** (measured in 41, 46 or 51), **[here]** (measured by a script of
this report) or **[derived]** (reasoned here, not measured).

## The answer

**Since this was written** (sections 11 to 13, 2026-12-31): ticket 53 measured that the cache saves nothing and the second way
gains nothing, so recommendations 1 and 3 are withdrawn (11.1, 12). A search built here against the answer key was put to a confirming
run on tables it had never seen, with its marks written first. **It isn't the search to build:** it holds its false finds and is level
with 53's search on 46's plans, and it is worse on ticket 01's plans and on real tables (13). What follows is as it was first written.

The design is sound as a way to **reuse work**, and it is not a way to **skip work**. Three things decide whether it comes out right.

1. **Keep evidence in the cache, and never a verdict.** A fit, a trigger's chance and the splits the residuals name depend only on the
   rows and the effects carried in. Whether a branch goes on depends on its depth (D66) and on what it is compared with. Keep the first,
   work the second out again each time it is asked: it costs no fit. Then the answer with the cache is the answer without it, to the
   last digit, which 14 asks for.
2. **Running sums make most child fits free, exactly, for a number Target.** A child is its parent less its sibling to 14 digits, and
   24 places of a split cost one pass **[here]**. This is the largest saving on offer, it changes no answer, and the map doesn't have it.
3. **No bound lets a near-identical Segment be passed over.** The bounds of the decision-tree papers rest on a row costing at most one
   mistake. With a line in each part and the choice made on Validation, every one of them fails **[paper, derived]**. What can be done
   with a near match is to fit its model again on the new rows, which is exact and nearly free with the sums of point 2.

Two more findings change the plan. Writing chains of transforms in one agreed form removes only about four in five of them at three
steps: a billion are left at 80 columns **[here]**, so the cheap score that nominates, and not the cache, is what keeps the search
small. And comparing two ways at every level on the same Validation rows gives luck two chances at the end: the bar of 0.5 standard
errors for the set would need to be about 0.96 to mean what it means now **[derived]**.

## 1. Is the dynamic program well posed?

**Yes for the cutting back, with four conditions. No for the growing, which stays greedy.**

The answer at a branch is the larger of its own model's log likelihood on its Validation rows and the sum of its parts' answers. That
is a sum over rows that fall in one part each, so the best answer for a branch is made of the best answers of its parts. STreeD proves
this is all dynamic programming needs: what a part costs and what it leads to depend on its state alone, a better part never makes a
worse whole, and a limit that a part breaks can't be mended above it (their Theorem 4.6) **[paper]**. Our four conditions:

| Condition | Holds today? | The smallest change |
|---|---|---|
| **A part's answer depends only on its key.** | Not as D67 words it. In the measured search a child's "own search from nothing" reads its parent's table, made columns included (`one.py`, `branch`: `base.table`), so it depends on the way it was reached. | A child's fresh search reads the **raw columns only**, and is kept by its rows alone. Its second start, the parent's effects fitted again, is kept by rows and those effects. The dear part is then shared by every way in, and the part that isn't shared is one fit. |
| **The key names the rows that score it too.** | No. Fits are kept by the Training rows alone. Two rules can cut between two Training values and part the Validation rows differently. | The Segment ID is made from the rows of **every part of the Split**. Fits may be kept by Training rows; scores by both. |
| **The bar doesn't depend on the way in.** | No: D66's bar is 20%, 10%, 5% by depth, and the same rows can be reached at two depths (a split on one column and the yes/no column that hid it is one level; the same two conditions in turn are two). | Keep the trigger's **chance**, and apply the bar when the entry is read. A branch stopped at a strict bar and reached again at a looser one is grown on from where it stopped. |
| **A choice inside needs no margin.** | Yes: inside, any gain on Validation is enough (D55). A margin in standard errors doesn't add up over parts, since errors add as squares. | Keep it so. The margins stay at the end, outside the recursion. |

**What can't be put in the recursion: "false finds within 5% over the whole table."** It is a limit on the whole tree, like the
fairness limits STreeD shows are not separable **[paper]**. It has to be held by the gates on the way down and by the proof at the end,
as now.

**What D66's bars come to [derived].** With nothing planted, a second-level branch exists only if the first split passed by luck. The
expected number of false triggers is 0.2 at the first level, 2 x 0.2 x 0.1 = 0.04 at the second and 0.004 at the third, before
Validation removes about half. Below a true split it is 0.2 a level (two parts at 10%, four at 5%). So the halving keeps the count of
false triggers level at each depth of a real tree. It is a reasonable rule, and it wasn't chosen by measurement.

**Two ways at a level double the looks [derived].** Each way that gets through its Training gate is then judged on the same Validation
rows, and the better is kept. If the two were independent, the chance that the better of two clears 0.5 standard errors by luck is
1 - 0.69² = 52%, against 31% for one. To hold 31% the bar would be 0.96 (1.20 for three ways). They aren't independent, so the true
figure is between 0.5 and 0.96. 53 is counting false finds for "both ways grown"; if they rise, this is why, and the mend is the bar at
the end and not the gates.

**It is the best of what was offered** (D70), and the papers say how much that costs. Optimal trees beat greedy ones by 1.0 to 1.6
points of accuracy on real tables, and by nothing under 250 rows; with linear models in the leaves the authors call the difference
small **[paper: van der Linden 2024, van den Bos 2024]**. The exception is where no single step shows anything, as with parity: there a
search that looks at one step is at 50% and one that looks at enough steps is right **[paper: Blanc 2023, Theorem 2]**. That is 46's
finding in another's words.

## 2. Prior work, read in full

D70's note was written from abstracts. Corrections first, then what carries over.

| D70 says | What the papers say |
|---|---|
| "DL8.5, GOSDT and MurTree ... keep solved parts by their rows" | **DL8.5 keeps them by the conditions on the way in,** as a set: two orders of the same conditions meet, two rules that reach the same rows don't. It dropped keys by rows because they are hard to combine with a limit on depth. GOSDT keeps by rows. MurTree offers both and takes rows by default. STreeD keeps by rows **except where a part's cost depends on what was done above**, where it keeps by the way in: "dataset caching cannot handle context-dependent tasks". Ours is such a task whenever effects are carried in. |
| "An answer for one set of rows limits what a nearly equal set can come to" | True for counting mistakes. OSDT F.1 and GOSDT B.10: two trees that treat a share ω of rows differently differ by at most ω. MurTree Prop. 9: the best for the new rows is at least the best for the old, less the rows that left. **Each rests on a row costing at most one.** MurTree says its similarity bound is "not applicable to regression in its current form". |
| "STreeD's authors say when it holds: not where a part depends on what was done above it" | More exactly: it holds if what was done above is **in the state**. They put it there. D70 already does. |
| "No bound carries over as it is" | Confirmed, and it is stronger than that for Validation: see below. |

**The closest prior work isn't in D70:** van den Bos, van der Linden and Demirović (ICML 2024) search optimal regression trees with a
linear model in each leaf. For one column a leaf they fit from running sums (n, the sum of y, the sum of y², the sum of x, the sum of x², the sum of xy) and solve two levels at once
from sums over pairs of yes/no columns. For many columns a leaf they found no such breakdown and call it "an open challenge"; their
code turns the look-ahead off there. They split only on columns cut beforehand, and report rows scaling in a line and columns
exponentially **[paper]**.

**What carries over to a loss summed over rows with a fitted model in each part:**

| Bound | Training loss | Validation loss | Use to us |
|---|---|---|---|
| Fewer rows never cost more (so a part's best is a floor for a larger set's) | Holds, if no fewest-rows rule is broken **[derived]** | **Fails**: fewer Training rows change the model, and Validation can go either way | None for choosing |
| k rows differ, so the answers differ by at most k x the most a row can cost | Holds only if forecasts are clipped to the range of the Target; then a row costs at most about (range)² **[derived]** | Fails | None: a range of 6 standard deviations makes one row worth 36 units, and a split is taken for a gain of 10 to 50 |
| Rows with the same Predictors can't be told apart (pure error) | Holds for any model: the loss is at least the spread within such rows | Holds, on Validation rows | A stop: nothing more can be found in a branch already at its pure error. Only with repeated rows, as 45's ceiling |
| Two levels at once from sums over pairs | Holds for sums | The sums of Validation rows give its loss too | **Yes**: see 4 and ticket 58 |
| k-means bound (OSRT) | Constant leaves only | No | None |

**So, plainly: no bound from this literature allows a Segment to be passed over because it is like another.** The reason is not that
the papers stop short. A model fitted on other rows may do better or worse on Validation, by an amount no count of rows limits.

**Beyond trees.** MOB and conditional inference trees decide whether and where to split by a test on the parent's fit alone, corrected
for the number of columns, which is what 04's trigger does; neither tightens with depth, and MOB's authors warn that at very large
tables "even tiny" differences pass **[paper]**, which speaks for D66. AND/OR search (AO\*, Branches) is exact with any order of work
only where a true bound exists **[paper]**; we have none, so the order of work decides only what a limit cuts off. Symbolic regression
is in 3.

## 3. Steps that commute on combined transforms

**A canonical form, by rules each checked on made rows [here: `commute.py`].** Write a made column as its value up to a line, since the
model fitted on top can't tell `v` from `a·v + b`. Apply these until nothing changes:

1. **Drop the outermost scale and shift, and the sign.**
2. **Products, ratios, powers and roots of positive columns are one monomial,** a list of exponents: `(x·y)² = x²·y²`, a root of a
   square is the column. A scale inside is absorbed.
3. **The log of a monomial is a sum of logs** with those exponents, so `log(x·y)`, `log(x/y)`, `log √x` and `log x²` add nothing to a
   model that holds `log x` and `log y`. As one column they are a model with fewer constants, and are kept as such.
4. **A shift inside a log, a root, a power or a ratio stays,** with its size: `log(x + c)` is not a line of `log x`. This is the floor
   of 28's ratio forms. A shift before a sum, a difference, a rank or a break is absorbed.
5. **A sum or difference as the last step adds nothing** beside its two columns. It counts only inside something: `log(x + y)`, a
   break in `x - y`, `(x - y)²`.
6. **A rank swallows every step before it that only rises:** the rank of `log x`, `√x`, `x²`, `3.7x` or `x + 1.3` is the rank of `x`.
   Nothing after a rank folds into it.
7. **A break commutes with every rising step, if it is written as a floor** (`max(x, t)`) with its place carried along:
   `break(g(x))` is `g(floor(x))` up to a line, for log, root, square, scale and shift alike. "What is past the place, then the root"
   is another thing: it holds a shift, and rule 4 keeps it. The break the other way round adds nothing beside `x` and the break.

| Pair | Verdict [here] |
|---|---|
| scale with any step; shift with rank, break, sum or difference; root with square | the same, or a line apart |
| log, root or square with a floor at a break | a line apart, with the place moved |
| root or square over a product or a ratio | the same as the product or ratio of the roots or squares |
| log over a product or ratio | a line in `log x` and `log y`, and never `log(x)·y` |
| shift with log, root, square or ratio; log with square; any step with rank after it; break (as a hinge) with log, root or square | never |
| rank, break or floor over a product, ratio, sum or difference | never |

**How many are left [here: `chains.py`].** A chain starts at a column and takes k steps, each one of seven on its value or one of five
with another column, at fixed sizes: `d·(7 + 5d)^k` chains. Each was worked out on 97 made rows and counted as one with every chain a
line apart. Counts for 1 to 5 columns fix a polynomial in d, which gives the count at 6 exactly for one and two steps and within 0.1%
for three.

| Steps | Columns | Naive | Different, up to a line | Of those, new and beyond a line in the columns | Naive over different |
|---|---|---|---|---|---|
| 1 | 10; 40; 80 | 570; 8,280; 32,560 | 285; 4,140; 16,280 | 185; 2,540; 9,880 | 2.0 |
| 2 | 10; 40; 80 | 32,490; 1.71 million; 13.3 million | 10,410; 518,000; 3.95 million | 9,285; 468,000; 3.58 million | 3.1; 3.3; 3.4 |
| 3 | 10; 40; 80 | 1.85 million; 355 million; 5.39 billion | 402,000; 71.0 million; 1.06 billion | 384,000; 69.4 million; 1.04 billion | 4.6; 5.0; 5.1 |

About six chains in ten were dropped before counting because a log or a root met a value it can't take. The fixed sizes matter: with
several floors or places a step, the kept ones multiply where rule 4 or 7 keeps the size.

**What this means.** Merging equal chains is worth a factor of 2 to 5, and the count still grows as `d^(k+1)`. Exhaustive symbolic
regression finds the same: of 5.2 million valid trees, 134,000 are different equations, and the authors add that their algebra "fails to
find duplicates in many situations" **[paper: Bartlett 2023]**; another count finds 50 trees to a different expression at length 10
**[paper: Kronberger 2024]**. Equality saturation costs 178 ms an expression, which its authors call too slow to run on each
**[paper: de França 2023]**. OpenFE merges made columns only where their values are exactly equal **[paper]**.

**So for 14: the key for a made column is its values, and the canonical form is its name.** Put the column on a standard scale with a
fixed sign on the branch's own rows and hash it at a set precision (compare within a tolerance, since rounding alone misses pairs at a
cell's edge). That catches every equal pair, those the rules miss and those true only in this data (`x² = x` for a yes/no column). The
rules are used earlier and for free: never *make* what rule 3, 5 or 6 says is nothing new. Two cautions. With a ridge, a line apart is
the same model only if the column is put on a standard scale first, as 51 does. And two columns being different doesn't mean a column
is new: `x + y` is new as a column and nothing new beside `x` and `y`, which needs a check against the model's columns, not a hash.

## 4. Caching

**The key.** `(Segment ID, effects carried in as a sorted set of their names, kinds of model allowed)`.

- *The ID* is a 16-byte hash of the row positions, over every part of the Split. At 100,000 rows a Segment of a third of them takes
  0.4 ms, and time doubles with rows **[here]**; a whole level of a tree is one pass over the table.
  **The measured search keys by the row mask itself (`rows.tobytes()`), one byte a row: at a million rows a thousand keys are a
  gigabyte. The product must key by the hash.**
- *An effect's name* is its canonical form of 3, so two orders of the same effects, and two spellings of one, meet.

**What an entry holds.** Evidence only: the fitted model's number, constants and scores on each part; the trigger's chance; the splits
named, with their scores; the two starts and which won; and the sums below. Not a verdict, and no fitted model or forecast (D68).
A second table says which keys were reached by which orders, as counts: D70 asks for the orders, and a list of every order grows
without limit where two counts answer the question it is for (which came first, and how often another order stopped early).

**Exact and near matches.** Exact: read the entry. Near: there is no bound (2), so nothing is passed over. The near one's model can be
fitted again on the new rows from its sums, less and plus the rows that differ, and the trigger asked once. That is 54's "its effects
fitted again", and it is the only near use I can defend.

**What evicts.** Nothing during one Target's search, if sums are dropped once a branch's parts are made (a child needs its parent's sums
once). Entries are a kilobyte each without them.

**Memory at a million rows, by arithmetic [derived], for p columns in a branch's model:**

| Held | Bytes | At a million rows |
|---|---|---|
| Row positions of the Segments of one level (they share out the rows) | 4 a row | 4 MB a level, a way |
| The sums of a branch, Training and Validation: p(p+1)/2 + p + 2 numbers each | 8 each | p = 40: 14 kB. p = 100: 82 kB. A thousand open branches at p = 100: 82 MB |
| A profile (D69), 80 columns x 30 forms, 4 bytes | 10 kB | 10 MB a thousand Segments |
| Packed marks of a Segment, for likeness | 1 bit a row | 125 kB each: 125 MB a thousand. Keep them only for Segments near in size |
| **The branch's own table of columns** | 8 a value | **p = 40: 320 MB. This, and not the cache, is what meets the limit.** Hold it at 4 bytes, or a block of rows at a time |

Likeness of two Segments from packed marks took 0.06 ms at 100,000 rows, and from sorted positions 1 ms **[here]**; both grow with
rows. Against a thousand searched Segments of a million rows that is under a second by marks. The share of rows and the cosine of rows
gave 0.9975 and 0.9987 for the same pair: for sets near in size the cosine is `2s/(1+s)` of the share `s`, one figure in two dresses.

**Sums that make a child nearly free [here: `gram.py`].**

- *A number Target.* A held-back line needs only X'X, X'y, y'y and n of its rows, and they add up over rows. A child from its parent
  less its sibling agreed with a fit on its own rows to 14 digits (slopes within 3e-14) at 20,000 to 80,000 rows and 12 or 24 columns.
  All 24 places of a split along a column, from running sums, agreed to 14 digits, in a tenth of the time of fitting each (0.016
  against 0.14 seconds at 80,000 rows). The loss on Validation comes from the Validation rows' sums the same way, so cutting back
  reads no row. A new made column costs one pass over the branch's rows to add its row and column of sums.
- *A yes/no Target* has no such sums. From the parent's fit, **one** Newton step in each child caught 94 to 100% of what a split gains
  (median; the least was 88%), and **two** steps 99.8% or more in every one of 180 tables, with a yes in 50%, 10% and 2% of 5,000 rows.
  The sums a step needs add up over rows at the parent's fit. So: rank splits by one step, as MOB ranks by the parent's fit alone
  **[paper]**, and fit to convergence only what is taken (the rule that a fit stops by converging stands).
- *What it buys.* Five folds of Training, which 51 uses to say how many columns, become five subtractions for a number Target. Every
  choice inside the search could be judged on rows left out of the fit at no fit's cost, which would leave Validation for the end.
  That last is a new direction (7), not a recommendation yet.
- *Limits.* Subtraction loses digits where a child is a tiny share of a huge parent: centre columns once on all rows, and fit a part of
  under about 1% of its parent directly. Shapes whose places are learned (03) need their own columns in the sums.

## 5. Order

**Order matters only where gains don't add [here: `order.py`].** Forty made tables a pair, 5,000 rows, gains in twice the log
likelihood on Training:

| Pair of effects offered | Alone | Together | Together less the sum | Two orders end in another set |
|---|---|---|---|---|
| In different columns | 172; 192 | 371 | +5 (-1 to 14) | 0 of 40 |
| Near copies of one effect | 423; 408 | 425 | -406 | 37 of 40: whichever came first |
| Two bends that count by their gap | 9; 262 | 1,109 | +834 | 10 of 40: one order stops early |
| Flags that count only together, each offered alone | 0.5; 0.6 | 1.7 | 0 | no order finds it |

So there are three cases, and one cheap test tells them apart: fit the best few offers together as well as alone. With sums that is a
solve each. *They add:* take a fixed order and keep one entry. *Less than the sum:* they stand in for each other; either will do, and
the Report should say that the other was as good. *More than the sum:* this is where one order stops early, and the only place where
keeping both ways is worth its fits. The last row is not an order at all: no sequence of single offers finds it, and it needs a move
that looks at two columns at once (53's flags, and ticket 58).

**How to find the fruitful order.** Not by a beam: two splits a branch lost 0.2 points for twice the fits **[theirs: 41]**. Not by
best-first with a bound: there is none (2). A fixed order (effects until nothing more is asked, then a split) with a second way only
where the test above, or the two models' residuals naming different splits, says the ways can differ. 41's "both ways" gained +0.2
(0.0 to 0.6) with one ratio a branch, and 53 is measuring it again; this is the arm that could keep most of whatever it finds for a
part of its cost.

## 6. Better experiments

**Sample sizes, from the spread in 41 and 46 [derived from theirs].** A paired difference between two designs that mostly agree has a
standard deviation near 3.6 points (41's "both orders": an interval of 0.6 on 552 tables). Between designs that differ in kind it is
near 9 (41's recursion), and on 46's hard tables 35 points a table.

| To show | Spread | Tables |
|---|---|---|
| "At least matches" (interval within 0.5) between near-equal designs | 3.6 | about 200 |
| The same between designs that differ in kind | 9 | about 1,250 |
| A gain of 2 points, four times in five | 9 | about 160 |
| A gain of 2 points on hard tables | 20 to 35 | 800 to 2,400: use the failure log's count of mended failures instead |
| "The served model is the same in 99% of tables" | | 300 with none differing gives a lower end of 98.7% |

So "at least matches" can be settled only between designs that are nearly the same. For a cache or a stand-in, the right mark is
**how often the served model is identical**, which needs no interval on points at all.

**54, rewritten.** Drop the reading (done in 2: no bound), the cosine of rows (4: the share in other dress), 0.8, and passing over
without a fit. Three steps, each able to end it:

1. *From 53's trail, no new run.* For each Segment past the first level, the share of rows with the nearest earlier one. **Marks
   written first:** the count at exactly 1 is what the cache saves; if under 5% lie from 0.9 up to 1, stop, and the cut-off stays 1.
   I expect this to end it for places on 04's grid of 24, where neighbours are 0.92 apart at most, and to leave only breaks placed
   exactly and columns that are near copies.
2. *If not:* at 0.98, 0.95 and 0.9, the near one's model fitted again on the new rows stands in for a search. 300 planted tables of
   46's open plans and 01's nested ones, 600 with nothing planted. **Marks:** the served model identical in 99% (lower end 97%), no
   table of the failure log goes from right to failed, fits saved over 10%. Kill after the first 100 if over 3 differ.
3. *The rarer outcome:* the same with likeness taken as the lower of all rows' and the rarer outcome's.

**55, rewritten.** Its third use is the valuable one and needs no likeness: "each site tips at twice its usual volume" is one made
column, **the value over its own Segment's usual value**, offered to the all-rows search like any ratio. If the model with it beats the
set of Segments by the rule that already prefers the simpler, the shorter answer is served.

1. *First, can a profile be trusted at the size where borrowing pays?* Halve one Segment's Training rows at random and take the cosine
   of the two halves' profiles; set it beside pairs with different rules. 100 pairs each at 100, 200, 400 and 1,600 rows, minutes of
   work. **Mark:** if halves of one Segment can't be told from different rules four times in five at 400 rows, uses 1 and 2 stop here.
2. *The made column,* on the tables 55 lists, against the search as it is: 160 planted tables for a gain of 2 points, 400 with nothing
   planted, and the count of Segments in what is served.
3. *Order and start,* only if 1 passes, and only on Segments of 100 to 400 rows.
4. *A Segment never seen* stays as written.

**14's order, rewritten.** Take arms 1 to 3 from 53's results and run only what is new:

- *Arms:* (1) whichever is worth more, today's; (2) effects until none is asked, then a split; (3) both ways at every level;
  (4) both ways only where they can differ (5). For (3) and (4), the bar for the set at 0.5 and at 0.96.
- *Marks, before:* (4) at least matches (3), on 250 tables, with under 60% of its fits. No arm serves something in over 5% of 600
  empty tables, the whole interval. **Kill:** if 53 shows (3) no better than (1) by 0.5 at the upper end of its interval, the two ways
  are dropped for (2) or (1), whichever 53 has ahead, and D67 stays provisional as written.
- *The cache:* the same 250 tables with and without it, the served model identical in every one, and the share of fits read from it.

## 7. New directions

| Direction | Buys | Costs | False finds | Where |
|---|---|---|---|---|
| **Sums for child fits** (4) | Splits, places, folds and Validation losses without reading rows again, exactly | A module of sums; digits lost for tiny parts | None: the same numbers | Ticket 56, before 14 |
| **Gains that add** (5) | Two ways only where they can differ; a sentence for the Report where two effects stand in for each other | A joint fit of the best few offers | Fewer looks than both ways everywhere | Ticket 57, after 53 |
| **Two columns at once, for every pair** (2) | Parity and effects in one corner, the largest group in the failure log (59 of 89 parity tables failed, 36 never proposed) without a cap on pairs | Three matrix products of n x m² for m flags: about a second at a million rows and 80 flags, and one more set for each driving column | Many pairs: the trigger must count them, as MOB counts columns | Ticket 58, if 53's capped search leaves failures |
| **Inner choices on rows left out of Training** | Validation is read once, at the cutting back, so two ways no longer spend it | Free for a number Target with sums; five times the fits for yes/no | Lower | A lead for 56's Comments. It changes "chosen on Validation", so it is the user's |
| **A bar by share of rows, not by depth** | The same bar for the same rows however reached; the bars of any level sum to the first level's | A part of 2% of rows would need a chance under 0.4% | Held by construction | A lead only. With the chance kept (1), D66's rule already works with the cache |
| **Stop at pure error** | A branch whose loss is at the spread of its repeated rows asks nothing more | Needs repeated rows | None | A line in 45 |

## 8. Depth: what guards it, and how it is reused

Added 2026-12-30 at the user's word: "The branch factor of 2 I'm imposing is meant to create a depth limiting guard ... we need to
think of a way to limit depth or reuse depth on one segment in to another segment. I feel like this could still have a terrible worst
case scenario but the bones are there." All of it is **[derived]** but where marked; nothing here was run in the search.

**In short.** The bones hold. The factor of 2 guards depth where it means *two parts a split*, because parts run out of rows. Where it
means *two ways a level* it does the opposite: it doubles the work at each level. Three rules turn the worst case from the square of
the rows into rows times depth, and each is a sentence a Report can say.

### The planning session's notes, checked

1. *Two depths:* right, with one correction. Split depth is at most log2(n/400) only for even splits. A split that peels 400 rows off
   each time could go 2,500 deep at a million rows on rows alone. What stops it is D66's bar together with how the chance is worked
   out: it is `(1 + draws that beat it) / (1 + 999)` (`segments.py`, `clues`), so it can never be under 1 in 1,000. The bar is 20%
   at the first split and halves, and falls under 1 in 1,000 at the ninth. **So no path holds more than 8 splits, today, by
   accident.** It should be a rule that is written down.
2. *The worst case:* right. `W(n) = 1 + 4·W(n/2)` is `(4^(L+1) - 1)/3` for L levels: the square of n/400. The factor of 2 alone doesn't
   guard.
3. *Cost seen in practice:* 22,719 to 89,759 checks from 40 to 80 columns is 3.95 times, the square of the columns, as it must be for
   pairs. That, and not the number of branches, is the cost that bites first.

### Three worst cases

L is the most splits along a path: `log2(n/400)` for even splits, and never over 8 by the bar. "Table reads" is how many times a
row is read by one scan of a level: a scan of one branch reads its own rows, and the branches of one way at one level share out the
rows.

| Design | Branches | Table reads, a scan | 5,000 rows (L = 3) | 50,000 (L = 6) | A million (L = 8 by the bar; 11 on rows alone) |
|---|---|---|---|---|---|
| One way | `2^(L+1) - 1` | `L + 1` | 15; 4 | 127; 7 | 511; 9 (4,095; 12) |
| **One departure a path** | `L·2^(L+1) + 1` | `(L+1)(L+2)/2` | 49; 10 | 769; 28 | **4,097; 45** (45,057; 78) |
| Two ways everywhere (D67) | `(4^(L+1) - 1)/3` | `2^(L+1) - 1` | 85; 15 | 5,461; 127 | 87,381; 511 (5.6 million; 4,095) |

What each needs:

- *All three:* a part has at least the fewest rows, and a split makes two parts. More parts at once only lower L.
- *The figures for L = log2(n/400):* even splits. For uneven ones the count of branches of one way is still at most `2n/400 - 1`, and
  L is then held by the bar.
- *L of 8 at most:* D66's halving, and a chance read from 999 draws.
- *The middle row:* along any path from the first branch down, the second way is grown at most once, and below it the search goes one
  way. For k departures a path the count grows like L to the power k, and not 2 to the power L.
- *None of them counts the cache.* It provably removes work only where both ways name the same split: the departure's parts are then
  the usual way's rows, every search from raw columns is read from the cache, and the departure costs one fit a branch.

**A scan is what costs.** One round at one branch looks at every pair of columns in every form: `F·(d²/2 + c·d)` made columns for d
columns, F forms a pair and c columns made before, each read down the branch's rows. At 80 columns and 29 forms that is about 110,000
columns a table read. A branch makes one scan for each made column it takes and one more that finds nothing. So the worst case in
scans is the table reads above times one more than the made columns allowed along a path.

**What is likely, and not only possible.** Where one model is right, the trigger opens a split with at most the bar's chance. One way
grows 0.2 + 0.04 + ... , about a quarter of a false split a table. Two ways everywhere grow at most about 0.6, and one departure a
path about 0.5, before Validation takes most of them away. 41 saw the same thinning with real Segments: 204 second splits, 49 third
and 13 deeper **[theirs]**, and 53's growth runs a median of one split **[the planning session's note]**. So the bars guard the
*expected* size already, and it is small. The rules below are for the worst case, where every gate opens: a table with many real
Segments and many real effects.

### The smallest set of rules

1. **Rows.** A part has the fewest rows for a Segment, and the fewest of the rarer outcome. *(As now.)*
2. **Each further split along a path must pass at half the chance of the one before,** and a chance is read from 999 draws. So a path
   holds at most 8 splits, and the Report says: "No ninth split was looked for: it would need a chance under 1 in 1,280, finer than
   the 999 draws can show." *(D66, with its consequence written down.)*
3. **Each further made column along a path must pass at half the chance of the one before,** inherited ones counted. With today's
   level of 3% and 999 draws that is 5 made columns in any one model. **Measure first:** it is the rule most likely to cost, on 46's
   "several at once" with four and six effects. The milder form is the level over the count (3%, 1.5%, 1%, ...), which allows 30.
4. **A made column is at most three steps long.** This is a rule of the menu, like "a split is on one column", and not a limit on
   time. It is where the count of chains explodes (3: 16,000, 4 million and a billion at 80 columns), and 46's deepest planted
   relation is three deep.
5. **The second way is grown at most once along a path, and only where the ways can differ** (5: the two models' residuals name
   different splits, or the best offers are worth more together than apart).

**Does the factor of 2 stay?** Yes, in two places, and it goes from a third. It stays as *two parts a split*, which is what makes
depth run out of rows. It stays as *two kinds of step at every branch*, an effect on the same rows or a split, each with its own gate,
so neither has to outscore the other to be tried. It goes as *both grown at every level*: that is the 4 in `4^L`.

**Wording for 14,** to add under "Two ways at a level":

> - *Depth has three guards, and each is said in the Report where it stopped something.* A part keeps the fewest rows. Each further
>   split along a path, and each further made column along a path, must pass at half the chance of the one before; a chance is read
>   from 999 draws, so a path holds at most 8 splits. A made column is at most three steps long.
> - *The second way is grown at most once along a path,* where the ways can differ, and one way below it. The Run log says where it was
>   grown, and where it would have been and wasn't.
> - *Done when:* with every gate forced open on a made table, the branches grown are at most `L·2^(L+1) + 1` for L levels, and the rows
>   read by one scan at most `(L+1)(L+2)/2` tables. A ninth split in a row and a fourth step in a chain are refused, with the sentence
>   the Report says.

### Depth reused between Segments

**The idea, and where it already exists.** A chain that proved itself in one Segment is offered by its canonical name to another as one
step, its numbers (the place of a break, a floor, the slope) learned again on the new rows. Two cases are already built: a child starts
from its parent's effects fitted again, and the cache returns the same rows whole. What is new is the offer **between Segments that
share no row**: a sibling, a cousin, another of the user's categories.

**The test that keeps it honest.**

- *Segments that share no row.* The offer was chosen without sight of the new Segment's rows, so there it is a guess made beforehand,
  and one test, not the best of 110,000. It must pass the Segment's own gate on its own Training rows at the level **divided by the
  number of offers made to that Segment**, and then gain on its Validation rows as any effect must. Passing is a replication, and
  worth a sentence: "the same rule holds in 7 of 9 sites".
- *Segments that overlap, or one inside the other.* The rows that chose the chain are among the rows that would judge it. No discount:
  between a parent and its part the second start stands as measured (41), and between overlapping Segments of two ways nothing is
  offered. Whether two Segments share a row is one pass over their packed marks (4).
- *It adds an offer and takes none away.* The Segment's own scan still runs, so nothing is lost if the library is wrong. What is saved
  is depth: a three-step chain costs three rounds once, and one look in every other Segment.

**What it is worth is in doubt.** Effects that hold for all the rows are found before the split and inherited. The library pays only
for an effect found *below* a split, in one part, that also holds in a part elsewhere: two of three kinds of store, or sites the user
named, which 13 searches apart.

**The cheapest experiment that could kill it,** from 53's trail and no new run: among served sets with two or more Segments, how often
does a made column of one Segment, by its canonical name, also stand in another that isn't its parent or its part? **Mark, before:**
under 1 set in 10, and it is dropped. If it passes, it joins 55 as below.

**For 55, add to Measure:**

> - **A chain found in one Segment, offered to the others** ([research 06](../research/06-dynamic-programming-search.md#8-depth-what-guards-it-and-how-it-is-reused)).
>   First, from 53's trail: how often a made column of one Segment stands in another that shares no row with it. Under 1 served set in
>   10, stop. Else, on the tables below: each Segment is offered the chains kept elsewhere, its numbers learned again, at the gate's
>   level over the number of offers. Rounds and scans saved, percent caught, and false finds on tables where the sites follow different
>   rules. Nothing is offered between Segments that share a row.

### What these limits would miss, by the kinds of table in the failure log

| Kind (46) | Failed | Would the limits lose more? |
|---|---|---|
| Parity: flags or numbers that count only together | 59 of 89 | No. No order or depth finds it; it needs a move on two columns at once (58) |
| Product, and rate, one to three deep | 54 of 72, 32 of 70 | No at three steps. A fourth step is refused, and none is planted. A weak third step at 1,200 rows could miss the halved chance |
| Several at once: two, four and six effects | 53 of 64 | **Here, if anywhere.** Rule 3 allows 5 made columns a model. Six effects that are all joined columns lose the sixth |
| A break that moves with a shift | 31 of 68 | No: its Segments were never named, which is the trigger's and not depth's |
| A split inside a split, each hidden by an effect | (01's nested plans; 46's are sealed) | **One departure a path loses the second.** How often a path needs two is read from 53's trail: paths where the served tree took the second way twice |
| Many real Segments, such as 300 stores by the data | none planted | A ninth level isn't looked for. 300 stores are 8 levels and a little, so the last few would stay joined. The user's named column (13) isn't bound by this |
| Close columns, column order, missing, failing meter | 14, 20, 8 and 48 | No |

### What I couldn't settle about depth

- Whether rule 3 costs on "several at once", and whether a path ever needs two departures. Both can be read from 53's results once
  its ticket says they are final; I haven't read them.
- The worst case in *fits* for 03's shapes inside a branch: I counted scans and branches, and took a branch's own fits as bounded by
  its rounds.
- The bars are 999 draws deep by an accident of the code. If the draws are ever raised, rule 2 needs a stated depth in their place.

## 9. Has the work been done? D72 checked, and one design

Added 2026-12-30 on the user's comment: "pruning the best steps doesn't necessarily mean the downstream steps won't have better
results. Is there a way to structure our tests that ensures higher signal recovery on every step of the node? Maybe we can search
along segments and reuse best calculations from cached steps based on cosine similarity scores threshold to ensure we 'did the work'
that can be done on a given segment?" It answers the planning session's six questions on D72 and ticket 57 as they stand on
`plan/v0.7` at `3df90c2c`. 53's ticket is still open, so its results are unread.

**In short.** The claim in D72 is right for one further column, a number Target and no hold-back, and I checked it. But the test it
describes is not new: it is what 28's gate, 03's test and 04's trigger already ask, each of its own kind of offer. Its worth is as
the **reason a branch stops**, said in one sentence, and as the **evidence that opens a second way**. I still stand by once a path,
as a backstop that should seldom bind once the second way is opened by evidence. Looking again and judging later can be had without
a new way to blow up, if they are done inside the branch and never as routes of their own.

### 1. Is the claim right? [here: `left.py`]

| Case | What holds | Honest wording |
|---|---|---|
| A number Target, a line with no hold-back, one further column | **Exact.** The cosine squared was 0.071254 and so was the share of the loss the column removed, to 16 digits | "the share of what is left that this one column would explain, on Training" |
| With a ridge | Not the plain cosine. With a ridge of 1 it said 0.0844 where the true share of the held-back loss was 0.0805 at 400 rows, and 0.07125 against 0.07091 at 4,000. With a ridge of 30 it said 0.077 against 0.029. The exact figure comes from the ridge's own sums: `(z'My)² / (z'Mz · y'My)`, with `M = I - X(X'X + ridge)⁻¹X'` | "about, and within a twentieth of it at a ridge of 1 and 400 rows". Or use the exact form, which costs the same |
| An effect that bends, its place learned | An offer is a family. The best of 9 places gave 0.01406 and the best of 181 gave 0.01424 | "the best of the places looked at". The family's best is a little more, and it spends two constants |
| Two columns that count together | **No bound.** Each alone 0.0001 and 0.026, together 0.081 | "no *one* column". The largest cosine says nothing of pairs |
| A split | **No bound.** A split is every column again for a part. The best single column gave 0.0055 and the split 0.0156 | The split's own statistic is the share explained by all its columns at once, which is what 04's trigger reads |
| Weights | Exact, with each row's weight in the sums | as the first row |
| Whole Units | The share is the same arithmetic. What "luck gives" is not: it must be drawn by Unit. 41 found something in 13.3% of empty tables with 4 rows a Unit, against 5.8% **[theirs]** | "than luck gives, a Unit at a time" |
| A yes/no Target | No exact share. The score test from the model's own chances came to 97 to 100% of what a fit gains for one column, at a yes in 50%, 10% and 2%, from no effect to a strong one (30 tables each) | "the score test: right about whether something is there, and within about 3% of how much" |

Two more limits on the wording, neither a fault in the arithmetic:

- It is a statement about **Training**. What a step is worth on new rows can't be bounded by anything (2).
- It is a statement about **what was offered**. In 46, 57% of the failures were never offered. "The work is done" must read "nothing we
  can try explains more of what is left than luck would", as 57 already has it.

**It is the gates, read together.** 28's gate takes every joined column less what the design says of it and sets the largest fall
beside 999 draws; 04's trigger does the same for a slope that differs; 03 for a shape. Each already counts every offer of its kind. So
a branch where all three are shut *has* passed D72's test. What D72 adds is to say so, and to look at the branches that stopped
**with a gate still open**: the best offer was fitted, Validation turned it down, and the search stopped (`one.py`, `terms`: `break`).
Those are the branches where work was left, and their count is the first thing to measure (6).

### 2. Does it pull against once a path?

**The fear is real in four forms, and each has a mend that stays inside the branch.**

| A step's worth shows later because | Mend | New routes? |
|---|---|---|
| The best offer was turned down on Validation, and the next best would have passed | Try the next few of the short list | None |
| Two offers count only together | Fit the best four in pairs, where the sums say together is worth more than apart | None |
| An early step is idle once a later one is in | Drop it, if the model is no worse on Validation without it | None |
| A split pays only with what is below it | Grown before it is judged, as now (D55) | None: the other choice is to stop |
| An effect taken on all rows hides the split that should have come first | **The second way.** This is the only one that needs it | One, which is what once a path counts |

**"Judging an effect later" is the one to be careful with.** If an effect that hasn't paid is carried down as its own route, every
such effect doubles the routes below it, because the model with it and the model without it name their own splits. That is the
`4^L` again by another door. The form that doesn't blow up: an unpaid effect is judged **together with the next step taken at the same
branch**, as a pair, and is dropped there if the pair doesn't pay. One step ahead is a pair, two is a triple, and it never leaves the
branch.

**Looking again is mostly free already.** Every round scans every offer against what is now left, so an offer turned down in round one
is scored again in round two with no extra work. What is new is *fitting* it again, and that is one fit.

**The worst case with all of it in.** Branches and table reads are those of section 8, unchanged, since nothing here opens a route:
4,097 branches and 45 table reads a scan at a million rows. Fits a round go from the short list's 10 to at most 10, 3 more tries and
6 pairs: under twice. It ends because every move taken, adding, dropping or swapping, must lower the loss on Validation, so no model
is visited twice.

**So do I stand by once a path? Yes, as the backstop, with two changes to how it is used.**

- *The second way opens on evidence.* Not wherever the ways could differ, but where the usual way ended at a branch **with a gate
  still open**, or where the split named before the last effect and the one named after it differ and were within luck's spread of
  each other on Training. Where nothing is left, there is nothing for a second way to find on Training.
- *Once is the default and the log says when it bound.* The Run log names each branch where a second departure on the same path was
  warranted and not grown. If 57 finds that count near nothing, once is enough. If not, twice costs about `L³/6` table reads a scan
  (129 at 8 levels) against 511 for both ways everywhere: still affordable, and still a stated rule.

The cap is needed for a proof, and not for the usual table. Without it the worst case is a table where gates open everywhere for a
reason no step mends, such as rows of one Unit read as separate. There every branch would warrant a second way.

### 3. The one design I would build

At a branch: its rows, the effects carried in, and two counts along its path (splits so far, made columns so far).

1. **Read the cache** by rows and carried effects. Anything worked out before is used: fits, scans, chances, sums.
2. **Two starts** (D58): the carried effects fitted again on these rows, and the search from raw columns, which is kept by rows alone
   and so shared by every way in. The better on Validation is the model so far.
3. **One scan.** Every offer of every kind is set against what is left: joined columns, shapes, and a slope that differs between
   rows. Each kind's chance counts all its offers, drawn a Unit at a time.
4. **If no chance passes its bar, the branch is done.** The bar halves with each split along the path and with each made column along
   the path (8, rules 2 and 3). The log says: "nothing we can try explains more of what is left than luck would".
5. **Else take what Training says is worth more,** less 2 for each constant: an effect or the split (41's order).
6. **An effect:** fit the short list and take the best that gains on Validation. If the best is turned down, try up to three more, each
   at half the chance of the one before (any gain, then 0.67, 1.15 and 1.53 standard errors). If none passes alone, fit the best four
   in pairs where the sums say a pair is worth more than its two apart, and judge each pair once. If something was taken, drop any
   earlier step the model is no worse without, and go to 3. If nothing was, the branch ends here **with a gate open**: log it.
7. **A split:** make its parts, and run this procedure in each. It is grown before it is judged.
8. **A second way,** if this path has none yet, and either step 6 ended with a gate open or the split named before the last effect and the one named after it differ and were
   close: grow the other order here, and one way below it.
9. **From the outermost branches back,** on Validation: a split stays if it gains with all that is under it; where two ways were
   grown, the better stays.
10. **At the end:** the whole model must beat the average on rows Training left out (51), and the set's bar rises with the ways that
    were compared (1).

*What the cache gives:* step 2's search from raw columns, every fit by its rows and columns, the scan of step 3, and the sums.
*What is judged on Validation:* a start, an effect, a pair, a drop, a split with all under it, a way. *What is never judged there:*
whether to stop, which is Training's and the draws'.

| Decision | What this changes |
|---|---|
| D66 | The halving also holds for made columns along a path and for further tries on the same Validation rows. Its limit of 8 splits is written down |
| D67 | Effects and splits each keep their own gate at every branch. Both are *grown* only on evidence, and once along a path |
| D70 | Nothing in the key. The orders that reached an entry are counts. "Each subproblem is solved once" stands |
| D72 | The test of what is left is the gates read together, and is the reason for stopping, not a new statistic. "The most any one further step could add" becomes "any one further column, on Training". Likeness ranks which few starts to try and sets no threshold (5). Judging an effect later means judging it in a pair at its own branch |

### 4. How 5% over the whole table is held

- **On Training nothing new is spent.** A try again is of an offer inside the scan whose largest the draws already cover.
- **On Validation each try is a further chance,** so each further try at a branch must pass at half the chance of the one before.
  Four tries then pass by luck 69% of the time against 50% for one, where four at "any gain" would pass 94%. A pair is one comparison,
  not two.
- **These tries hardly happen where nothing is planted.** They follow a gate that opened, which it does in at most 3% of such branches
  for a joined column. So the most this adds to the false finds from that source is about four parts in ten of it.
- **The proof at the end doesn't read Validation.** 51's rule asks the served model to beat the average on rows Training left out.
  No number of looks at Validation wears that out, and it is what holds the count for the whole table.
- **Measured, not trusted:** 600 tables with nothing planted, with and without looking again, lines counted and apart. 46 already
  stands at 6.8% with lines counted, so this has no room to add there.

### 5. Is a likeness threshold still needed?

**No. A ranking, of a few.** Once a branch tests what is left, a start can only cost or save work, and its own rows say when to stop.
So likeness doesn't need to be right; it needs to put a good start among the first few.

- Offer as starts the parent's effects (as now), and the effects of the three searched Segments most like this one that share no row
  with it (8). Fit each again: one solve each from the sums. Take the one with the least loss on Training less its constants, and go on
  from step 3.
- A threshold from 0.8 to 0.99 answers a question that no longer needs asking, and a wrong one fails silently. Drop that arm of 57.
- **One caution.** A profile over every joined column costs the scan it hopes to save. Keep the profile to one pass a column: the raw
  columns and their few forms.
- **Does refitting and testing always do as well as a search from nothing? Not shown.** A greedy search that starts elsewhere can end
  elsewhere. 41 found a child that starts from its parent *alone* lost 5.4 points **[theirs]**, but that child searched no further.
  A start from the parent that then goes on, adds and drops, was never measured. If it matches "both starts", every child saves its
  search from nothing: about half its work. That is worth an arm in 57.

### 6. What to measure first in 57, and what kills it cheapest

1. **Why each branch stopped,** from 53's trail once it is final, and no new run: every gate shut; a gate open and Validation turned
   the best offer down; a limit (rows, yeses, the count of ratios). **Mark, before:** if under 1 branch in 20 stopped with a gate
   open, looking again has nothing to work on and that part ends.
2. **An oracle, on made tables only:** at each such branch let the search take whichever of its short list, or pair, does best on the
   *fresh* rows, which no honest rule may read. It is the most any rule for looking again could gain. **Mark, before:** under 1 point
   over 250 tables, stop. The ceiling is already known to be low: "proposed, not picked" and "picked and pruned" are 13% of the points
   lost in 46, some 3.6 points a table if every one were mended.
3. Only then the honest arms, each alone: three more tries; pairs; dropping; a start that goes on. 250 planted tables (46's "several
   at once", "close columns" and "product", and 01's) and 600 with nothing planted.

**Changes to 57's wording.** Under Measure: put "why each branch stopped" and the oracle first, with their marks; replace "Try the
likeness from 0.8 to 0.99" with "the parent's and the three most like, taken by Training loss, and no threshold"; replace "Try it for
effects, one step ahead and two" with "an effect that hasn't paid is judged with the next step at the same branch, as a pair or a
triple, and never carried down as a route"; add "a ridge: use the share from the ridge's own sums"; add "a start from the parent that
goes on, beside both starts".

## 10. The grid: what was off, and the ceiling of the menu

Added 2026-12-30 on the user's comment: "Something is fundamentally off about our combinatorial search strategy if we don't have
near perfect signal recovery on a grid search. Every ordered combination should have been checked so the optimal solution should
have been found every time." **[read]** marks what I read from 46's results and code without running anything again (I may not use
46's seeds); **[here]** is `06-scripts/full.py` and `grid25.py`.

**In short.** Two things were off, and they are different faults.

1. *46's grid is not every combination.* It takes one ratio greedily, allows one form a part, has no product, sum, difference or
   chain, and stops at two splits. On 12 of the 25 tables the true form can't be written in it. That is 8 of its 14 missing points.
2. *A grid that does hold every combination still can't be chosen from freely.* I built one where the truth is always in the list.
   Chosen by the fresh rows it reaches 97 to 99.9. Chosen by Validation among its 4 million sets it reaches 85 at 600 rows, 95 at
   2,500 and 97 at 10,000, and the greedy search on the same offers does as well or better at every size. Checking everything
   finds the optimum on the rows it was checked on, and that is not the optimum on new rows.

So a near-perfect grid exists only as an oracle. It is the right *ceiling* to measure against, and the wrong *procedure*.

### 10.1 Where the grid's 14 points go [read, `grid25.py`]

The planning session's reading of `rivals.py` and `naive_grid.py` is right on all five counts. Each table's gap is given to its main
cause. Only one part is measured: where another of the grid's four ways of choosing did better than the free one on the same list,
that much is choice.

| Cause | The free grid, points a table | Ours |
|---|---|---|
| **Menu:** the true form can't be written | 8.1 | 4.7 |
| Menu and path together ("several at once", 4 and 6: the one ratio it kept was not one of the planted two) | 1.4 | |
| **Path:** it can be written, and what was taken first shut it out | | 8.0 |
| **Choice:** it was in the list and another was taken | 4.2 | 0.9 |
| **Fit:** the right form, its numbers or places off | 0.4 | 0.4 |
| Other: a column that fails after Training | 0.3 | 0.3 |
| All | 14.2 | 14.3 |

- **The two scores of 85 agree by accident.** They differ by 3 points or more on 8 of the 25 tables, and the better of the two, table
  by table, averages 89.3.
- **The grid's menu faults:** a product (three tables, 13 to 33 points each), a sum or difference inside a bend (three), a root of a
  bend (it has one form a part), a second joined column (three), and three splits in a row (parity of three flags, all 100 points:
  4 of the 14 by itself).
- **The grid's choice faults:** 50 points on "parity, flags choose the driver" and 16 on "missing, two meanings", both yes/no, both
  with the right tree in its list and found by ours. On five more tables the grid by the same rules beat the free grid by 3 to 11.
  Its losses for a yes/no Target are one step from the whole table's fit, which may be part of it. I couldn't run it to tell.
- **Ours loses 8 points to two tables,** parity of three flags and of two numbers. The second can be written with two splits and the
  grid catches 94.8 of it. Ours never starts, because the first split shows nothing by itself.

### 10.2 A grid that really holds every combination [here, `full.py`]

Four number columns and a flag, 290 offers (each raw or joined column as a line, bent at a fifth of its rows, or the root of what is
past one), every set of up to three (4.0 million), and every one split with at most one offer a part. The truth is always in the
list. A number Target, 30% of its variance planted. **Three tables a cell,** since the machine was busy: read the pattern, not the
decimals.

| Training rows | Chosen by the fresh rows | By Validation | By five folds (sets of up to two) | By Training, charged 2 a constant | Greedy, same offers | Every set of the best 12 |
|---|---|---|---|---|---|---|
| 600 | 95.8 | 85.2 | 91.4 | 88.8 | **91.8** | 88.8 |
| 2,500 | 97.6 | 94.9 | 95.8 | 96.4 | **97.0** | 91.1 |
| 10,000 | 97.7 | 97.4 | 96.0 | 97.4 | **97.5** | 93.2 |

(Sets only, mean of the four planted kinds. The fourth kind needs the split: with it the oracle is 96.9, 99.6 and 99.9, and
Validation's choice 87.2, 97.2 and 99.7.)

- **The ceiling is real:** 97 to 99.9 wherever the truth is in the list. A full menu is enough, and nothing in the *menu* is the limit.
- **The cost of trying everything:** 11 points at 600 rows, 3 at 2,500, 0.3 at 10,000. Validation always took a set of three, in every
  table, planted or not.
- **Greedy lost nothing to its path here:** the best model on its path was within half a point of the oracle of all sets. Its
  effects were in different columns, which is where section 5 said order doesn't matter.
- **Every set of the best 12 offers lost to greedy by 3 to 6 points.** The 12 offers worth most alone are 12 versions of the strongest
  effect, so the second effect isn't among them.
- **With nothing planted,** every exhaustive choice served something in every table. Greedy that keeps a step on any Validation gain
  served something in a third to two thirds of them. Neither is a rule that holds 5%: entry has to be by Training's evidence counted
  over all the offers.

**Against what I wrote beforehand** (`full-expect.md`, committed first): right on the oracle, on Validation at each size, on folds
and on nothing planted. **Wrong twice:** I expected greedy a little *below* the grid chosen by Validation, and it was above by 6.5
points at 600 rows and 2.1 at 2,500; and I expected the charged Training choice to be worse than Validation, and it was better at
600 and 2,500.

### 10.3 The ceiling by the number of effects [here]

By the oracle, what the best model of k effects catches:

| Planted | Rows | None | 1 | 2 | 3 |
|---|---|---|---|---|---|
| one | 2,500 | 61.5 | 99.1 | 99.5 | 99.8 |
| two | 2,500 | 59.8 | 89.4 | 99.5 | 99.8 |
| three | 2,500 | 69.3 | 89.9 | 95.5 | 99.5 |

- **It flattens at the number planted,** and a further effect adds 0.2 to 0.4 by the oracle. On Validation it *loses*: with one planted
  at 600 rows, Validation's best single offer catches 92.1, its best pair 87.3 and its best three 86.5.
- **The first effect takes about three quarters of what the plain model leaves,** not one part in m as I expected.
- **Combinations:** 290, 41,905 and 4.0 million here. At 46's size (8 number columns): about 1,300 offers, 880,000 pairs, 390 million
  threes. At 40 columns: 35,000 offers, 630 million pairs, 7 million million threes.
- **Where choosing fails:** here, with 4 million sets, by 600 rows and no longer by 10,000. The cost grows with the log of the count
  over the rows, so at 46's size and 5,000 rows I would expect one to three points, and far more at 1,200 rows or a yes in 2%.
  That is reasoned from these three sizes and not measured.

### 10.4 Our search against that ceiling

The four-way split for ours on the 25 tables is in the table of 10.1: **path 8.0, menu 4.7, choice 0.9, fit 0.4.**

- **Do I agree that 57% of our lost points were never proposed? Yes, and it is two faults.** "Never proposed" holds what no move can
  write (menu) and what a move could write but no single step shows (path). They need different work.
- **Path first.** It is the largest, it is two tables, and one move mends it: part the rows by two or three columns *at once* and
  ask whether a slope differs between the cells (draft 58). A split that must show a gain by itself can never find parity.
- **Menu second:** products, sums and differences inside a bend, a second and third joined column, and a column joined again (53 has
  the first of these).
- **Choice and fit are 1.3 points together.** Looking again (57) can win at most that here.

### 10.5 Does it change the one design of 9.3?

It stands, and the grid's results back three of its choices and sharpen two.

- **Stands:** entry by Training's evidence over all offers (step 4), since both "everything, by Validation" and "anything that gains"
  find things in empty tables; which step to take by Training's worth less its charge (step 5), which did better than Validation
  at 600 and 2,500 rows; Validation only to confirm a step already chosen (step 6).
- **Changes, step 6:** no exhaustive block chosen by Validation. Pairs are fitted only for offers in *different* columns that Training
  says are worth more together, and the pair is then one candidate for Validation, not a list of them.
- **Adds, step 3:** the scan includes cells of two and three columns at once, for the path fault.
- **Small exhaustive blocks: no,** in the form "every set of the best few". They belong only as the *oracle* in a test.

### 10.6 What D34's rival should be

"Match or beat the grid" has to name a grid whose list holds the answer, and a way of choosing from it.

| Rival | Menu | Size | Cost | Runs on |
|---|---|---|---|---|
| **The full grid** | Every offer the search itself can make, every set of up to three, every one split with an offer a part | 290 offers and 4 million sets at 4 number columns; 1,300 and 390 million at 8 | 7 seconds of one core a table at 4 columns; about 11 minutes at 8. The count of rows hardly matters: every loss is from sums | Up to about 10 number Predictors. Not at 40 |
| **Every pair** (the stand-in, named as one) | The same offers, every set of up to two, one split | 630 million pairs at 40 columns | About half an hour, and 10 GB for the sums: too much | Up to about 20 number Predictors |
| "One ratio, one form a part" (46's, renamed) | As `naive_grid.py` | 110 million fits | 126 seconds | Any of 46's tables. It can't write 12 of 25 answers |

Each is reported three ways: **by the fresh rows** (the ceiling, which no one may claim as a method), **by Validation** and **by
Training with the charge** (the two honest ones). The bar for ours: at least the better honest choice of the full grid on every
table, and at least 95% of its ceiling. A table under that gets a cause from the four.

**What 53's own grids will show.** It runs `naive_grid.py` on 25 new tables. A win there says 53's moves beat a rival that can't
write a product either. It will not show how far 53 is from what can be caught, and its free choice will again lose points on
yes/no tables that have nothing to do with the menu.

### 10.7 What was off, plainly

- The grid we called "every combination" wasn't. It tried one ratio, then one bend or curve a part. A product, a sum, two bends at
  once or three splits in a row were never on its list, so on about half the hard tables the right answer was not among the things
  it checked. That is most of its missing 14 points.
- Your instinct is right that a true grid has the answer in it every time. I built a small one to see. Looked up with the answer key
  it scores 97 to 99.9.
- But a grid has no answer key. It has to pick its winner from millions of candidates using a few thousand held-out rows, and with
  that many candidates some wrong ones score better than the right one by luck. At 600 rows that cost 11 points, at 2,500 rows 3,
  at 10,000 almost nothing.
- The step-by-step search on the same candidates did as well or better at every size. It looks at far fewer candidates, so luck has
  less to work with.
- So the guided search is the right procedure, and the full grid with the answer key is the right *yardstick*. Our own search's
  missing points are mostly two things it can't do yet: see an effect that only shows when two or three columns are read together,
  and build products and sums. Those are next.

## 11. A search built against the answer key, and the Segment map

Added 2026-12-31. The user asked for "demo guided searches on its own branch with the deliverable outcome being better tickets for
guided search or a functioning codebase", on the hardest tables ("solving that will generalize the best towards easier searches"),
with methods that are "statistically justified and empirically verified" and "not have hand crafted caps to limit combinatorial
growth. we're not out to limit growth, we're trying to search through it". The code is `06-search/`. **[here]** is measured there,
on made tables only and on seeds that start with 56; **[53]** is ticket 53's final Answer, read at `5eba0326`.

**Read section 13 first.** Every figure of this section is of version 8 on the tables it was tuned on, one table a plan. On unseen
tables, with nothing picked by hand, the lead over 53's search that this section reports is gone, and the Segment map does worse on
parity than 53's flags. The drafts of 11.7 are revised in 13.11.

**In short.**

- A search written from nothing against the answer key, in eight versions, catches **99.2 of 99.7** on ticket 46's open plans at
  5,000 rows with a number Target (24 of 25 tables at 95% or more of what can be caught), and **88.3 of 99.0** at 1,200 rows with
  a yes in 50% (17 of 25). Ticket 53's search, on its own seeds and so not paired, has 97.7 of 99.5 (22 of 25) and 87.1 of 96.5 (18
  of 50). Version 8 was running on six cells as this was written; 11.5 has version 7's figures, which are whole for two cells.
- It is not a finished search. It was tuned on one table a plan. The confirming run on seeds 5656, ticket 01's plans, the real
  tables and rows that share a Unit are all still to do, and it hasn't been put beside 53's on the same tables.
- What it adds that 53 lacks, piece by piece, is in 11.3. The three that matter most: **a Segment test that reads every set of
  columns of any size** where the table is narrow, **one currency for every kind of step** (a chance over the menu at the step's
  depth), and **a yes/no Target's forms chosen by fit**.
- 53's results end three of this report's earlier recommendations: the cache, the second way, and any limit on routes (11.1).

### 11.1 What 53's final results change in the recommendations above

| Recommended above | What 53 measured **[53]** | Now |
|---|---|---|
| 1. The cache holds evidence, keyed by an ID over every part of the Split | Of 859 branches none asked for the same rows with the same effects. 10 asked for the same rows with other effects, all of them where both ways were grown | **Don't build a cache to save work.** Keep the Segment ID as the name a branch is logged by. The three faults named in 14's design are still faults, and now have nothing to save |
| 3, and all of section 8: a second way once a path, opened by evidence | Effects first: -0.2 (-0.7 to +0.1). Both ways at every level: -0.7 (-2.5 to 0.0), for 1.1 to 1.3 times the CPU | **Drop the second way.** One order. Section 8's worst case is then the first row of its table: `2^(L+1) - 1` branches. Sections 8 and 9.3's steps 8 and 9 on ways fall away |
| Section 8, rule 2: the halving bar written down as 8 splits at most | It would have refused 2 of 149 kept splits, one worth +1 point and one -5 | **Keep it as a stated rule.** It costs nothing |
| Section 9 and ticket 57: looking again, worth at most 13% of the points lost | Of 215 failures now: never proposed 80, picked and pruned 56 (as before), proposed and not picked 37, drawn roughly 34, failed later 8 | **Raise 57.** What it works on is now 93 of 215 failures, 43%, where it was a fifth. Its two moves are built here (11.3) |
| Draft 58: two columns at once, for parity | "Flags together": +26.9 (14.2 to 33.6) on parity | **Built in 53** for two and three. The map here reads any size (11.4) |
| 10.6: the grid as a yardstick, not a rival | With the moves it beat the strongest grid by 13.1 on 18 of 25 | Stands: the grid can't write the answers |
| Draft 56: running sums | Not tried in 53 | Stands, and the Segment map uses the same sums |

### 11.2 What was built

`06-search/` holds a search of about 1,300 lines in small modules, with 25 tests of its pieces. It names no plan, column or planted
place. It reads every Training row.

| Module | What it holds | Where it would go |
|---|---|---|
| `fits.py` | Fits and losses for a number and a yes/no Target; `Left`, what a fit leaves, which scores a column without a fit | 14 (the branch's fit); 56 |
| `columns.py` | Made columns as recipes: over, times, plus, a direction between two, a log; made deeper, wider, narrower | 28 and 53's joined columns; D71's rules |
| `forms.py` | A column as a line, past or short of a place, the root of either, or above a place | 03's shapes |
| `scan.py` | Every offer scored against what is left; a column placed; a term given a place of its own in a part; the gate's draws | 14, 28 |
| `cells.py` | The Segment test as a map (11.4) | 04's trigger, 14, 58 |
| `model.py` | A model as the Target's level and terms fitted together; a Segment as columns and cells | 14 |
| `search.py` | The procedure: a round's steps, their chances, Validation, looking again | 14, 57 |
| `made.py`, `score.py`, `pieces.py`, `hard46.py`, `empty.py`, `read.py` | Made tables with an answer key, scoring, and the runs | 46's and 53's harness |

**The procedure, a round.** From the Target's level alone. Every offer is scored against what the model leaves: each Predictor's
line, each made column in each form, each column for one part of the rows, each set of columns that part the rows, and each term
given a place of its own. A step passes where its chance, counted over the menu at its depth, is under the round's share. The
steps that pass are tried from the least chance up: fitted together with the model, every place moved again, each term looked at
again, and kept if Validation shows it. The search ends when nothing passes. It has no limit of time, of steps or of set size.

### 11.3 Each rule, its reason, and what was measured

Every figure is **[here]** unless marked. "The cell" is 46's open plans at 1,200 rows with a yes in 50%, one table a plan, 25
planted; `changes.md` holds every version, kept whether or not it helped.

| Rule | The statistical reason | What was measured |
|---|---|---|
| **Start from the Target's level alone.** A Predictor's line is an offer like any other | A constant that counts for nothing still costs: with 120 yeses, 26 idle slopes overfit | Parity of three flags at 1,200 rows, a yes in 10%: the plain model catches -29.5; the search 30.1 before the change and 94.1 of 94.9 after |
| **One currency: a step's chance over the menu at its depth.** For a made column, the offers of a plain column times nine times the number Predictors for each join, scanned or not | The best of N offers that count for nothing scores about `2 ln N`. A guided search scans few deep columns but chose them by the rows, so it has searched them all | Ranked by score alone: 82.6 in the cell, with junk such as "staff_hours plus defects over order_volume plus staff_absent plus sensor_010" beating the true ratio. Counted over what was *scanned*: 84.0, 7 of 25 at the bar. Over the menu: 88.3, 17 of 25, and both lookalike tables exactly right |
| **A place must explain 6 more than the column's line** | The best of every place and form beats a line by luck | Where a line is right, by 3.8 (19 times in 20) and 7.3 (99 in 100) at 1,200 rows; 2.1 and 3.8 at 5,000 (`margin.py`) |
| **A yes/no Target's forms are chosen by fit** | A score worked out at a model far from the fit measures the chance on a straight scale, and so favours a curve that flattens | Where a line is right, the best form's *score* beats the line's by 20.8 (19 in 20) at 5,000 rows, against 2.1 for a number. Part of 78.9 to 88.3 in the cell |
| **A moved cut counts as 100 places** | The best of every cut is no chi-square on 1 (Andrews 1993) | It needs 9.9 to 10.9 for 1 chance in 20 and 18.6 to 19.4 for 1 in 1,000: 30 to 96 places (`segment_map.py`). Andrews' own table has 9.71 with a twentieth of the rows trimmed from each end. The first three versions counted about 3, and took false Segments cut by numbers |
| **A step is kept where Validation shows a quarter of what Training promised**, and more standard errors on each further try | A step that passed by luck shows nothing again | Real first steps showed 0.58 to 1.45 of the promise; junk 0.03 to 0.29. A half threw out three right answers whose Validation rows were unlucky (one draw, seen in three tables of one family): 78.9 in the cell |
| **A step Training is sure of beyond luck (1 in a million) stays unless Validation gains nothing or falls 4 standard errors short** | Validation is then asked only whether the relation still holds later, which is a different question from "was it luck" | Parity of two numbers at 1,200 rows: found with a chance of 1 in 10^33, Validation 8.9 ± 16.5 against 63 promised. 0 with the quarter, 92.4 with this rule. **One table: the least tested rule here** |
| **A term is dropped only if Training says it is idle too** | One noisy Validation part can't undo what was taken as one step | The same table, earlier: the line for every row was dropped, the Segment's own slope kept, and half the signal lost (41.9 of 98.5) |
| **Each term is looked at again** among the columns that read what it reads; **a column that mixes Predictors is taken apart** into pieces that each pass their own gate | A first step can take two effects in one column; with the others in the model the right one shows | Part of 78.9 to 88.3. Four effects at once: 66.5 to 81.7 when taken apart before it is tried |
| **A chance read from draws of signs**, where an offer is near the gate | Offers that go together (a place beside the next, a column beside its near copy) aren't each a test of their own (Chernozhukov, Chetverikov and Kato 2013) | Built in version 8 and read only where the search would otherwise end. **Not yet measured:** its run isn't in |
| **No number says how many columns may part the rows** | The rows do: a cell needs the fewest rows | 11.4 |

**Two screens the user proposed, from one column and the Target alone** (`screen.py`). Neither is used by the search.

| Screen | What it sees | What it can't |
|---|---|---|
| How far a column's squared residual goes with its square: "does this column's slope differ between rows?" | For a number Target, the turning column of all three parity plans: 8 to 9 at 1,200 rows and 19 to 22 at 5,000 (3.1 is 1 chance in 1,000), and no other column | A yes/no Target, at all (-2.5 to 1.6, and wrong columns flagged). A yes or a no has no spread of its own, and where two slopes cancel the chance of a yes is the same at every value of the column: no test of the two alone can see it. It is also set off by a bend not yet in the model |
| How far a column's values go with the Target's rank: "does this column count?" | Every planted column where effects hold for every row (5 to 26; 2 is 1 chance in 20) and none of the others (2.9 at most) | Parity (-1.9 to 0.9), and where a relation changes |

### 11.4 The Segment map: exactly what is computed

For each row `i` and each column `j` that is asked about (the Target's level, each Predictor, each bend the model holds):
`z[i,j]` is the column less what the model's columns say of it, `r[i]` what the model leaves, the **pull** `u = z × r` and the
**size** `v = z²`. `T[j]` is the sum of the sizes. Each flag, and each number cut in two, is a sign `s` of +1 or -1.

| What is read | Sums | Score, over the noise | Work |
|---|---|---|---|
| One flag | `C = S'u`, `D = S'v` | `C² T / (T² - D²)` | rows × ways × asked |
| Two at once | and `C_ab = sum of  s_a s_b u`, which is `S' diag(u) S` | the four cells' `pull² / size`, added. A cell's pull is `(±C_a ± C_b ± C_ab) / 4`, its size `(T ± D_a ± D_b ± D_ab) / 4` | rows × ways² × asked |
| Three at once | and `C_abc = sum of  s_a s_b s_c u` | the eight cells', likewise | rows × ways³ × asked |
| A number alone, every cut | the rows in its order; running sums `L` of pulls and `H` of sizes | `L² (1/H + 1/(T - H))` at every row, the largest | a sort and a pass a number |
| **Every set of every size** | the pulls added up by each row's pattern of signs, at most `2^m` patterns for `m` ways; one fast Walsh-Hadamard transform of that table | `(sum of  ∏s · u)² / T` for every set at once | a pass over the rows, then `m × 2^m × asked` |

- **The same answer as one parting at a time:** the same Segment and the same score in every table tried, for two and three at
  once (`segment_map.py`, and a test).
- **What it leaves to fit:** with nothing planted, 0 of 4,820 entries pass in each of 10 tables. With a Segment planted the true
  set and its relatives pass (2 to 250), and one of each size is fitted.
- **No limit on size.** Where the table is narrow, the last row reads every set: at 46's size, 11 ways and 270,000 steps where
  three at once took 80 million, and the count of rows no longer matters. It is used wherever it is less work than the threes.
  A test plants four flags among seven: found, the Segment exactly the planted rows.
- **Where the table is wide** there are more patterns than rows and the transform can't be used. Every two and three are read,
  and larger sets are searched the clearest first: a set is made one column larger for as long as that makes it clearer and every
  cell keeps the fewest rows. A test plants two flags and two cut numbers: grown from three to the right four. **What it can't
  find** is a set of which no smaller set shows anything, which no search finds without reading every set of that size (parity
  can't be learned from sums of the kind any such search uses: Blum, Kalai and Wasserman).
- **What it costs as columns grow,** 5,000 rows, before the transform and the middle cuts: 0.9 seconds at 8 numbers and 3 flags;
  14 at 8 numbers and 40 flags, where one parting at a time took 118; 15 at 40 numbers and 10 flags. Threes grow with the cube of
  the ways to part. That cost is the scan's own and nothing is refused to hold it down.
- **In the literature** the running sums are the sup-LM test of Andrews (1993), which model-based recursive partitioning uses to
  choose a split (Zeileis, Hothorn and Hornik 2008). GUIDE (Loh 2002) reads every pair before any split, but by the signs of
  the residuals in four quarters; a later study found that dropping their size loses power in every case, and can't see a slope
  that changes (Schlosser, Hothorn and Zeileis 2019). I found no source for the table of products itself.

### 11.5 What it catches on 46's hard tables, and what it misses

One table a plan, 25 planted and two lookalikes, seeds that start with 5646, version 7 **[here]**. 53's figures are from its failure
log for the same plans and cells on its own seeds **[53]**, so the two aren't paired.

| Cell | Caught, of what can be | At 95% or more | 53, on its seeds | The first version here |
|---|---|---|---|---|
| 5,000 rows, a number | **99.2 of 99.7** | 24 of 25 | 97.7 of 99.5, 22 of 25 | not run |
| 1,200 rows, a yes in 50% | **88.3 of 99.0** | 17 of 25 | 87.1 of 96.5, 18 of 50 | 82.6, 11 of 25 |
| The other six cells | version 8 running | | 90.5, 65.4 and 39.0 at 1,200 rows (a number, a yes in 10%, in 2%); 93.8, 90.9 and 78.2 at 5,000 (a yes in 50%, 10%, 2%) | a yes in 2% at 1,200 rows: 28.9 of 98.3 |

- **Both lookalikes are exactly right** in both cells: two plain lines for "a bend faked", and a line with each store's level for "a
  Segment faked" (the stores do have levels of their own in that plan). **False finds on empty tables aren't measured yet:** the run
  is written (`empty.py`) and waits for a free process. Until it is in, the 5% is not shown.
- **Parity:** two flags, three flags and "flags choose the driver" are at 98 or more in both cells. Two numbers is at the bar at
  5,000 rows and 0 at 1,200 (below).

**Every table under the bar, with its cause.** "Noise" is used as the planning session set it: a table where the answer key's
own model, fitted, doesn't gain 2 standard errors on Validation over the model found, so no rule that judges on Validation
could tell them apart.

| Table | Caught, of what can be | Cause | Evidence |
|---|---|---|---|
| 5,000 rows, a number: several at once, 6 | 94.7 of 99.8 | **path:** two of the six in mixed columns | Five of the six are in terms of their own |
| 1,200, a yes in 50%: several at once, 6 | 48.5 of 99.4 | **choice:** each effect alone is under the gate, and the mixed columns that pass are refused by Validation | The answer key's model gains 37.3 on Validation, error 9.5 |
| several at once, 4 | 65.2 of 97.9 | **path:** three effects taken as one mixed column | Gains 28.3, error 7.2. Taken apart before it is tried (version 8): 81.7 |
| parity, two numbers | 0 of 98.5 | **noise in Validation,** by the rule of version 7 | The right Segment at 1 chance in 10^33; Validation shows 8.9 ± 16.5 where 63 was promised. With version 8's rule for a step Training is sure of: 92.4 |
| product, 3 deep | 80.5 of 99.1 | **noise** | Gains 4.5, error 5.7; the answer key's own terms, fitted, catch 85.6 |
| moving break, by shift | 81.5 of 97.8 | **noise** | Gains 5.9, error 5.5. The split by shift scores 1 in 14 once counted |
| moving break, by a rate | 80.4 of 98.8 | **noise** | Gains -5.9, error 6.1 |
| close columns, the gap counts | 82.2 of 99.6 | **noise** | Gains 6.8, error 6.0. A ratio was taken where a difference was planted |
| missing, two meanings | 94.1 of 99.8 | **fit** | The answer key's own terms, fitted on these rows, catch 94.1 |

Points short a table in the 1,200-row cell, of 10.7: noise 6.8 (3.9 of it the one parity table), choice 2.0, path 1.3, fit 0.2.
So by the bar the user set, **3.3 points a table are the design's fault here and 6.8 are the rows'**, if Validation is the judge.


### 11.6 What isn't done, and what is wrong with it

- **Tuned on one table a plan.** Seeds that start with 5646. The confirming run on 5656 hasn't been made, so nothing here is
  confirmed. Sealed plans are untouched.
- **Not beside 53's search on the same tables.** The figures for 53 are from its own seeds.
- **Rows that share a Unit.** Every test here takes rows as apart. One study measured 33% false splits where 4% was expected
  with score tests of this kind on such rows. The mend is to add the pulls up a Unit at a time before they are tested. Not built,
  and 46's open plans have one row a Unit, so it can't be seen there.
- **Deep columns are still counted, not drawn.** The draws read lines, a Predictor's forms and columns of one join. Deeper columns
  are chosen by the rows, and a fair draw would have to choose them again each time.
- **A yes in 2% at 1,200 rows:** the first version caught 28.9 of 98.3, nothing at the bar, and took something in both lookalike tables. That was before the rule that an offer's rows must be expected to hold 5 of the rarer outcome. Not run since. 53 has 39.0 of 92.3 there, and 46 marked six of those cells as too hard for the fitted truth itself.
- **Ticket 01's plans and the real tables** haven't been run.
- **It is slow:** 5 to 30 seconds of one core a table at 1,200 rows and 10 to 60 at 5,000, against 53's 14. Most of it is fits
  repeated when terms are looked at again. Nothing here uses draft 56's sums yet.
- **One Validation part.** Several of the misses are tables where Validation can't tell the right model from the one found.
  The search reads Validation once a step; a design that judged on more of the rows would do better there, and that is the one
  decision this report already put to the user.

### 11.7 Tickets

Each is a piece with its test against the answer key and the figure it must reach. They are drafts for the planning session.

| Draft | Piece | Test against the answer key | Must reach |
|---|---|---|---|
| **59 · The Segment map** | `cells.py`: pulls, sums by sign, running sums for a cut, the transform, sets searched the clearest first. For 04's trigger and 14 | Parity of two flags, three flags, two numbers and four flags among seven; a break a flag moves; nothing planted | 95% of what can be caught at 5,000 rows with a number; the same Segment as one parting at a time; something found in at most 5% of 600 empty tables |
| **60 · One currency for steps** | A step's chance over the menu at its depth; draws near the gate | 46's "rate", "product", "close columns", "column order", "failing meter" and both lookalikes | No junk column in a kept term; at least 53's figure on each family |
| **61 · Forms by fit, and the bar for a place** | `fitted_form`; a place 6 more than a line | A line planted, a number and a yes/no Target, 300 tables each | A place taken where a line is right in at most 1 table in 100 |
| **62 · Looking again** (into 57) | `exchanged`, `apart`, `dropped` | 46's "several at once", 2, 4 and 6; 53's own "a product and a ratio" | Each effect in a term of its own; at least 85 at 1,200 rows where 53 has 59 to 68 |
| **63 · What Validation is asked** (into 15, D55) | A quarter of the promise; the rule for a step Training is sure of | 46's parity and "failing meter, from Validation" together, on new seeds | The first kept, the second refused, on the same rule |
| **64 · Evidence a Unit at a time** | Pulls added up by Unit before any test | Nothing planted, 4 rows a Unit | Something found in at most 5% |
| **56 · Running sums** (as drafted) | | | |

The planning session's 57 ("has the work been done") takes 62's pieces. Draft 58 is answered by 53's flags and by 59.

## 12. Near matches: the likeness idea measured before the cache is dropped

Added 2026-12-31, at the user's word: "measure near matches with the likeness idea before dropping the cache." **[here]** is
`06-scripts/near.py`, which runs ticket 53's search as taken, read in place from its branch and changed nowhere, on 46's open
plans with seeds of this ticket's (5646), one table a plan: 135 tables in five cells (1,200 rows with a number, a yes in 50% and
in 10%; 5,000 rows with a number and a yes in 50%). What I expected is in `near-expect.md`, committed first.

**Corrected the same day.** The first writing of this section had four of the five cells and said that no part holds nine tenths
of its parent's rows. The fifth cell, 5,000 rows with a yes in 50%, has six. The figures below are of all five.

**In short.** A cache of *unrelated* Segments has nothing to act on: with one order no two branches that aren't in one line share
a row, and with both ways grown 11 pairs in 5 of 135 tables share four fifths. What is near is **a part and the branch it was
split from**: 25 of 192 parts keep four fifths of their parent's rows, and 6 keep nine tenths. Starting those from their parent's
model alone would save **11% of the CPU for 0.07 points a table** at four fifths, and 7.5% for 0.03 at nine tenths. That is worth
having, and it is one rule about how a part starts: it needs no cache, no ID and no likeness between Segments. So the cache stays
dropped, and the rule goes to ticket 54 to be measured.

### What 53 counted, and what it left out

53's count (`first53.py`) was exact: a hit was the same Training rows, by a hash of the row mask, *and* the same start (the
parent's made columns, bends, kept columns, groups and table). 0 of 859 branches, and 10 with the same rows from another start,
all with both ways grown. With one order that zero is close to certain before any table is run: a split shares its parent's
rows out between its parts, so two branches of one tree are either one inside the other or share no row. It didn't count near
matches.

### What can be near

- **A part and the branch it was split from** (or a forebear further up). Its likeness is its share of the parent's rows.
- **Two branches not in one line,** which only exist where both ways are grown.
- **Two parts of one split,** which share no row but may follow the same model: the likeness of two Segments' *profiles*
  (D69), and of section 8's chain offered to another Segment.

### A part beside the branch it was split from [here]

The search already gives a part two starts: its parent's model fitted again on the part's rows, and a search from nothing.
It keeps the better on Validation. So for every part the run holds what a cache by likeness would reuse (the first), what it
would skip (the second), which won, and what fresh rows gained by the winner.

| The part's share of its parent's rows | Parts, of 192 in 135 tables | The search from nothing won | Fresh rows gained by it, points of the table |
|---|---|---|---|
| under half | 96 | 37 | up to 51 |
| a half to four fifths | 71 | 42 | up to 50 |
| four fifths to nine tenths | 19 | 5 | 0.0 to 2.3 |
| 90 to 95% | 3 | 1 | 0.1 |
| 95% or more | 3 | **3** | 0.8 to 1.6 |

All six of the last two rows are at 5,000 rows with a yes in 50%.

| Start a part from its parent's model alone when it keeps at least | CPU saved, all five cells | Points lost a planted table | The same at 5,000 rows, a yes in 50% |
|---|---|---|---|
| nine tenths of its rows | 7.5% | 0.03 | 13.3%, for 0.16 |
| four fifths | 11.2% | 0.07 | 16.4%, for 0.20 |
| a half | 22.4% | 5.0 | |

- **Near parts are few and real:** 13% of parts at four fifths, 3% at nine tenths.
- **Being near doesn't make a part its parent.** In the three parts that keep 95% or more, the search from nothing beat the
  parent's model every time. It gained little (0.8 to 1.6 points), which is why reuse is cheap there, and not because the two
  are the same.
- **At a half it costs 5 points a table.** The search from nothing wins in 42 of 71 such parts.

### Branches not in one line, with both ways grown [here]

| Likeness | Pairs, in 535 branches of 135 tables |
|---|---|
| The same rows | 4, in 2 tables |
| nine tenths or more | 4 (those same four) |
| four fifths or more | 11, in 5 tables |
| a half or more | 36, in 12 tables |

None of the 11 ended with the same model. 53 found 10 with the same rows on its own 110 tables at 1,200 rows. With one order
there are none at any likeness, as there can't be.

### Two parts of one split: the most a likeness of profiles could reuse [here]

Two parts share no row, so nothing of one is the other's by right. A likeness of their profiles could at most pick out the pairs
whose two searches end in the same place. On the first four cells (the count wasn't made again with the fifth): of 60 pairs of
parts, 30 end with the same columns, joined columns and bends, and the second one's search is 4 to 5% of all CPU. Where either
part has a joined column or a bend (27 pairs), both have the same ones in 14. Most are alike because both took their parent's,
which they are given already. So the ceiling is about 5% of the CPU, for a likeness that never errs. Section 8's kill test for
a chain offered to another Segment isn't met by this count alone, since it doesn't tell a chain found afresh in both parts from
one handed down. I didn't separate the two.

### Against what I expected

Right: about a tenth of parts keep four fifths of their parent (13%; I wrote a tenth to a fifth), the parent's model is kept more
often for a near part (16 of 25 against 88 of 167), and reuse there loses under half a point. **Wrong three times:** I wrote that
under 1 part in 20 keeps 95% and took that to mean nearly none, and the three that do are where the saving is; I wrote a saving
under 5% of the CPU, and it is 11%; and I expected about 10 near matches between the two ways in 270 branches at 1,200 rows, where
there are 2 pairs at four fifths in that size and 9 at 5,000. I had said that a saving over 15% at no loss would change my mind:
it is 11% for 0.07 points over all, and 16% for 0.2 in one cell. That is why the rule goes forward and the cache doesn't.

### What this doesn't cover

- **One table a plan,** 135 tables, and only the open plans. A split that peels off a small group (46's "small group" family is
  sealed) would make a part that keeps 90 to 98% of its parent, and there near parts would be common.
- **Tables far larger than these.** At a million rows the fewest rows a part must keep is a far smaller share, so parts near
  their parent can be many more. The fifth cell already shows the count rising with the rows. Nothing here measures that size.
- **The same Study run twice,** where every branch would be met again. Nobody has measured that use of a cache.
- **My own search in 06-search** has no branches: a Segment there is a term in one model, so it has nothing to cache.

## 13. The confirming run: every mark, where the line is, and what to do next

Added 2026-12-31. The planning session, for the user: building waits until this search has "a statistically compelling,
non-hand tuned answer". It asked for three parts: false finds with rows that share a Unit; every constant with where it
comes from, halved and doubled; and a confirming run on seeds no version had seen, with the code and the marks frozen
beforehand. **[here]** is `06-search/` as frozen at `7d6a8357` (one line mended after it, 13.9), the marks in
`06-search/confirm-marks.md` (`287183a7`), and the results in `06-search/confirm/` and `06-search/sens/`. The tables are
ticket 46's open plans from the first seed 5656 and made tables from number 2,000 on. **[53]** is ticket 53's search as
taken, with its rival, read in place from its branch at `5eba0326` and run here on the same tables: the fitted truth's
score, which both runs write, agrees to three decimals on every table.

**Section 11's figures are of tuning tables.** Where this section and section 11 differ, this one stands.

**In short.**

- **This search is not the one to build.** On unseen tables it holds its false finds (7 of 600 and 7 of 600), and it is level
  with 53's search on 46's plans: +0.8 (-2.3 to +3.7) on 390 tables. It is **worse on ticket 01's plans,** -8.1 (-11.9 to
  -4.6) on 138 tables, which I had written beforehand would be a "no" whatever the rest said, and worse on five of the seven
  real tables.
- **The lead on the tuning tables was the tuning.** One table a plan showed +5 to +8 over 53's at 1,200 rows. Two unseen
  tables a plan show +0.5, +1.0 and -2.3.
- **It is no longer tuned by hand, and that didn't make it the better search.** Version 9 has no number picked by looking
  at results (13.2). Halving and doubling each of the seven numbers left in it moves the mean by under a point,
  but for one: a scan that tries 4 places where it tries 9 loses 5.5 (13.7).
- **Where the line is.** With 1,200 rows and a yes in 2%, on none of 40 tables can Validation tell the planted form from plain
  lines, whatever the search; with a yes in 10%, on 15 of 50. With 5,000 rows and a number or a yes in 50% it can on 96 of 100.
  Of the 121 tables under the bar at 1,200 rows, 107 are tables where Validation can't tell the answer key from the model
  that was found (13.5).
- **The two searches fail on different tables.** The better of the two a table recovers 85.0 where 53's recovers 78.8.
  A rule that chooses between their answers on Validation, written down beforehand, gets little of that: +0.7 (-1.7 to
  +2.2) on 46's plans, not shown to help, since where a yes is rare Validation chooses wrongly (13.10).
- **What I'd do next** is 13.11: keep 53's search as the one search, carry this one's joined columns into it as a move
  measured alone, and settle what judges small tables, since no move of either search reaches the bar there.

### 13.1 Every mark

| Mark, as frozen | Result on unseen tables | |
|---|---|---|
| 1. Nothing planted: anything found, a line counted, in at most 5% of 600 tables of noise alone, the whole interval | 7 of 600, 1.2% (at most 2.4%). With four rows a Unit: 2 of 300 | **met** |
| 1. Two plain lines planted: something beyond a line in at most 5% of 600, the whole interval | 7 of 600, 1.2% (at most 2.4%). With four rows a Unit: 1 of 300 | **met** |
| 1. A cell over 5% by its own count is named | A yes in 10%, one row a Unit: 4 of 75 beyond a line (5.3%). No other | named |
| 1. The same at 5,000 rows, shown | Noise alone 2 of 200 (at most 3.6%). Beyond a line 7 of 200 (at most 7.1%) | shown: the second can't be told from 5% |
| 2. Beside 53's search on 46's plans, paired: exceeds, or at least matches | +0.8 (-2.3 to +3.7) on 390 tables | **missed:** not shown to match |
| 2. The same by cell | Exceeds in 2 of 8 (5,000 rows, a number and a yes in 50%), matches in 1, not shown in 4, **worse in 1** (5,000 rows, a yes in 2%: -8.9, -15.6 to -2.9) | **missed** |
| 3. Tables at 95% of what the fitted truth recovers, and a cause for each under it | 201 of 390 (53's: 169). Of the 189 under it, 156 are noise by the rule of the marks and 33, 8% of all, are the search's (13.5) | **the bar isn't reached,** by either search |
| 3. At most 1 table in 10 at 5,000 rows with a number under the bar for a cause that isn't noise | 4 of 50 are under it at all, none of them noise: 8% | **met** |
| 4. Lookalikes: nothing but what the plan holds | 31 of 32 tables. One has a jump in a column where a line is planted | met but for 1 |
| 5. Ticket 01's plans: at least matches 53's search | -8.1 (-11.9 to -4.6) on 138 tables | **missed, and worse:** the "no" named beforehand |
| 5. Each real table: a mean loss at most 1% above 53's | 2 of 7. Wisconsin +50%, `star98` +16%, `modechoice` +4.9%, Diabetes +1.8%, `fair` +1.3% | **missed** |
| 6. Cost, shown | 17 seconds of one core a table where 53's takes 9; 13.8 | shown |
| Part 2. No constant picked by results, or the answer doesn't depend on it | 13.2 and 13.7 | **met:** none is left that was picked by results, and the mean doesn't hang on what is left but for how many places a scan tries. Single tables do move (13.7) |

### 13.2 What version 9 is

Section 11 describes version 8. The planning session listed eight numbers in it that were picked: some from a simulation
and rounded by eye, two by looking at results. Version 9 has none of them. What took the place of each is in
`06-search/constants.md`; the rules are these.

| Rule of version 9 | What it replaced |
|---|---|
| **A gate reads its noise from the rows, a Unit at a time** (`Left.sure`). Where a yes/no Target has one row a Unit, the chance of a yes says what the noise must be | Every row taken as apart. Version 8 found something beyond a line in 18 of 75 tables with four rows a Unit |
| **A step's chance is counted over the menu at its depth,** and the menu's size is counted from the menu | "Nine ways a join", counted by hand |
| **A place passes a gate of its own beside the column's line,** counted over the places and kinds a scan tries | "A place must explain 6 more than a line" |
| **A Segment is asked about beside the plain line of each column that parts it, and of each of its own columns** | Nothing: a column that simply counts for every row passed as a Segment |
| **A joined column stands only where it is worth more than every simpler reading of the same Predictors** | Nothing: two plain lines were taken as their product in 24 of 68 tables |
| **A cut is gated as it was read,** at one of the tenths; moving it afterwards to any row is a finer reading of the same choice | "A moved cut counts as 100 places" |
| **A step is kept unless Validation's loss rises** | "A quarter of what Training promised", the rule for a step Training is sure of, and a bar that rose with each try: the first was a half one version earlier, and the second rested on one table |
| **Every Predictor's line together is one step, asked as one question** | Nothing: several lines that each count a little couldn't pass |
| **The best column is joined again for as long as the best offer changes;** draws of signs as many as the level needs | "The best 4 columns, twice", "499 draws", "at most 4 tries a round" |

What is left that isn't worked out from the table at hand: the level of 5%, which is the user's; a charge of 2 a constant
where one set of terms is weighed against another, which is Akaike's; 5 expected of the rarer outcome, which is Cochran's
least for a chi-square; and four that say how finely a scan looks or how small a part may be (the fewest rows in a part,
the tenths a scan tries, the hundredths a place is moved to, the angles between two columns). 13.7 halves and doubles them.

**Two of these rules were added after looking at a tuning table,** the last night before the freeze: every line together,
and the draws read wherever a simple offer misses its count. Both have a reason I can state, and both were prompted by
one table where the search ended below the plain model. The confirming run is the check on that, and it didn't reward them.

### 13.3 False finds [here]

Seventy-five tables a cell, none seen by any version. "Two plain lines": the Target follows two Predictors as plain
lines, so a line found is right and anything beyond one (a place, a joined column, a Segment) is a false find.

| Rows | Target | Rows a Unit | Noise alone: anything found | Two plain lines: something beyond a line | Two plain lines: the lines found at all |
|---|---|---|---|---|---|
| 1,200 | a number | 1 | 1 of 75 | 0 of 75 | 75 |
| 1,200 | a number | 4 | 0 | 1 | 75 |
| 1,200 | a yes in 50% | 1 | 1 | 2 | 75 |
| 1,200 | a yes in 50% | 4 | 1 | 0 | 75 |
| 1,200 | a yes in 10% | 1 | 3 | 4 | 75 |
| 1,200 | a yes in 10% | 4 | 0 | 0 | 73 |
| 1,200 | a yes in 2% | 1 | 0 | 0 | 74 |
| 1,200 | a yes in 2% | 4 | 1 | 0 | 14 |
| 1,200 | all | | **7 of 600, 1.2% (at most 2.4%)** | **7 of 600, 1.2% (at most 2.4%)** | |
| 5,000 | a number | 1 | 2 of 100 | 4 of 100 | 100 |
| 5,000 | a yes in 50% | 1 | 0 of 100 | 3 of 100 | 100 |
| 5,000 | all | | 2 of 200, 1.0% (at most 3.6%) | 7 of 200, 3.5% (at most 7.1%) | |

- **The mark is met at 1,200 rows,** with shared Units among the tables. The intervals are Clopper and Pearson's.
- **At 5,000 rows it isn't shown either way** for something beyond a line: 3.5%, and the interval reaches 7.1%. Two
  hundred tables can't tell 3.5% from 5%.
- **The price shows in the last column.** With a yes in 2% and four rows a Unit the two planted lines are found in 14 of
  75 tables. A gate that holds where rows go together asks more of a rare outcome than those rows can give.
- **53's search wasn't run on these tables,** so nothing here sets the two side by side. On its own 600 empty tables, one row a
  Unit, 53 found something beyond a line in 0.8% and anything in 3.2% **[53]**. Whether 53's holds with rows that share a Unit
  is not measured by anyone.

### 13.4 Beside 53's search on ticket 46's plans [here]

Two tables a plan, 25 planted plans, eight cells, less the cells ticket 46 found too hard for the fitted truth itself: 390
tables, every one finished by both searches. "Recovered" is 46's and 53's score: 100 less the squared miss of the true
mean on fresh rows, as a share of how far the truth spreads. Intervals are a bootstrap by table.

| Rows | Target | Tables | Could be | This search | 53's | This less 53's | At the bar: this, 53's | CPU seconds: this, 53's |
|---|---|---|---|---|---|---|---|---|
| 1,200 | a number | 50 | 98.1 | 83.1 | 82.6 | +0.5 (-7.2 to +6.9), not shown to match | 26, 20 | 3.9, 3.4 |
| 1,200 | a yes in 50% | 50 | 96.3 | 79.1 | 78.1 | +1.0 (-3.7 to +6.0), not shown to match | 27, 18 | 4.7, 4.9 |
| 1,200 | a yes in 10% | 50 | 94.3 | 72.0 | 74.3 | -2.3 (-7.4 to +2.2), not shown to match | 10, 11 | 5.6, 3.5 |
| 1,200 | a yes in 2% | 40 | 86.5 | 32.8 | 18.4 | +14.4 (-13.6 to +36.3), not shown to match | 6, 0 | 6.6, 0.9 |
| 5,000 | a number | 50 | 99.6 | 98.5 | 97.4 | +1.0 (+0.1 to +2.0), **exceeds** | 46, 41 | 23.3, 11.0 |
| 5,000 | a yes in 50% | 50 | 99.3 | 96.6 | 94.8 | +1.8 (+0.2 to +3.5), **exceeds** | 39, 35 | 27.7, 19.3 |
| 5,000 | a yes in 10% | 50 | 98.9 | 94.4 | 92.5 | +1.9 (-0.2 to +4.5), matches | 35, 28 | 31.3, 17.9 |
| 5,000 | a yes in 2% | 50 | 96.5 | 71.3 | 80.2 | -8.9 (-15.6 to -2.9), **worse** | 12, 16 | 33.0, 12.7 |
| all | | 390 | 96.5 | 79.6 | 78.8 | **+0.8 (-2.3 to +3.7), not shown to match** | 201, 169 | 17.3, 9.4 |

By kind of table, over all eight cells:

| Family | Tables | This search | 53's | This less 53's |
|---|---|---|---|---|
| product | 48 | 90.2 | 81.0 | **+9.1 (+3.9 to +14.7)** |
| rate | 48 | 76.4 | 67.9 | +8.5 (-1.2 to +21.3) |
| several at once | 44 | 77.7 | 74.8 | +2.9 (-0.8 to +7.0) |
| column order | 30 | 90.2 | 87.4 | +2.8 (-0.9 to +6.7) |
| moving break | 46 | 86.4 | 84.0 | +2.4 (-1.5 to +7.2) |
| close columns | 32 | 92.0 | 91.6 | +0.4 (-4.2 to +6.3) |
| failing meter | 48 | 61.8 | 63.8 | -2.1 (-11.7 to +6.2) |
| parity | 62 | 76.0 | 82.8 | **-6.7 (-11.7 to -2.7)** |
| missing values that mean something | 30 | 72.5 | 83.5 | -11.0 (-39.2 to +4.9) |

- **Level in the mean, ahead in tables at the bar** (201 against 169), and level again because of a few tables far worse:
  at 1,200 rows this search is over 20 points behind 53's on 14 tables and over 20 ahead on 32.
- **Ahead where a made column is the answer:** products, and rates three steps deep (9 of 16 at the bar where 53's has
  none).
- **Behind on parity,** which is the reverse of what the tuning tables said and of what section 11.4 claims for the Segment
  map. 53's flags, read two and three at once and made one category, do better on unseen tables than every set of every size
  read by a transform. "Flags choose the driver": 64.6 against 78.4.
- **Behind with a yes in 2% at 5,000 rows.** Its fits hold nothing back, so with few yeses a slope can run away: one table
  at 1,200 rows recovered -383. 53's fits are shrunk.
- **A column that fails on fresh rows only** sinks both (17.0 and 30.0 of 96.9). No rule sees that coming, and 53's rival
  without the column it leans on most happens to guard against it.

### 13.5 The bar, the causes, and where the line is [here]

**The bar.** 201 of 390 planted tables reach 95% of what the fitted truth recovers; 53's search has 169. At 5,000 rows with
a number 46 of 50 do, and with a yes in 50% 39. At 1,200 rows 69 of 190.

**The cause of each table under it** (`causes.py`). Noise is said by a rule that reads no choice of this search's: the
Target is drawn afresh 200 times on the same rows from the truth's own mean and noise; each time the answer key and the
model that was found are both fitted on Training and set side by side on Validation. A table is noise where the answer
key is told from the found model, by 2 standard errors, in fewer than half the draws.

| Rows | Target | Planted | Under the bar | Noise | The search's: choice, fit, path, menu | The search's, not asked further | Of the noise ones, 53's search is at the bar |
|---|---|---|---|---|---|---|---|
| 1,200 | a number | 50 | 24 | 17 | 3, 2, 1, 1 | | 5 |
| 1,200 | a yes in 50% | 50 | 23 | 19 | 2, 1, 1, 0 | | 2 |
| 1,200 | a yes in 10% | 50 | 40 | 37 | 1, 2, 0, 0 | | 5 |
| 1,200 | a yes in 2% | 40 | 34 | 34 | | | 0 |
| 5,000 | a number | 50 | 4 | 0 | | 4 | 0 |
| 5,000 | a yes in 50% | 50 | 11 | 5 | | 6 | 4 |
| 5,000 | a yes in 10% | 50 | 15 | 11 | | 4 | 4 |
| 5,000 | a yes in 2% | 50 | 38 | 33 | | 5 | 5 |
| all | | 390 | 189 | **156** | 14 | 19 | 25 |

Points short of the fitted truth a planted table, of 16.9: noise 13.5, the search's own 2.8, and 0.6 on tables at the bar.


- **At 1,200 rows it is the rows, if Validation is the judge:** 107 of the 121 tables under the bar. On 14 the rows could
  tell and the search still missed: 6 by choice, 5 by fit, 2 by path, 1 by the menu.
- **What that rule can't say.** On 12 of those 107 "noise" tables, and on 25 of all 156, 53's search is at the bar. Validation couldn't be asked to
  choose the right model there, and a search can still land on it through Training, which has three times the rows. So
  "noise" here means that no rule which judges on Validation could tell, and not that no search could find it.
- **At 5,000 rows 49 of the 68 under the bar are noise** and 19 are the search's: 4 with a number (8% of that cell, under
  the 1 in 10 of the marks), 6 with a yes in 50%, 4 with a yes in 10%, 5 with a yes in 2%. Eleven of the 19 are "several at
  once" or a break moved by a rate. **Which of menu, fit, choice and path each is wasn't asked** at this size but for one
  table (choice): the search that is shown the signal took 14 minutes on it, and I stopped there. So the mark's "a cause
  for each" is met at 1,200 rows and only as far as noise or not at 5,000.

**Where the line is, with no search in it** (`line.py`). The same draws, with the answer key set beside a line in every
Predictor: on how many tables is the planted form told from plain lines on Validation, by 2 standard errors, in at least
half of 200 draws?

| Rows | Target | Planted | Told from plain lines | Of those, at the bar: this, 53's | Not told | Of those, at the bar: this, 53's |
|---|---|---|---|---|---|---|
| 1,200 | a number | 50 | 44 | 24, 19 | 6 | 2, 1 |
| 1,200 | a yes in 50% | 50 | 38 | 22, 14 | 12 | 5, 4 |
| 1,200 | a yes in 10% | 50 | **15** | 1, 4 | 35 | 9, 7 |
| 1,200 | a yes in 2% | 40 | **0** | | 40 | 6, 0 |
| 5,000 | a number | 50 | 48 | 44, 39 | 2 | 2, 2 |
| 5,000 | a yes in 50% | 50 | 48 | 37, 33 | 2 | 2, 2 |
| 5,000 | a yes in 10% | 50 | 41 | 27, 21 | 9 | 8, 7 |
| 5,000 | a yes in 2% | 50 | 23 | 3, 7 | 27 | 9, 9 |

- **The line runs through the rarer outcome.** 1,200 rows with a yes in 10% is 120 yeses in Training and 36 in Validation;
  with a yes in 2%, 24 and 7. Below about a hundred of the rarer outcome in Validation the planted form can't be told from
  lines on most tables, and with 7 on none.
- **Above the line the bar is still far.** Where the form can be told, this search is at the bar on 24 of 44 and 22 of 38
  at 1,200 rows, and on 44 and 37 of 48 at 5,000. The answer key is given its columns and places; a search has to find them.
- **A table "not told" can still be at the bar,** where plain lines already recover 95%: the last column.

### 13.6 Ticket 01's plans and the real tables [here]

**Ticket 01's 23 plans,** as 53's main run laid them out, seed 5656, 138 tables.

| Rows | Target | Tables | This search | 53's |
|---|---|---|---|---|
| 1,200 | a number | 23 | 80.5 | 91.7 |
| 1,200 | a yes in 50% | 23 | 68.7 | 82.5 |
| 1,200 | a yes in 10% | 23 | 54.3 | 63.8 |
| 1,200 | a yes in 2% | 23 | 16.5 | 14.3 |
| 5,000 | a number | 12 | 92.1 | 97.7 |
| 5,000 | a yes in 50% | 11 | 91.0 | 98.2 |
| 5,000 | a yes in 10% | 12 | 90.1 | 96.0 |
| 5,000 | a yes in 2% | 11 | 69.9 | 84.6 |
| all | | 138 | 65.4 | 73.5 |

This less 53's: **-8.1 (-11.9 to -4.6), worse.** It is worse by over 3 points on 61 tables and better on 28.

- **Worst where stores are of kinds:** "three kinds of store" -29.6, "a product in one kind" -30.8, "a crossed weekend"
  -24.0, "takeover at 50" -18.0. Those plans are what a tree with a model for each branch is made for: a part of the rows
  with a relation of its own. This search keeps one model and adds a Segment's level and slopes to it. On the 72 tables
  of plans that part the stores it found a Segment by store in 43, and nothing at all in 6.
- **Worse on "a product" too** (61.2 against 76.3), where it leads on 46's products. At 1,200 rows it took Segments cut
  by the two columns in the product's place. Version 9 guards a joined column against its simpler pieces, and nothing
  guards a product against Segments that look like it.
- **Better on a few:** "slopes of their own" +10.0, "ratio" +8.8, "one bend" +7.0.
- **Why this wasn't seen:** the search was built against 46's open plans, where most effects hold for every row. I ran
  none of 01's plans before the freeze, and said so in the marks.

**The seven real tables,** 51's splits, squared loss on the rows held out. 53's figures are its own forecasts of the same
rows, read from its results.

| Table | Folds | Training rows | This search, against the plain model | 53's, against the plain model | This over 53's |
|---|---|---|---|---|---|
| Wisconsin | 30 | 364 | +50.3% | +0.1% | **+50.1%** |
| `star98` | 50 | 193 | +5.5% | -9.1% | **+16.0%** |
| `modechoice` | 50 | 536 | -46.3% | -48.8% | +4.9% |
| Diabetes | 30 | 282 | +2.0% | +0.2% | +1.8% |
| `fair` | 10 | 4,073 | -0.7% | -1.9% | +1.3% |
| `anes96` | 50 | 604 | -4.8% | -4.5% | -0.3% |
| `randhie` | 10 | 6,400 | +0.1% | +0.3% | -0.2% |

- **Five of seven miss the mark** of 1% over 53's. Folds share rows, so these are means and no intervals.
- **Wisconsin is the plain fault of starting from nothing.** It has 30 number columns that go together. 53's search serves
  the plain model on all of them. This search starts from the Target's level, takes 3 to 7 lines through its gate and
  stops: it loses more than 53's answer in 28 of 30 folds. "Start from the Target's level alone" was this search's first rule
  (11.3), adopted for a yes in 10% on a made table.
- **On `star98` 53's finds structure this search doesn't:** 9% better than the plain model where this one is 5% worse.

### 13.7 The constants, halved and doubled [here]

`sensitivity.py`: 46's open plans at 1,200 rows with a number and a yes in 50%, 50 planted tables, and 120 made tables
with nothing in them, half with two plain lines. These are the tuning tables (seeds 5646), so the level of each row
isn't a result: the differences between rows are. "Caught" is by the loss on fresh rows, as section 11 scored.

| Constant | From | Halved | As it is | Doubled | Tables of 50 that move by over 3 points | False finds in 60 and 60, halved; doubled |
|---|---|---|---|---|---|---|
| The level, 5% | the user's | 86.4 | 89.9 | 90.0 | 4; 3 | 0 and 0; 1 and 0 |
| The charge, 2 a constant | Akaike's | 89.5 | 89.9 | 89.9 | 3; 1 | 1 and 0; 1 and 0 |
| The fewest rows in a part, 40 | picked | 89.9 | 89.9 | 89.5 | 0; 1 | 0 and 0; 1 and 0 |
| The places a scan tries, 9 | picked | **84.4** (4) | 89.9 | 89.4 (19) | 12; 3 | 0 and 1; 0 and 0 |
| The step a place is moved by, a hundredth | picked | 89.0 | 89.9 | 89.8 | 1; 1 | 0 and 0; 0 and 0 |
| The angles between two columns, 4 | picked | 89.8 (2) | 89.9 | 89.6 (8) | 3; 1 | 0 and 0; 0 and 1 |
| Expected of the rarer outcome, 5 | Cochran's | 89.9 | 89.9 | 89.9 | 0; 0 | 0 and 0; 0 and 0 |
| The same where a yes is 10% or 2% | | 62.5 | 63.2 | 61.0 | 7; 19 | 2 and 0; 1 and 1 (as it is: 2 and 1) |

"Could be" is 99.4 (97.2 in the last row), and 28 to 30 of the 50 tables are at the bar in every row but two: 26 with 4
places, and 9 or 10 in the last.

- **The mean doesn't hang on the picked numbers,** but for how many places a scan tries: 4 are too few (-5.5), and 19 gain
  nothing for twice the CPU. Nine it is.
- **Halving the level costs 3.5, and 3.4 of that is one table:** a meter that fails on fresh rows only, where which model
  is served is luck.
- **Single tables hang on them more than the mean shows.** Every setting moves up to 4 of the 50 tables by over 3 points,
  some by 30 or more, and where a yes is rare the floor on the rarer outcome moves 7 and 19 of 50. Which model this search
  serves on one table can turn on how finely it looks. That is a fault of a search that takes one step at a time and never
  goes back, and no constant mends it.
- **False finds stay at 0 to 2 in 60** at every setting.

### 13.8 Cost [here]

One core, Idle priority, a busy machine: the ratios are what to read.

- **A table of 46's:** 3.9 to 6.6 seconds at 1,200 rows and 23 to 33 at 5,000, against 53's 0.9 to 4.9 and 11 to 19:
  **1.8 times 53's over all** (17.3 against 9.4), where I expected 2 to 5.
- **As the rows double,** 8 number Predictors: a table with nothing in it takes 0.9, 2.2, 4.9 and 7.6 seconds at 1,250,
  2,500, 5,000 and 10,000 rows, so about in step with the rows. With a ratio planted: 2.7, 11.9, 25.2 and 34.1.
- **As the number Predictors double,** 2,500 rows: 2.2, 11.2 and 28.9 seconds at 8, 16 and 32 with nothing planted: five
  times, then two and a half. The offers a round scores go from 24,000 to 145,000 to 222,000. Wisconsin's 30 columns
  take 44 seconds a fold at 364 rows.

### 13.9 What went wrong in the run, and what I had expected

- **A crash, mended after the freeze.** The 212th of 216 tables at 1,200 rows stopped the run: the count a deep column's
  chance is taken over outgrew what numpy's logarithm takes. One line (`8072adc7`) uses a logarithm that takes any
  whole number. It changes no table that had run. The five tables left were run with it.
- **A row of an interim report wasn't paired.** I set this search's 50 tables of a cell beside the 33 that 53's had
  finished. The planning session caught it. The reader now counts only tables both have finished (`858a027b`).
- **One run on the tuning tables stopped without a word** after 19 of 150 tables, and ran through when started again. I
  couldn't make it happen twice.
- **A trial of the chooser ran for 100 seconds as a fifth process,** where four were allowed.

| What I wrote beforehand | What came |
|---|---|
| False finds 1 to 3% in noise, 2 to 5% beyond a line, the second perhaps crossing 5% | 1.2% and 1.2% at 1,200 rows. Right, and better |
| Exceeds 53's over all by 3 to 7 points | +0.8, not shown to match. **Wrong** |
| Matches at 5,000 rows | Exceeds in two cells, matches in one, worse in one |
| Unclear with a yes in 2% | Unclear at 1,200 rows; **worse** at 5,000 |
| About 9 tables in 10 at the bar at 5,000 rows with a number; 6 in 10 at 1,200 with a yes in 50%; few with a yes in 2% | 46 of 50; 27 of 50; 6 of 40 and 12 of 50. Right |
| Most tables under the bar at 1,200 rows will be noise | 107 of 121. Right |
| With a yes in 2% at 1,200 rows the fitted truth will seldom be told from a line | On none of 40. Right |
| Ticket 01's plans: unknown, and worse by the whole interval would be a "no" | **Worse:** -8.1 (-11.9 to -4.6) |
| Cost 2 to 5 times 53's, rising with the square of the number Predictors | 1.8 times; five times from 8 to 16 columns |

### 13.10 The better of the two, and a rule that chooses [here]

Not in the marks. The better of the two searches a table recovers 85.0 on 46's 390 tables, where 53's recovers 78.8 and
this one 79.6: +6.2 (4.6 to 8.1) over 53's, and 235 at the bar against 169. That is the most a rule that chooses between
them could have. `chooser.py` asks what a rule that reads only Validation gets. The rule is 53's own for its rival, and it
was written down before a table was run (`06-scripts/chooser-expect.md`): 53's answer is served unless this search's
model loses less on Validation by more than 1 standard error, a Unit at a time.

| Tables | Rule | This search's answer served | Recovered | Less 53's alone |
|---|---|---|---|---|
| 46's plans, 390: 53's alone 78.8, this alone 79.6, the better of the two 85.0 | **the rule: over 1 standard error** | 80 | 79.5 | **+0.7 (-1.7 to +2.2), not shown to match** |
| | shown: any gain | 172 | 81.5 | +2.7 (+0.1 to +4.5) |
| | shown: over 2 standard errors | 23 | 79.4 | +0.6 (+0.3 to +0.9) |
| 01's plans, 138: 53's alone 73.5, this alone 65.4, the better of the two 76.7 | **the rule** | 17 | 73.7 | +0.3 (-0.1 to +0.7), matches |
| | shown: any gain | 49 | 75.6 | +2.1 (+0.8 to +3.6) |
| | shown: over 2 standard errors | 1 | 73.4 | -0.0 (-0.1 to +0.0) |

By cell, 46's plans, by the rule: 53's alone, then what is served.

| | a number | a yes in 50% | a yes in 10% | a yes in 2% |
|---|---|---|---|---|
| 1,200 rows | 82.6, 84.5 | 78.1, 80.5 | 74.3, 76.0 | **18.4, 12.3** |
| 5,000 rows | 97.4, 98.6 | 94.8, 96.4 | 92.5, 93.6 | 80.2, 80.5 |

- **By the mark written first it fails on 46's plans:** the interval isn't above 0. On 01's plans it matches 53's alone, as
  expected: this search seldom wins on Validation there.
- **One cell does it, and in it one table.** With 1,200 rows and a yes in 2% Validation holds about 7 yeses. There the rule
  serves this search's answer on 9 of 40 tables, among them the table where it recovers -383. In the other seven cells what
  is served recovers 0.3 to 2.4 more than 53's alone.
- **A looser rule does better here, and I don't take it.** "Any gain" is above 0 on both sets of plans. It wasn't the rule I
  fixed, and it is a second reading of the same tables.
- **Against what I expected:** +2 to +3 with the interval above 0. It is +0.7 and not shown. I wrote that with a yes in 2% it
  would do nothing either way; it did harm.
- **So choosing between two searches' answers isn't the way to have both.** The choice is made by the same Validation part
  that can't judge a small table or a rare outcome (13.5), and it costs three times 53's CPU. What it gains where
  Validation can judge, 1.1 to 1.6 points in three cells at 5,000 rows, is what a move inside 53's search should aim at.

### 13.11 What I'd do next

**The decision this section was asked for.** Building waits on "a statistically compelling, non-hand tuned answer" from this
search. It has none as a replacement for the search there is. What the confirming run does support, each on tables no
version had seen:

1. **53's search is the one to build on.** It is at least level with this one on 46's plans, better on ticket 01's plans
   by 8 points, and better on five of seven real tables. It is the search [D64](../decisions.md) describes, a branch being
   its rows and its model, and three things it has are what this search lacked where it lost: it serves the plain model
   where nothing beats it (Wisconsin), its fits are shrunk (a yes in 2%), and it has a rival without the column it leans on
   (a meter that fails). Ticket 14 should be built from `53-scripts/moves.py`, and nothing of `06-search/` should be lifted
   into the Toolbox as a search.
2. **One thing is worth carrying over, as a move measured alone: this search's joined columns.** A deeper menu (a ratio of
   a sum, a product over a column), a chance counted over the menu at the column's depth, and a joined column set beside
   every simpler reading of the same Predictors. It is where this search leads on unseen tables: products +9.1 (3.9 to
   14.7), rates +8.5 (-1.2 to +21.3), and a rate three steps deep at the bar on 9 of 16 tables where 53's has none. Rates
   are what 53 itself reports as still failing (10 of 12). Measured as 53 measured each of its moves: in 53's search, alone,
   on new seeds, paired with the search without it, on 46's plans and 01's, with its false finds.
   A rule that chooses between the two searches' answers on Validation isn't the way to have both: by its own mark,
   written first, it isn't shown to help (13.10).
3. **Settle what judges a small table before any more moves.** At 1,200 rows 107 of the 121 tables under the bar are ones
   where a Validation part of 360 rows can't tell the answer key from the model found, and below about a hundred of the rarer
   outcome in Validation the planted form can't be told from plain lines on most tables. No move of either search changes
   that. Two things can: a judge that reads more rows (section 10.2: with 600 rows the full grid chosen by five folds caught
   91.4 where one Validation part caught 85.2), and a Report that says where the line is ("with 24 yeses nothing but lines
   can be shown", which is 53's own first item of what can't be found). The first is the decision section 7 already put to
   the user. I'd measure it before 14 is built, since it changes 14's shape.
4. **Measure 53's false finds where rows share a Unit.** This search found something beyond a line in 18 of 75 such tables
   until its gates read their noise a Unit at a time, and in 1 of 300 after. Nobody has run 53's search on empty tables
   with four rows a Unit. If it fails there, `fits.Left.sure` is the piece to carry over.
5. **Keep the confirming run as the gate for 14.** `confirm-marks.md` and its runners (`hard46.py`, `theirs.py`,
   `beside53.py`, `empty.py`, `causes.py`, `line.py`, `confirm_read.py`) take a search and say, on unseen seeds, what this
   section says. A move goes in when it passes them, and two families of plans are in them, since one wasn't enough.

**What becomes of section 11's drafts.**

| Draft | Now |
|---|---|
| 59 · The Segment map | **Withdrawn as the way to find flags.** On unseen tables 53's flags do better on parity: -6.7 (-11.7 to -2.7). The map's formulas (11.4) stand as a faster way to read the same sets, should 53's flags ever cost too much; they cost seconds now |
| 60 · One currency for steps | **Becomes the move in point 2,** inside 53's search |
| 61 · Forms by fit, and the bar for a place | The "6 more than a line" is gone (13.2). Forms by fit is part of how this search holds its false finds with a yes/no Target; 53's holds its own without it. **Not needed** unless point 2's move brings false finds with it |
| 62 · Looking again (into 57) | **Not shown.** "Several at once": +2.9 (-0.8 to +7.0). 53's 57 stands as drafted there |
| 63 · What Validation is asked | **Withdrawn.** Both of its rules were picked by results. Version 9 keeps a step unless Validation's loss rises |
| 64 · Evidence a Unit at a time | **Measure 53's first** (point 4) |
| 56 · Running sums | Stands as drafted, for cost |

**What I'd say to the user in one paragraph.** I set out to show a better search and didn't. Tuned by hand on one table
of each kind it looked 5 points better than ticket 53's search; with nothing tuned by hand and on tables it had never
seen it is level with it on the kind of table I built it against, and worse on the plainer kinds and on real data. The
work leaves four things that hold: a way of gating that keeps false finds near 1% even where rows share a Unit; a kind of
made column that 53's search should gain; a measurement of where no search can reach your bar and why; and a confirming
run, with its marks written first, that the next search can be put through.

## Recommendations by ticket

The three that matter most are first. **Revised with section 8:** the third is now the depth rules, which take in the old third.

| # | Ticket | Change | Why | Evidence | Strength |
|---|---|---|---|---|---|
| 1 | 14 | The cache holds evidence, never a verdict; the ID covers every part of the Split and is a 16-byte hash; a child's fresh search reads raw columns only | Else the cache changes answers, or shares nothing | 1; `one.py` | **do it** |
| 2 | new 56, then 14 | Fit children, places, folds and Validation losses from running sums; rank a yes/no split by Newton steps from the parent | The largest exact saving | 4, `gram.py` | **do it** (number); **measure first** (yes/no, in the search) |
| 3 | 14, 15 | The depth rules of 8: the second way at most once along a path and only where the ways can differ; halving for splits written down as 8 at most; a made column of three steps at most; the set's bar rises with the ways compared | The worst case falls from the square of the rows to rows times depth: 4,097 branches against 87,381 at a million rows | 8, 1, 5 | **do it** (one departure, three steps, the 8 written down); **measure first** (halving for made columns, the bar) |
| 4 | 14 | A made column's key is its values on a standard scale; its name is the canonical form; never make what rules 3, 5 and 6 call nothing new | Catches every equal pair cheaply | 3 | **do it** |
| 5 | 14 | Keep which orders reached an entry as counts, not lists | Lists grow without limit | 4 | **do it** |
| 6 | 54 | The three steps of 6 | No bound exists; the band may be empty | 2, 6 | **do it** |
| 7 | 55 | Start with "the value over the Segment's usual value" as a made column, and the test of the profile | The shorter answer, with no new machinery | 6 | **do it** |
| 8 | D70 | Correct the note on prior work | It was from abstracts | 2 | **do it** |
| 9 | 53 | Report false finds for both ways beside one, and how often the two ways named the same split | Tells whether 3 is needed | 1 | **do it**, if its run can still say |
| 10 | 07, 10 | A break is kept as a floor with its place in the column's own units; the floor of a ratio is part of its name | So equal ones meet | 3 | **do it** |
| 11 | 12 | Say that a branch's table of columns, not the cache, is what meets the memory limit | Arithmetic | 4 | **leave it**: a note for 14 |
| 12 | 55 | Add "a chain found in one Segment, offered to the others", with its kill test from 53's trail | Depth paid once | 8 | **measure first** |
| 13 | 11 | The sentences for a ninth split, a fourth step and a second way not grown | A limit the Report can state | 8 | **do it** |
| 14 | 14, D67 | The procedure of 9.3 as the one design: the second way opens on evidence (a gate still open, or two close splits) and once along a path; the log names where a second was warranted and not grown | Once a path stays as the backstop and seldom binds | 9 | **do it** |
| 15 | 57, D72 | The test of what is left is the gates read together and is why a branch stops; "one further column, on Training"; the ridge's own sums; no likeness threshold; an unpaid effect is judged in a pair at its branch | The claim is exact only for one column and no hold-back | 9, `left.py` | **do it** |
| 16 | 57 | First why each branch stopped, then an oracle on fresh rows, each with a mark that can end it | The ceiling is 13% of the points lost | 9 | **do it** |
| 17 | 57 | An arm: a child that starts from its parent and goes on, beside both starts | Could save a child's search from nothing | 9 | **measure first** |
| 18 | D34, 46, 53 | Name three rivals (10.6): the full grid, every pair as its stand-in, and 46's as "one ratio, one form a part". Each is reported by the fresh rows, by Validation and by Training with the charge | "Match or beat the grid" then means a grid that holds the answer | 10, `full.py` | **do it** |
| 19 | 58, 14 | Cells of two and three columns at once join the scan, ahead of looking again | The path fault is 8 of our 14 points on 46's 25 tables | 10.4 | **do it** |
| 20 | 14, 57 | No exhaustive block chosen by Validation: every set of the best 12 lost 3 to 6 points to greedy | A short list of the best alone is 12 versions of one effect | 10.2 | **drop** |
| 21 | 14, 54, D68 to D70 | **Don't build the cache,** now with near matches measured: with one order no two branches that aren't in one line share a row, and with both ways 11 pairs in 5 of 135 tables share four fifths. Recommendation 1 is withdrawn but for the ID as a name. **In its place, one rule for 54:** a part that keeps four fifths of its parent's rows starts from its parent's model only | Exact repeats: 0 of 859 (53). Near parts: 25 of 192. The rule saves 11% of the CPU for 0.07 points a table, and 16% for 0.2 at 5,000 rows with a yes in 50% | 11.1, 12 | **drop** the cache; **measure first** the rule, on new seeds |
| 22 | 14, D67 | **Drop the second way,** and with it section 8's limits on routes: effects first -0.2, both ways -0.7 (53). Recommendations 3 and 14 are withdrawn | No gain from either | 11.1 | **drop** |
| 23 | 04, 14, 58 | **Withdrawn as the way to find flags that count together:** the Segment map (draft 59). Keep 53's flags. The map's formulas stand as a faster reading of the same sets, if flags ever cost too much | On unseen tables 53's flags do better on parity: -6.7 (-11.7 to -2.7) | 11.4, 13.4 | **drop** |
| 24 | 14 | This search's joined columns as one move inside 53's search: a deeper menu, a chance counted over the menu at the column's depth, a joined column set beside every simpler reading of the same Predictors. Measured alone, on new seeds, on 46's plans and 01's | Products +9.1 (3.9 to 14.7), rates +8.5 (-1.2 to +21.3), a rate three steps deep at the bar on 9 of 16 tables against none | 13.4, 13.11 | **measure first** |
| 25 | 57 | Looking again and taking a mixed column apart (draft 62) are not shown to help. 57 stands as 53 drafted it | "Several at once" on unseen tables: +2.9 (-0.8 to +7.0) | 13.4 | **leave** |
| 26 | 15, D55 | **Withdrawn:** what Validation is asked (draft 63). Both of its rules were picked by results. Version 9 keeps a step unless Validation's loss rises | | 13.2 | **drop** |
| 27 | 14 | Measure 53's false finds where rows share a Unit, before 14 is built. If it fails, carry over `fits.Left.sure` (draft 64) | This search: something beyond a line in 18 of 75 such tables until its gates read their noise a Unit at a time, 1 of 300 after | 13.3 | **measure first** |
| 28 | 14 | **Build the one search from 53's (`53-scripts/moves.py`). Lift nothing of `06-search/` into the Toolbox as a search** | On unseen tables 53's is level on 46's plans (this less it: +0.8, -2.3 to +3.7), better on 01's by 8.1 (4.6 to 11.9), and better on five of seven real tables | 13.1 | **do it** |
| 29 | 15, 19, the Report | What judges a small table. Measure a judge by folds at 1,200 rows, and have the Report say where the line is: under about a hundred of the rarer outcome in Validation, a form can't be told from plain lines on most tables | At 1,200 rows 107 of 121 tables under the bar are ones a Validation part of 360 rows can't tell. With a yes in 2%: none of 40 can be told from lines | 13.5 | **the user's decision; measure first** |
| 30 | 19 | The confirming run as the gate for any search: marks written first, unseen seeds, 46's plans and 01's, empty tables with shared Units, the real tables, beside the search it would replace. Its runners are in `06-search/` | It turned a lead of 5 points on tuning tables into level | 13 | **do it** |
| 31 | 14 | No rule that chooses between two searches' answers on Validation | +0.7 (-1.7 to +2.2) on 46's plans by a rule written first, at three times the CPU | 13.10 | **drop** |

**Wording to add or replace.**

*14, the cache bullets, replace "The cache is asked with ... no fitted model or prediction" and the two after it with:*

> - *The cache* is asked with the ID, the effects carried in (a sorted set of their names) and the kinds of model allowed. It holds what
>   was worked out and nothing that was decided: the model's number and scores on each part, the trigger's chance, the splits its
>   residuals named with their scores, and the branch's running sums until its parts are made. No fitted model, no prediction, and no
>   "go on" or "stop": the bar of the level is applied when the entry is read, and a branch stopped at a stricter bar is grown on.
> - *The ID* is made from the positions of the Segment's rows in every part of the Split, as a 16-byte hash. No key holds a mask of rows.
> - *A child has two starts, kept apart.* Its own search reads the columns of the Clean dataset alone, and is kept by its rows. Its
>   parent's effects fitted again are kept by its rows and those effects.
> - *A made column* is one with another where their values, on a standard scale with a fixed sign, agree on the branch's rows. Its name
>   is its canonical form ([research 06](../research/06-dynamic-programming-search.md#3-steps-that-commute-on-combined-transforms)), and
>   what that form calls nothing new isn't made.
> - *Two ways at a level,* where they can differ: the residuals before and after the effects name different splits, or the best offers
>   are worth more together than apart (57). Otherwise one way. Each entry counts the orders that reached it and which was first.

*14, Done when, replace the last bullet's first two sentences with:*

> - Two rules that reach the same rows of every part are searched once, and the log names both. Two rules with the same Training rows
>   and other Validation rows share their fits and not their scores. Effects carried in another order find the same entry, and so do two
>   splits. The same rows reached at two depths share their evidence and are judged by each depth's bar.

*14, Blocked by:* add 56.

*15, add:* "The bar for the set rises with the number of ways the search compared on Validation, by 14's figures."

*54:* replace Measure with the three steps of 6, and drop "A bound before a cut-off" with a link here.

*55:* put "one rule for both" first, as a made column, and add the test of the profile before uses 1 and 2.

*D70, replace the last paragraph with:*

> **It has been done for decision trees, and the parts we hoped to borrow don't carry over** ([research 06](research/06-dynamic-programming-search.md)).
> DL8.5 keeps solved parts by the conditions that reached them, GOSDT by their rows, MurTree and STreeD by either. STreeD keeps by the
> way in where a part's cost depends on what was done above, as ours does when effects are carried in. The similar support bound (OSDT,
> GOSDT) and the similarity bound (MurTree) rest on a row costing at most one mistake: with a fitted model in each part and the choice
> made on Validation, none holds, so only the same rows are passed over. The closest work, optimal regression trees with a linear model
> in each leaf (van den Bos and others, 2024), fits leaves from running sums; 56 takes that.
> Sources: [DL8.5](https://cdn.aaai.org/ojs/5711/5711-13-8936-1-10-20200513.pdf), [OSDT](https://arxiv.org/abs/1904.12847),
> [GOSDT](https://arxiv.org/abs/2006.08690), [MurTree](https://arxiv.org/abs/2007.12652), [STreeD](https://arxiv.org/abs/2305.19706),
> [regression trees](https://proceedings.mlr.press/v235/van-den-bos24a.html).

**What I would drop from the present plan.**

- Passing over a near Segment without a fit, at any cut-off (54).
- The cosine of rows (D69, 54): it is the share of rows again.
- A list of every order in every entry (D70): counts.
- Both ways at every level whatever the data say (D67): one departure a path in its place (8). Its worst case is the square of the rows.
- Reading the bounds "in full first" as a step of 54: done here.

## What I couldn't settle

- **How often two ways reach the same rows, and what both ways cost in false finds.** 53 is measuring both. Recommendation 3 rests on
  reasoning until then.
- **The sums inside the real search.** They were checked on plain made tables, not on 03's shapes or 51's steps.
- **The count of chains** is for fixed sizes of each step and positive columns. The canonical form's rules are each checked; that they
  are *all* the rules isn't proven, which is why the key is the values.
- **Two Newton steps** were tried at 5,000 rows and 8 columns, with one kind of split.
- **Papers.** Read in full or nearly: DL8.5, OSDT, GOSDT, MurTree, STreeD, van den Bos 2024, OSRT's bounds, Blanc 2023, van der Linden
  2024, Bartlett 2023, Kronberger 2024, de França 2023, OpenFE, SISSO's main text, AI Feynman. The four arXiv tree papers were read
  through a tool that paraphrases, so check a theorem's wording before quoting it. **Not read, from memory or a second source:** the
  original MOB paper (its package's own account was read), GUIDE, M5, LMT, AO\*'s original, Keijzer's linear scaling, FFX, fractional
  polynomials.
- **Added with section 13.** Which of menu, fit, choice and path each table under the bar at 5,000 rows is: only noise or not was
  asked there. Whether 53's search holds its false finds where rows share a Unit: nobody has run it. Whether this search's joined
  columns help inside 53's search: they lead on unseen tables in this search, which is another thing. Why one run on tuning tables
  stopped without a word and ran through the second time. And whether a judge by folds reaches further than one Validation part at
  1,200 rows in a search, as it did in section 10's full grid at 600.

## Sources

Trees: [DL8.5](https://cdn.aaai.org/ojs/5711/5711-13-8936-1-10-20200513.pdf) · [OSDT](https://arxiv.org/abs/1904.12847) ·
[GOSDT](https://arxiv.org/abs/2006.08690) · [MurTree](https://arxiv.org/abs/2007.12652) · [STreeD](https://arxiv.org/abs/2305.19706) ·
[regression trees with linear leaves](https://proceedings.mlr.press/v235/van-den-bos24a.html) · [OSRT](https://arxiv.org/abs/2211.14980) ·
[MOB](https://stat.ethz.ch/CRAN/web/packages/partykit/vignettes/mob.pdf) ·
[optimal or greedy](https://arxiv.org/abs/2409.12788) · Top-k: Blanc and others, "Harnessing the power of choices in decision tree learning", NeurIPS 2023.
Expressions: [exhaustive symbolic regression](https://arxiv.org/abs/2211.11461) · [the count of unique expressions](https://arxiv.org/abs/2404.17292) ·
[equality saturation](https://folivetti.github.io/files/overparam.pdf) · [exhaustive search with deduplication](https://arxiv.org/abs/2109.13895) ·
[OpenFE](https://arxiv.org/abs/2211.12507) · [SISSO](https://arxiv.org/abs/1710.03319) · [AI Feynman](https://arxiv.org/abs/1905.11481).

---

## Drafts of new tickets

### 56 · Running sums, so a child's fit reads no row

Type: research
Status: open
Blocked by: 53

Design decisions · [D35](../decisions.md#d35---search-cost-is-judged-by-how-it-scales), [D65](../decisions.md#d65---patterns-and-segments-are-looked-for-on-every-training-row), [D66](../decisions.md#d66---each-level-reads-only-its-own-rows-and-must-prove-more)

**Question.** A held-back line needs only the sums X'X, X'y, y'y and n of its rows, and they add up over rows. Can the search fit a
child as its parent less its sibling, score every place of a split from running sums, run its folds as subtractions and read
Validation's loss from Validation's sums, with the same answers and far fewer passes over the rows?

It touches no product code. 14 waits for it.

**Measure,** in 53's search as taken:

- *The same answers.* With the sums and without, the served model is identical on 250 of 46's and 01's tables, a number and a yes/no.
- *Where digits are lost:* a part of 1%, 0.1% and 0.01% of its parent, columns centred once and not. Give the share below which a part
  is fitted on its own rows.
- *A yes/no Target:* splits ranked by one and by two Newton steps from the parent's fit, beside full fits: how often the same split is
  taken, with a yes in 50%, 10% and 2%. The fit that is kept still runs until it converges.
- *03's shapes and 51's steps:* which of their columns can stand in the sums, and what a new made column costs.
- *Cost by scaling:* passes over the rows and CPU as rows double and as columns double, beside today's. Memory at the most open
  branches a run made.
- *A lead, measured apart:* every choice inside the search judged on rows left out of Training, from the folds' sums, with Validation
  read only when the tree is cut back. Percent caught and false finds beside "any gain on Validation". It changes a rule of the map, so
  it goes to the user with its figures and isn't taken here.

**Tables.** 46's open plans and 01's, on new seeds, and tables with nothing planted. Sealed plans stay sealed.

**Done when**

- The rules were committed before the main run, on seeds of its own.
- Sums are taken or left for each of: a child, a place, a fold, Validation's loss, a yes/no ranking, with its figures.
- What is taken is written as steps for 14, with the share of rows below which a part is fitted directly.

**Limits.** At most 10,000 rows, but for the scaling, which doubles from 25,000 to 100,000. Two processes at Idle priority.

### 57 · Where the order of steps matters

Type: research
Status: open
Blocked by: 53

Design decisions · [D67](../decisions.md#d67---effects-and-splits-each-get-their-own-way-at-a-level-provisional), [D70](../decisions.md#d70---the-tree-search-as-dynamic-programming)

**Question.** Two steps can be taken in either order with the same end where what they are worth together is the sum of what each is
worth alone. Where it is less they stand in for each other, and where it is more one order stops early. Does a test of that, on the
best few offers of a branch, say where a second way is worth growing?

It touches no product code. It holds nothing up: 14 is built with one way and a named place for the second.

**Measure,** in 53's search:

- *How often gains don't add.* At each branch, the best four offers (effects and the split) fitted alone and in pairs, on Training.
  The share of pairs worth less than, the same as, and more than their sum, by plan. What "the same" is: within the spread seen in
  tables with nothing planted.
- *Whether it tells.* Among branches where both ways were grown, how often they ended in another model, set against what the test said.
  **Mark, before:** it names four in five of the branches where the ways differ by over half a point, and at most one in five of the rest.
- *The arm:* both ways only where the test, or two different splits named, says so, beside both ways everywhere and one way. Percent
  caught, fits, false finds.
- *For the Report:* where two effects stand in for each other, the sentence that says the other was as good, and how often it is true.

**Tables.** 46's open plans (several at once, close columns and product most of all) and 01's, 250 on new seeds; 600 with nothing
planted.

**Done when**

- The rules were committed before the main run, on seeds of its own.
- The test is taken or left. If taken: its steps for 14, the number of offers it fits together, and its sentence for 11.
- The failure log has these tables, and says which failures of "proposed, not picked" it mended.

**Limits.** At most 10,000 rows. Two processes at Idle priority.

### 58 · Two columns at once, for every pair

Type: research
Status: open
Blocked by: 53

Design decisions · [D63](../decisions.md#d63---where-the-search-breaks), [D65](../decisions.md#d65---patterns-and-segments-are-looked-for-on-every-training-row)

**Question.** 53 looks at flags that count only together by a small, capped search. The decision-tree papers solve two levels at once
from sums over every pair of yes/no columns, in one pass. Can that be done here for the residuals and for the slope of a driving
column, so that every pair is looked at and none is left to a cap?

It touches no product code, and holds nothing up. It is opened only if 53's search leaves failures on parity, or its looks grow faster
than the square of the flags.

**Measure**

- *The sums.* For m flags (yes/no columns, and numbers cut at their median) as a table F of rows by flags: F'F, F'(r·F) and
  F'(r²·F) give the count, the sum and the sum of squares of the residuals r in the corner where both are on, and the other three
  corners follow from each flag's own sums. The same with r·x for the slope of a driving column x. Check against counting each corner.
- *Found.* Parity of two flags, of two numbers, and flags that choose the driver, from 46: the right pair first, how often.
- *False finds.* Every pair is a look: the trigger's chance must count them. Tables with nothing planted and 20, 40 and 80 flags.
- *Three at once:* only among the pairs that scored best, and how many.
- *Cost by scaling:* as rows double and as flags double, beside 53's capped search.

**Tables.** 46's parity plans on new seeds, 01's plans (nothing to find: what it costs), tables with nothing planted and many flags.

**Done when**

- The rules were committed before the main run, on seeds of its own.
- Taken or left beside 53's search: what it mends in the failure log, its false finds, its cost.
- If taken, its steps for 08 and 14.

**Limits.** At most 10,000 rows, but for the scaling. Two processes at Idle priority.

---

## For the user, in plain words

You asked whether the tree search can be turned into a dynamic program: solve each set of rows once, remember it, and reuse it.

**It can, for remembering. It can't, for skipping.**

- **Remembering works, if the search remembers facts and not decisions.** "This model on these rows scored this, and its misses point
  at that split" is a fact. "Stop here" is a decision that depends on how deep the branch is, and you asked for the bar to rise with
  depth. Keep the facts, decide afresh each time, and the search gives the same answer with the memory as without it.
- **A Segment of rows 1 to 501 can't be waved through because rows 1 to 500 were searched.** The papers that do this count mistakes,
  where one row can change the count by one at most. We fit a line, and one odd row can move a line a long way. What we can do is refit
  the old answer on the new rows, which costs almost nothing.
- **The biggest saving is one the plan didn't have.** For a number Target, everything a line needs from a set of rows is a handful of
  totals, like the sums in a regression worksheet. Totals subtract: the weekend rows are all rows less the weekday rows. So once a
  parent's totals are known, each part's model comes free, and every candidate place for a split is scored in one pass. I checked it
  gives the same numbers to 14 digits. For a yes/no Target it isn't exact, but two quick correction steps came within 0.2%.
- **Putting "log of a root" and "half a log" in one box helps less than hoped.** It removes about four in five of the combinations at
  three steps, and a billion remain at 80 columns. What keeps the search small is the cheap score that says which few to try. The
  merging is still worth doing, because it is nearly free: two made columns are the same if their numbers are the same.
- **Order matters in one case only:** when two things are worth more together than apart, like two close columns whose gap is what
  counts. There one order gives up early. A cheap test finds those cases, so the search needn't try both orders everywhere.
- **Trying two ways at every level has a price in false alarms.** Picking the better of two on the same check rows is like taking the
  better of two samples: it looks better than it is. If you keep both ways, the final bar should rise from 0.5 to nearer 1 standard
  error. Ticket 53 is measuring this now.
- **What still isn't found by any order:** things that only show when two or three columns line up, such as a problem only on a cold
  night shift. That is the largest group in the failure log. It needs a step that looks at pairs of columns at once, which can be done
  in one pass (ticket 58).

**On depth, which you asked about.**

- **Your factor of 2 is the right guard where it means two parts a split.** Every split halves the rows, more or less, and a part
  under about 400 rows isn't split again. That is why split routes run out.
- **It is the wrong guard where it means trying both ways at every level.** Then each level has four branches for every one above, and
  the worst case grows with the *square* of the rows: 85 branches at 5,000 rows, 5.6 million at a million.
- **Three rules mend the worst case,** and each is a sentence a Report can say. Take the second way at most once on any route from the
  top down. Ask each further split, and each further made column, to pass at half the chance of the one before, as you set for splits.
  Keep a made column to three steps. The worst case at a million rows is then about 4,100 branches in place of 87,000.
- **There is already a hidden limit of 8 splits in a row.** The chance of a split is read from 999 shuffles, so it can't be shown to be
  under 1 in 1,000, and your halving bar goes below that at the ninth split. It is a fair limit. It should be written down and said.
- **The usual case is small already.** Where nothing is there, the bars let through about a quarter of a false split a table. The rules
  are for the table with many real Segments and many real effects.
- **Depth can be reused between Segments, honestly, when they share no row.** A three-step chain found at one site is offered to the
  others as one step. Because it was chosen without seeing their rows, it is a single test there, and passing it is a replication
  worth saying: "the same rule holds in 7 of 9 sites". Between Segments that overlap there is no such discount. I doubt it pays often,
  since what holds everywhere is found before any split. One count from ticket 53's records would say.
- **What the limits could miss:** a table where six separate made columns all matter (the sixth is refused), a split hidden inside a
  split where each needs the second way, and a ninth level of Segments found by the data.

**On whether the work on a Segment has been done, which you asked next.**

- **Yes, a branch can say "nothing we can try explains more of what is left than luck would".** For a number Target the arithmetic is
  exact for one more column: it is the partial correlation with the residuals, squared. I checked it to 16 digits. With the hold-back
  we use it is slightly off unless worked from the right sums, and for a yes/no Target it is a score test, within about 3%.
- **It is the test the search already runs before each step.** Its new use is as the reason for stopping, and as a flag on the
  branches that stopped while the test still said something was there, because the one step tried didn't hold up on the check rows.
  Those are the branches where work was left on the table.
- **It can't see two things:** what only shows when two columns are taken together, and what we never offer at all. The second is over
  half of the failures.
- **Your fear about pruning has four mends that cost little:** try the next few candidates when the best is turned down, try the best
  four in pairs, drop an early step that a later one made idle, and keep growing below a split before judging it. None of them makes
  the search branch.
- **One thing does make it branch:** carrying an unproven effect down the tree as a route of its own. Judge it together with the next
  step at the same branch instead.
- **I still stand by a second way at most once on any route down,** but opened by evidence: only where a branch stopped with
  something left, or two splits were too close to call. Then it should rarely be needed twice, and the log will say when it was.
- **No similarity threshold is needed.** Similarity only has to pick a few good starting points; the Segment's own rows decide when to
  stop. A threshold that is wrong fails quietly, and a ranking can't.
- **Every second look is a second chance for luck.** Each further try must clear a higher bar, and the final proof uses rows the
  search never chose on, so looking again can't wear it out.
- **The most all of this can win back is small:** about 13% of the points lost on hard tables. A cheap test with an answer key says
  whether it is worth building before anything is built.

**The search I built against the answer key, and what ticket 53's results change.**

- **I wrote a search from nothing and tested it on the hardest tables we may open,** as you asked. At 5,000 rows with a number to
  predict it catches 99.2 of a possible 99.7, with 24 of 25 tables at your bar of 95%. At 1,200 rows with a yes/no half the time it
  catches 88.3 of 99.0, with 17 of 25 at the bar. Ticket 53's search scores 97.7 and 87.1 on its own versions of those tables, so
  the two are close and mine is not shown to be better.
- **It is not finished.** I tuned it on one table of each kind. The check on tables it has never seen is not done, false finds on
  empty tables are not measured, and it has not been run on real data.
- **Why tables fall under your bar.** At 1,200 rows, about two thirds of the shortfall is tables where the held-out rows cannot
  tell the right model from the one found, even when I hand it the right model. One third is the search's own fault: it takes
  several effects in one muddled column, or refuses effects that are each too weak to pass alone.
- **Your idea of a correlation table for Segments works,** in this form: for every row take what the model missed times the
  column, and add those up by group. One table then shows which groupings change which slope. It gives the same answer as checking
  groupings one at a time and leaves almost nothing to fit: in ten empty tables, none of 4,820 entries passed.
- **There are no fixed caps in it.** Where a table has few columns, one calculation reads every combination of every size at once.
  Where it has many, the search works outward from the clearest combinations for as long as the rows allow. The one thing no
  method can do is find a combination of four or more that leaves no trace in any smaller one, without reading them all.
- **Your two per-column ideas, measured.** "Does this column's slope differ between rows", from the column and the Target alone,
  works for a number and cannot work for a yes/no: where two slopes cancel, the chance of a yes is the same everywhere. "The
  column against the Target's rank" picks out the columns that matter and says nothing about where a relation changes.
- **Ticket 53 ends three of my earlier recommendations.** The cache would have saved nothing (no branch ever asked twice for the
  same work). Growing the search two ways gains nothing. So the limits on routes I proposed are not needed either.
- **Every rule in the search has a stated reason and a measurement behind it,** in section 11.3. The weakest is the rule that
  keeps a step when the training rows are overwhelmingly sure and the held-out rows are merely unlucky: it rests on one table.

**Near matches, which you asked me to measure before the cache is dropped.**

- **I ran ticket 53's search on 135 hard tables and kept every branch's rows,** so that any two branches could be compared.
- **Unrelated branches are never near.** With one order of search, two branches are always either one inside the other or
  completely separate. So a cache that looks for a similar Segment elsewhere has nothing to find.
- **What is near is a part and the branch it was split from.** 25 of 192 parts keep four fifths of their parent's rows, and 6
  keep nine tenths. My first write-up said none kept nine tenths; that was before the last set of tables finished, and it was
  wrong.
- **Reusing the parent's model for those parts saves about a tenth of the computing** (11%) and costs almost nothing (0.07
  points a table). On the larger yes/no tables it saves 16%. That is worth having.
- **It is a rule, not a cache.** "A part that keeps four fifths of its parent's rows starts from its parent's model." It needs
  no stored results, no ID and no similarity score.
- **Being near is not being the same.** In the three parts that keep 95% of their parent, a fresh search still beat the
  parent's model every time, by a little.
- **Going further costs real signal.** Reusing for parts that keep half their parent's rows saves 22% and loses 5 points a
  table.
- **Where this could grow:** a table with a small odd group split off a large one, or a table of a million rows. The saving
  already rises from 1,200 to 5,000 rows.

**The confirming run, which decides whether the search I built is the one to build.**

- **It isn't.** I froze the search and wrote down what would count as a pass before making any of the test tables. On those
  tables it is level with ticket 53's search on the hard kind I built it against, and worse on the plainer kind (ticket 01's)
  and on five of seven real datasets. I had written beforehand that being worse on the plainer kind would be a "no".
- **My earlier lead came from tuning.** On the tables I adjusted it on, it looked 5 points better. On tables it had never
  seen, with every hand-picked number taken out, that is gone.
- **What it does well:** it almost never finds something that isn't there, about 1 table in 100, even when several rows
  come from the same Unit. And it is better at one kind of effect, where two or three columns multiplied or divided are
  the answer.
- **What it does badly:** tables where different stores follow different rules, tables where yes is rare, and real data
  with many related columns, where it starts from nothing and stops too early.
- **Where no search can reach your 95% bar.** With 1,200 rows and a yes in 2% of them, the held-out rows hold about 7 yeses.
  On none of 40 such tables could they tell the true pattern from plain straight lines, even when handed the true pattern.
  With a yes in 10% it is 15 tables of 50. With 5,000 rows and a common outcome it is 96 of 100.
- **Running both searches and letting the held-out rows choose doesn't work either.** I fixed that rule before trying it.
  It gained nothing that could be told from zero, because the same too-few held-out rows do the choosing.
- **What I'd do:** build on ticket 53's search. Add my kind of combined column to it as one option, tested by itself.
  Before more search work, decide what judges a small table, since that, and not the search, is what holds small tables
  under your bar. Keep this test as the gate any future search has to pass.

**What I'd ask you to decide:** whether choices inside the search may be judged on rows held out of Training instead of on Validation.
It would stop the two ways from wearing Validation out, and for a number Target it is free. It changes "chosen on Validation", so it is
yours.

**What I couldn't settle** is how often two ways reach the same rows, and what the second way costs in false alarms. Ticket 53 will say.

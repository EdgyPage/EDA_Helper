# 06 · The tree search as dynamic programming: what holds, what to change, what to measure

Written 2026-12-30 for the planning session, on D64 to D70 and tickets 14, 53, 54 and 55. Nothing in the product, the map, the
decisions or a ticket was changed. Scripts and their output are in `06-scripts`, on branch `claude/research-v07-dp-search-c589e7`; seeds start with 56, made rows only, at
most 100,000.

Each claim is marked **[paper]** (read in the paper), **[theirs]** (measured in 41, 46 or 51), **[here]** (measured by a script of
this report) or **[derived]** (reasoned here, not measured).

## The answer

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

## Recommendations by ticket

The three that matter most are first.

| # | Ticket | Change | Why | Evidence | Strength |
|---|---|---|---|---|---|
| 1 | 14 | The cache holds evidence, never a verdict; the ID covers every part of the Split and is a 16-byte hash; a child's fresh search reads raw columns only | Else the cache changes answers, or shares nothing | 1; `one.py` | **do it** |
| 2 | new 56, then 14 | Fit children, places, folds and Validation losses from running sums; rank a yes/no split by Newton steps from the parent | The largest exact saving | 4, `gram.py` | **do it** (number); **measure first** (yes/no, in the search) |
| 3 | 14, 15 | Grow a second way only where the ways can differ; raise the set's bar with the ways compared | Two looks at one Validation | 1, 5; 53's figures when in | **measure first** |
| 4 | 14 | A made column's key is its values on a standard scale; its name is the canonical form; never make what rules 3, 5 and 6 call nothing new | Catches every equal pair cheaply | 3 | **do it** |
| 5 | 14 | Keep which orders reached an entry as counts, not lists | Lists grow without limit | 4 | **do it** |
| 6 | 54 | The three steps of 6 | No bound exists; the band may be empty | 2, 6 | **do it** |
| 7 | 55 | Start with "the value over the Segment's usual value" as a made column, and the test of the profile | The shorter answer, with no new machinery | 6 | **do it** |
| 8 | D70 | Correct the note on prior work | It was from abstracts | 2 | **do it** |
| 9 | 53 | Report false finds for both ways beside one, and how often the two ways named the same split | Tells whether 3 is needed | 1 | **do it**, if its run can still say |
| 10 | 07, 10 | A break is kept as a floor with its place in the column's own units; the floor of a ratio is part of its name | So equal ones meet | 3 | **do it** |
| 11 | 12 | Say that a branch's table of columns, not the cache, is what meets the memory limit | Arithmetic | 4 | **leave it**: a note for 14 |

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
- Both ways at every level whatever the data say (D67), unless 53 shows a gain that the cheaper arm loses.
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

**What I'd ask you to decide:** whether choices inside the search may be judged on rows held out of Training instead of on Validation.
It would stop the two ways from wearing Validation out, and for a number Target it is free. It changes "chosen on Validation", so it is
yours.

**What I couldn't settle** is how often two ways reach the same rows, and what the second way costs in false alarms. Ticket 53 will say.

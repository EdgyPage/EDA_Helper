# 53 · The moves the search lacks

Type: research
Status: resolved
Blocked by: 46

Design decisions · [D34](../decisions.md#d34---judged-against-a-naive-grid-search-not-against-a-fixed-number), [D60](../decisions.md#d60---at-least-as-good-as-codexs-on-the-same-data), [D63](../decisions.md#d63---where-the-search-breaks)

## Question

[46](46-harder-tables-to-break-the-search.md) found that half of the search's failures were never proposed: no move makes the column. Offered ready made, parity goes from about 0 to 99 and products from 85 to 98. Which moves mend that, and what does each cost in false finds and in fits?

It touches no product code. 07, 08, 14 and 15 wait for it.

## Measure

Each alone, then together, in 41's search with 51's columns:

- **Products, sums and differences of two columns,** beside ratios, by 28's cheap ranking. Today's Toolbox has them, and the search measured here left them out.
- **More than one of these a branch,** as long as the residuals ask for it. 41 found that up to four ratios gave +0.1 on 01's plans, which hold one. 46's hold more.
- **Flags that only count together:** two or three yes/no columns, or numbers cut at their median, scored against the residuals as one category or as a sign. Few are fitted. A small, capped search, and not every crossing: say how many it looks at as columns grow.
- **A sum or a difference that bends,** where neither column shows it.
- **A rival without the column the model leans on most,** kept beside it, for a column that fails after it was learned from. On Validation it mends a failure that has begun. Where nothing has failed yet it can only say what the forecast rests on: measure how well it says that.
- **32's right answers turned down at the end** of 46: what turned each down, and whether one bar did most of it.

**What holds each back is false finds.** At most 5% of tables with nothing planted, over the whole search, with lines counted and apart: 46 had 1.5% and 6.8%. Try 51's lead of 1.28 standard errors for the proof of the whole model.

## Tables

- 46's open plans on new seeds, 01's plans, near copies as in 51, and tables with nothing planted, with many flags among them.
- 51's seven real tables, once and at the end: no worse than 51's rule there.
- Codex's own tables: at least its loop's figure on each plan (D60).

Sealed plans stay sealed.

## Done when

- The rules were committed before the main run, on seeds of its own.
- Each move is taken or left with its figures: what it mends, what it costs where it isn't needed, and its fits as columns grow.
- With the moves taken, the search at least matches the strongest naive grid on 46's part, and 51's search on 01's plans and the real tables.
- The moves are written as steps for 07, 08, 14 and 15.
- What still can't be found goes to the user in plain words, with what the Report should say.

## Limits

At most 10,000 rows. Two processes, at the lowest priority, through `tools/side_by_side.py`.

## Comments

- 2026-12-30, measuring, **the moves, the tables, the rivals and the marks, written before the main run.** The Toolbox isn't changed. The scripts are in `53-scripts` (on branch `research/v07-53-moves`): `moves.py` holds the moves, `chosen.py` the ones taken, `designs.py` runs one table, `tables53.py` draws it,
  `trail53.py` says how far each relation came, `main53.py` the runs, `summary53.py` and `failures53.py` the tables, `growth53.py` the cost, `check53.py` a second calculation. The rest are 46's and 51's. "Before" is 51's search: on six tables it gave the same answer to three decimals as 51's own code.
  Development used seeds that start with 53, some 600 tables. No table of seed 5353 has been made, no sealed plan is opened, and no real table has been read.

  **What turned down 46's right answers at the end** (read from 46's raw results, nothing fitted again: `bars.py`). *Not one bar at the end.* Of the 32, 21 were lost inside the search: a split was grown and then pruned. In 9 of the 11 pruned splits that fresh rows would have liked, the split gained by its own branches' models and was
  refused because the plain lines didn't gain too. Moving any bar at the end changes the mean by 0.1 or less, or finds much more in empty tables (18.5% with every bar at "any gain"). A proof of 1.28 in place of 1 changes nothing planted there, and takes the empty tables with a line counted from 6.8% to 4.8%.

  **The moves.** No plan, column or planted place is named in any of them.
  1. **A shorter list of ratios.** 28 has 29 forms a pair. The 16 that straighten a column or a ratio are left out, since 03 bends whatever is chosen. It pays for the rest.
  2. **Joined columns.** In the same list and gate as the ratios: the *product* of each pair, and for two columns that go together by over 0.5 *how far apart they are*, squared. A sum says nothing beside its two lines, so it isn't listed. Instead, for the pairs that count most, *a bend in a weighted sum* is looked for:
     12 directions evenly spread by 9 places, none at equal weights, and the best then made exact. It must beat a bend in either column alone by 8. The bend is what the model is given. If it leads the list, the best other candidate is fitted as the whole model too, and the model says which.
     Each candidate is read as a line and with one bend. The gate is read beside the model's own shapes, and beside plain lines where that finds nothing.
  3. **As many as asked.** After one is taken the gate is read again beside it, until it shuts. A made column joins the next round, so a ratio of a product is reached in two.
  4. **Flags that count together.** Every two of the yes/no columns and of the numbers cut at their median, and every three of the first 40 yes/no columns. For each, how much the misses follow the sign of them all together, for the level and for each number's slope. The clearest 20 have their cuts moved to where they say most.
     The best becomes one category, if a bound that needs no draws (2 exp(-t²/2) for each looked at) is at most 3%, and it says more than each flag alone. The splits then group its levels. Where it says more than the best joined column, it goes first.
  5. **A split that is sure** needs no second word from the plain lines: its own branches gain by over 1.28 standard errors. With it, a proof of 1.28 for the whole model.
  6. **A rival without one column.** The column the served model leans on most, by how much worse Training is fitted with it and all made from it held still. The whole search runs again without it. It replaces the answer if better by over 1 standard error on Validation. Either way the Report can say what the forecast rests on.

  *Every move reads every Training row of its branch* (D65). None reads a sample. The gate's 999 draws are of signs, not of rows.

  **What development dropped.** 28's whole list (the same points, 2.5 times the CPU). Three candidates fitted as whole models (the same, for 50% more fits). The gate beside the shapes alone (1.0 point less at 1,200 rows). Offering the weighted sum and not its bend (03 then missed the bend). A bend in a sum chosen by its score alone (it took the place of true ratios).
  Products before flags always (they stood in for flags badly). Joined columns of a level by two numbers' halves. One seen and kept as it is: on a slope that turns by two numbers, any two of the three can look like the flags at 1,200 rows.

  **Tables,** seeds that start with 5353, 1,121 in a mixed order:

  | | Tables |
  |---|---|
  | 46's open plans, 25, the four kinds of Target, without the cells too hard | 290: one at 5,000 rows and two at 1,200 a cell |
  | This ticket's own, 5: a bend in a weighted sum, one in a difference, a slope turned by two numbers cut at 30% and 65%, one turned by a flag and a number, a product and a ratio. Other columns, weights and places than any sealed plan | 45, no yes in 2% |
  | 01's 23 plans, as in 51 | 138 |
  | 01's plans with three near copies of each planted column, at 0.8, 0.95 and 0.99 | 48 |
  | Nothing planted, 150 a kind of Target, a sixth with 5,000 rows. Of every ten, one with 20 and one with 40 more yes/no columns | 600 |

  Each move alone runs on 135 of the first two. *After the main run:* Codex's own plans but the one with missing values, 17, a number and a yes in 50%, 3 each, beside its loop. The four naive grids on one new table of each of 46's plans, 5,000 rows, a number or a yes in 50%. The seven real tables with 51's splits, once.

  **Judging.** Percent caught on fresh rows, paired by table, 95% bootstrap interval, tables of one draw together. *Matches:* wholly above -0.5. *Exceeds:* wholly above 0. *Real:* squared loss on held-out rows, percent of the plain model's.
  1. With the moves it exceeds the search before on 46's plans, and on this ticket's own.
  2. It at least matches it on 01's plans, and with near copies.
  3. It at least matches the strongest of the four grids on its 25 tables.
  4. Something beyond a line is found in at most 5% of the 600, the whole Wilson interval. The same with a line counted. The 120 with many flags are shown apart.
  5. On Codex's plans it at least matches its loop over all, and has at least its mean on each plan.
  6. On each real table the mean loss is at most 1% above the search before's. Against the plain model and Codex's loop it is shown.
  7. *A move is taken* if alone it exceeds the search before on the families it is for (joined: product, rate, moving break, close columns, several at once, and this ticket's three; flags: parity and this ticket's two; the rival: the failing meter), and its mean on the other families isn't lower by over 0.5. The sure split and the proof are taken if
     they match the same search without them and the false finds don't rise.

  **Shown, and in no mark.** The failure log against each answer key ([D64](../decisions.md)'s form, both searches), what was mended and what broke, by plan. Each split's level, rows and trigger's chance, and which kept ones a bar of 20%, 10%, 5% and half again would have refused. How well the rival names the column that fails. Fits and CPU as columns (10 to 80) and flags (5 to 40) grow, run before this on
  seed 53. The performance log.

  **What is expected,** from development: about +8 on 46's plans (4 to 13), most of it from flags (0 to about 95 on three flags and on two numbers) and from products (80 to 95). Joined columns alone +3 to +5. No gain on "missing", "rate" about level, and "failing meter, from Validation" up by the rival. 01's plans level, but for its two products. False finds as before, 1 to 2%, and about 4% with a line, *at risk by the interval.*
  About 0.7 of the CPU of the search before, and 1.3 with the rival. *At risk:* mark 5 on single plans of 6 tables, and mark 3, since the grids' 25 tables are few. A yes in 2% at 1,200 rows stays lost.

  **Limits.** The main run stops at 3 hours, what follows at 1.5.

- 2026-12-30, measuring, **the results.** The Toolbox is unchanged, no sealed plan was opened, and no rule, table or mark changed after they were written (`2855b960`). Main run: 1,121 tables in 2 hours 15 minutes, none failed. Tables: [53-tables](../research/53-tables/).

  **In short.** With the moves the search catches 78.4 on 46's plans, where it caught 64.8 and 96.5 could be: **+13.6 (6.5 to 21.4)**. With 5,000 rows and a number none of 30 tables fails any more, where 6 did. It costs 0.6 to 0.7 of the CPU, and about as much as before with the rival. It finds nothing more in empty tables.

  **1. The marks.**

  | Mark | Result | |
  |---|---|---|
  | 1. Exceeds the search before on 46's plans, and on this ticket's | +13.6 (6.5 to 21.4) on 290, +13.8 (6.6 to 21.7) on 45. Without the rival +9.0 (3.7 to 15.1) and the same | **met** |
  | 2. At least matches it on 01's plans, and with near copies | +0.1 (-1.4 to +1.3) on 138, without a yes in 2% +0.6 (-0.2 to +1.5). Copies +3.5 (1.1 to 6.8) on 48 | **missed** on 01's, by tables with 24 to 100 yeses. Met with copies |
  | 3. At least matches the strongest of four grids | +13.1 (1.5 to 26.9) over it, on **18 of the 25**. The search before: +1.0 (-6.9 to +7.9) | **met** on what ran |
  | 4. Something found in at most 5% of 600 empty tables, the whole interval | Beyond a line 5, 0.8% (0.4 to 1.9). A line counted 19, **3.2% (2.0 to 4.9)**. Before: 7 and 24. With 20 or 40 more flags: 0 and 3 of 120 (0 to 3.1, and 0.9 to 7.1) | **met**. Not shown for the 120 alone, with a line |
  | 5. On Codex's plans at least matches its loop, and has its mean on each | +2.8 (0.8 to 4.3) on 102. Behind on 2 of 17 plans: "weak" 77.0 against 85.5, "hidden" 96.4 against 97.0 | **met over all, missed on two plans,** each by one table |
  | 6. Each real table at most 1% above the search before | -3.3 to +0.5 | **met on all seven,** by the mean |
  | 7. Each move by itself | below | five taken, **the rival missed by the interval** |

  **2. Each move.** Percent caught, less the same search without it. The first four ran on 135 tables, the last three are read on all 521 planted ones.

  | Move | Where it is for | Elsewhere | False finds | Verdict |
  |---|---|---|---|---|
  | A shorter list of ratios | rates +0.4 (-0.3 to +0.8) | +0.4 (-0.2 to +1.3) | | **taken:** it pays for the rest |
  | Joined columns, one a branch | +3.8 (1.6 to 6.6) | +2.2 (-0.1 to +7.0) | with those below | **taken** |
  | As many as asked | +4.4 (1.7 to 7.8), and +0.9 (0.0 to 2.1) over one | the same as one | 2 joined columns in 600 empty tables | **taken** |
  | Flags together | **+26.9 (14.2 to 33.6)** | +0.4 (0.0 to +1.0) | 0 of 120 with many flags | **taken** |
  | A rival without one column | failing meter +37.5 (0.0 to 56.3) | +0.1 (0.0 to 0.3), never worse in 521 | 1 replaced in 600 | **missed by the letter:** 36 tables, but only 3 draws of columns |
  | A sure split needs no second word | parity 0.0 | +0.5 (0.0 to 1.1) | 5 and 5; a line 19 against 18 | **taken,** but for one more line in 600 |
  | A proof of 1.28 for the whole model | -0.1 (-0.4 to 0.0) over all | | 24 to 19 with a line | **taken** |

  *What joined columns mend:* products 68.6 to 79.9, a bend in a difference 82.6 to 98.1, the gap of two close columns, a product beside a ratio. *What they don't:* a rate (+0.1, -3.2 to +0.9), and with the whole set of moves the rates lost 2.7 (-6.1 to +0.9).
  *A bend in a sum* gained only 0.5: splits and curves had caught 92 already.

  **3. The failure log,** by each answer key ([failure-log.csv](../failures/failure-log.csv), 2,242 rows; [mended.md](../research/53-tables/mended.md)). Of 516 fair tables 295 failed before and 215 do now: **92 mended, 12 that were right now fail.** 01's plans have no fitted true form, so there "possible" is the true curve itself, and some of those failures are the data's.

  | Place | Before | Now |
  |---|---|---|
  | never proposed | 124 | 80 |
  | kept, drawn roughly | 68 | 34 |
  | picked and pruned | 56 | 56 |
  | proposed, not picked | 33 | 37 |
  | right at first, failed later | 14 | 8 |

  - *Mended most:* products 16 of 30, parity 17 of 32, a flag and a number 6 of 6, the failing meter 12 of 27, products in copies 4 of 5, the gap 4 of 7.
  - *Right before, failing now:* rate 5, column order 2 (one draw), and one each of a product in one kind, the failing meter, moving break by a rate and by a shift, and flags that choose the driver. In the rates I opened, the right ratio was offered and Validation refused it by a hair (gains of -0.9 to -4), where fresh rows gain 7 to 38 points by it.
  - *Hardly mended:* several at once, 27 of 32 fail still, and rate 3 deep 10 of 12. Most have 1,200 rows or few yeses. **With 1,200 rows and a yes in 2%, 31 of 36 fail as before.** With 5,000 rows it is 0 of 30 for a number, 4 of 30 with a yes in 50%, 8 of 30 in 10% and 16 of 25 in 2%.

  **4. The rule at the end.** No one bar turned down 46's right answers (above, before the run). Letting a sure split pass and asking 1.28 of the whole model are the two changes. What is left are right answers that Validation refuses by luck. The clearest is the "weak" table that costs mark 5:
  a model 4.0 standard errors better than the average on the rows Training left out, refused since it didn't gain on Validation, and the average served. That cost 77 points.

  **5. The column that fails.** Where the served model reads the meter, the meter is named first in 23 of 30 tables. When it dies at Validation the rival takes over in 6 of 12, and 30.9 becomes 74.2.
  It also won in 10 of the 24 where the meter still worked on Validation: a good meter hides the relation under it, and the search without it finds the real one, which does better. *What it says beforehand:* over other tables the answer without its first column catches about half as much (80.5 against 41.8 on 46's plans).

  **6. Real tables,** squared loss less the plain model's, percent of it. Folds share their rows, so every interval but two holds 0.

  | | With the moves | Before (51's rule) | Codex's loop |
  |---|---|---|---|
  | Wisconsin | +0.1 | +0.7 | 0.0 |
  | Diabetes | +0.2 | -0.1 | 0.0 |
  | `fair` | -1.9 | -2.1 | -1.7 |
  | `randhie` | +0.3 | +0.4 | 0.0 |
  | `anes96` | -4.5 | -4.6 | -6.1 |
  | `star98` | -9.1 | -9.6 | -7.9 |
  | `modechoice` | -48.8 | -45.5 | -27.8 |

  The moves change little on real data: better by the mean on three, worse by at most 0.5 on four. Codex's loop is still ahead on four, by 0.1 to 1.6. So [D60](../decisions.md#d60---at-least-as-good-as-codexs-on-the-same-data) isn't met there.

  **7. Growth** (one table, on the development seed; [growth.md](../research/53-tables/growth.md)). CPU seconds at 5,000 rows:

  | Number columns | 10 | 20 | 40 | 80 | Yes/no columns | 5 | 10 | 20 | 40 |
  |---|---|---|---|---|---|---|---|---|---|
  | Before | 10 | 38 | 148 | not run | Before | 12 | 14 | 18 | 34 |
  | Short list alone | 4 | 13 | 33 | 115 | | | | | |
  | All the moves, no rival | 5 | 17 | 53 | 186 | All, no rival | 7 | 9 | 14 | 33 |
  | of it the flags | 0.05 | 0.2 | 0.6 | 3 | of it the flags | 0.06 | 0.1 | 0.7 | 5 |
  | Fits | 464 | 612 | 769 | 1,130 | Fits | 541 | 674 | 938 | 1,459 |
  | Joined columns looked at | 1,695 | 5,855 | 22,719 | 89,759 | Flags looked at | 2,509 | 7,899 | 44,054 | 319,364 |

  Fits grow slowly. What is looked at grows with the square of the number columns, and for flags with their cube up to 40. The list is made a block of pairs at a time, so it is never held whole. Over the main run the CPU was 0.70 of before at 5,000 rows and 0.61 at 1,200, and 1.11 and 0.88 with the rival. A grid took 258 seconds a table, where the moves took 14.

  **8. Asked for later, in no mark.**
  - *The rising bar* (20%, 10%, 5% and half again, D66) would have refused **2 of 149 kept splits:** one of "a bend moved by store" (chance 0.19 at level 2, worth +1 point) and one of "parity, three flags" (0.20, -5). In the search before, 2 of 194. It costs nothing here.
  - *Effects first, or a split first?* ([orders.md](../research/53-tables/orders.md), 135 tables.) Always the effects first: -0.2 (-0.7 to +0.1). Both ways grown at every level: -0.7 (-2.5 to 0.0), since the two ways are tried one after another on Validation, so a lucky split can win. Any two of them are within half a point in 131 or more of the 135.
    **Splits no longer stand in for missing effects:** where every effect holds for every row the search before split in 6 of 101 tables, and now in 1, in 0 with effects first and in 3 with both. Those tables still miss 25 points, by effects that are never asked for or are refused, and not by a split.
    With nothing planted all three orders found the same in 120 tables (1, and 5 with a line).
  - *A cache* of the same rows with the same effects would save nothing: no branch of 859 asked for that. 10 asked for the same rows from other effects, all with both ways. Both ways cost 1.1 to 1.3 times the CPU.
  - *No move reads a sample* (D65).

  **9. What still can't be found, for the user.**
  1. Few yeses: with 24 in Training nearly nothing but lines can be shown. The Report should say so.
  2. Four to six effects in 1,200 rows: it keeps about one of them in its full form and catches 59 to 68, no more than before. With 5,000 rows it keeps 3 to 4, and catches 85 to 89.
  3. Flags that count together past three, or three of which one is a number cut in two, aren't looked for, nor threes beyond the first 40 yes/no columns. The Report should say how many sets it looked at.
  4. A ratio whose top is itself a sum, unless one of the parts shows first.
  5. A sensor that dies after everything was checked. It can say what the forecast rests on, and what is left without it.
  6. A weak relation (5% of the signal) is sometimes answered with "nothing found".

  **10. As steps.**
  - **[07](07-ratios-near-zero-and-both-ways.md), joined columns.** On the branch's rows: (a) for each pair 13 ratio forms, no straightening, and the product; for a pair correlated over 0.5 also the squared gap of the two on their own scales. (b) 28's gate over all at once beside the model's own terms; if shut, beside plain lines. (c) The best by likelihood, 3 to 10 within 8, and the two best products,
    each read as a line and with one bend at a tenth to nine tenths, 4 less for the bend. (d) For the pairs of the best two and of those products, a bend in a weighted sum: 12 directions by 9 places on scales with what the two share taken out, then made exact; only if over 8 better than a bend in either. (e) The best by Training's rise and Validation's likelihood together. If that is a sum, fit the best other as the whole model too, and let the model choose.
    (f) Keep it on any gain on Validation. (g) Again from (b), with what was made as one more column, until the gate shuts. Make and score the pairs in blocks.
  - **[08](08-flags-beside-the-number.md), flags.** Every two of the yes/no columns and the numbers above their median, every three of the first 40 yes/no columns. For each, the sum over rows of the misses times the flags' signs times a slope's column (or 1 for the level), over its spread by Unit. Leave out a slope along its own flag or a close copy of it, two close columns, and the level for two numbers.
    Take it if 2 × looks × exp(-t²/2) is at most 3% and it beats each flag alone. Move the cuts of the best 20 to where they say most, then take the best. A flag alone stays as 08 has it.
  - **[14](14-segments-found-by-the-data.md), splits.** The set of flags is one category, offered to the splits, which group its levels. It goes before a joined column if its t² is over that one's likelihood rise. A split stays if its branches' models gain on Validation and either the plain lines do too or the gain is over 1.28 standard errors. The rising bar can be used as decided.
    Whichever is worth more on Training goes first, as now.
  - **[15](15-the-router-and-its-rivals.md), the end.** A proof of 1.28 in place of 1. The rival: hold each column, and all made from it, at its average on Training; name the one that hurts most; search again without it; it replaces the answer if over 1 standard error better on Validation. Name that column in the Report, with what is caught without it. **Whether to take it is for the maintainer,** since it missed its mark by three draws and costs one more search.

  **11. Checks.** `check53.py` shares no code with the summary: the same means and counts, intervals within 0.5. 20 tables drawn at random and run again were identical in every score, answer and stage. The search before gives 51's own real losses again.

  **12. What weakens this.**
  - **The runs after the main one took 2 hours 38 minutes, not 1.5.** The builds had the machine for long stretches, and the orders were asked for later. 45 minutes of the main run's 3 hours were unused.
  - *The grids ran on 18 of 25 tables.* I stopped the last after 20 minutes. The missing ones lean to tables with more columns. The grids don't make products or joined flags, so part of the margin is what they lack.
  - 46's families were developed on, on other seeds. This ticket's five plans are new but mine. The sealed half is the real test, and waits for 19.
  - A family has 3 draws of columns, so its interval is rough. In "parity, two numbers" the cut is at the median, where the move starts. Cut at 30% and 65% instead it went from 59.0 to 75.5.
  - Growth is one table a size. Missing values, classes and black-box searches weren't run.
  - After the protocol only how many processes run, a filter by name and more rows in the summary's tables were changed in its scripts, and `first53.py`, `each53.py` and `pack53.py` were added.
  - The raw results and the whole performance log are in `v07-53-main-results.zip`, outside git.

  **13. Leads, seen afterwards and not tried on fresh tables.** (a) Of 148 joined columns that Validation refused, 40 were worth over 10 when Training's gain, less 2 a constant, was added to it. By fresh rows 18 of those were over 5 points better and 6 worse, and none was in an empty table. Reading the two together, as 28 does for its choice, may mend the rates.
  (b) A model proven by 3 or more standard errors on the rows Training left out could skip the last look at Validation.
- 2026-12-30, maintainer, **checked.** Recomputed from the raw results by separate code: 64.8 to 78.4 on 46's plans, 76.0 to 89.7 on this ticket's own, 89.0 to 92.5 with near copies, 73.1 to 73.2 on 01's; something beyond a line in 7 and 5 of 600 empty tables, anything in 24 and 19; the three orders 70.3, 70.1 and 69.6 on 135. All match.
- 2026-12-30, by [D64](../decisions.md#d64---every-failure-is-logged-against-the-answer-key): add this ticket's tables to [the failure log](../failures/README.md), before and after the new moves, and say by plan which failures are mended and which are new.

# 51 · Real, wide data: columns that repeat each other

Type: research
Status: resolved
Blocked by: 41

Design decisions · [D34](../decisions.md#d34---judged-against-a-naive-grid-search-not-against-a-fixed-number), [D58](../decisions.md#d58---recursion-pays-a-little-and-the-search-fails-on-wide-real-data)

## Question

How does a branch find its own model where columns go together, so that the search is never clearly worse than a plain model held back with a ridge?

[41](41-the-one-search-measured-whole.md) lost to a plain model on both public tables in 20 of 20 repeats. On Wisconsin's 30 columns, which repeat each other, its loss was 0.103 against 0.021, and the one model kept no column in 45 of 50 fits. 03 keeps a line only where its own slope is proven beside
all the others, and where two columns say the same, neither is. Codex's loop starts from a model on every column and adds to it, and had 0.021.

It touches no product code. **10 and 15 wait for it,** since they would build the rule that failed.

## Compare

As the model a branch starts from and adds to:

- 03's rule as it is;
- **a ridge on every column as the floor,** with shapes, breaks, ratios and splits added for what it misses, and kept by 32's rule;
- 03's rule with the ridge as the plain reference at the end (41's lead: Wisconsin fell to 0.0212 and the made tables didn't change);
- groups of columns that go together kept or dropped as one, with one of them named to stand for it.

**What a person reads matters as much.** A ridge on 30 columns is an equation, and a long one. For each, say how many columns the model reads, and whether the search can shorten it at no loss.

**And whether a line needs proof.** 41 served something in 1.3% of tables with nothing planted, and a line or more in about 5.8%. Measure the 5% limit with lines counted, and what holding to it costs.

## Tables

- 01's plans, on fresh seeds: no worse than 41's search there (D34's -0.5).
- 46's open family *close columns*, and 01's plans with each planted column given one, three and ten near copies, at correlations of 0.5, 0.8, 0.95 and 0.99.
- Tables with nothing planted, whose columns go together.
- **Real data that ships with the libraries we have,** nothing downloaded: develop on diabetes and Wisconsin, already seen. Then, once and at the end, `fair`, `randhie` (a sample of 10,000 rows), `anes96`, `star98` and `modechoice` of statsmodels. Name their Targets and columns before any is opened. `modechoice`'s four rows a traveller are one Unit.

## Rivals

The plain model on the same rows, a ridge, today's Toolbox search at its defaults, a boosting, Codex's loop.

## Done when

- The rules were committed before the main run, on seeds of its own.
- On every real table the readable search is no worse than the plain model by over 1% of its loss, or the miss is here with why.
- On made tables it at least matches 41's.
- The rule is written as steps for 10 and 15.
- At most 5% of tables with nothing planted find something, lines counted apart.

## Limits

At most 10,000 rows. Two processes, at the lowest priority, through `tools/side_by_side.py`.

## Answer

**A branch adds its columns one at a time, held back, and lets rows it left out say how many. The model as a whole must prove itself, and no line has to.** On all seven real tables its loss is at most 0.7% above a plain model's, where 41's search was 495% above on Wisconsin.
On made tables with near copies it catches 7.6 points more than 41's search (5.2 to 10.2), and without copies about the same: +0.8 (-1.0 to +2.5), which is not shown to match.

**The cause.** 03 keeps a column only if it proves what it adds beside all the others. Two that say the same each add nothing beside the other, so both go. Small effects that only count together go too. A missing ridge in the plain reference made it worse on Wisconsin.

**The rule, as steps for [10](10-breaks-as-features.md).** At a branch, on its own rows, after 03's search for shapes:
1. Put each number (its line or its shape) and each category's levels on a standard scale, with a ridge of 1. A yes/no Target's working response for 03's gate comes from a fit with the same ridge.
2. Start from the average. Add the column the misses ask for most, less 2 for each constant. Fit again. Go on until all are in.
3. Do that in five folds of Training, whole Units together, and forecast the fold left out. The least log likelihood loss names how many columns.
4. Keep *every* column instead, unless the shorter model is better by over 1.5 standard errors on those rows.
5. 03's proven columns, with no ridge, stand before either. What 4 gives replaces them only if better by over 1 standard error on the same rows. If it isn't, try the shorter model of 3 the same way.
6. A child does the same on its rows, beside its parent's terms fitted again.
7. Give every line of a split and of the slopes that vary a ridge of 1.

**And for [15](15-the-router-and-its-rivals.md), at the end:**
1. The one model must beat the average by over 1 standard error on the rows Training left out. If not, the average stands in its place.
2. The plain reference is a ridge of 1 on every column. It and the slopes that vary need over 1 standard error on Validation, the set over 0.5, as in 41.
3. Whatever is served must beat the average by any gain on Validation. If not, the average is served, and nothing is said to be found.

| Squared loss, less the plain model's, percent of it | New rule | 41's search | Ridge floor | Codex's loop | Today's Toolbox (part) | Columns read, of |
|---|---|---|---|---|---|---|
| Wisconsin | **+0.7** | +494.5 | -0.0 | +0.0 | +57.7 | 29.0 of 30 |
| Diabetes | **-0.1** | +1.6 | -0.5 | -0.0 | +9.8 | 9.0 of 10 |
| `fair` | **-2.1** | -2.0 | -1.7 | -1.7 | -0.6 | 5.0 of 8 |
| `randhie` | **+0.4** | +0.3 | +0.5 | -0.0 | +12.1 | 7.3 of 9 |
| `anes96` | **-4.6** | -1.5 | -3.7 | -6.1 | +7.3 | 4.5 of 10 |
| `star98` | **-9.6** | -3.4 | -11.3 | -7.9 | -1.3 | 12.0 of 20 |
| `modechoice` | **-45.4** | -41.8 | -40.7 | -27.8 | -72.7 | 5.1 of 7 |

## Comments

- 2026-12-30, measuring, **the cause, the designs, the tables and the judging, written before the main run.** The Toolbox is not changed. The scripts are in `51-scripts` (on branch `research/v07-51-close-columns`): `held.py` finds the columns, `own_columns.py` puts that beside 03's shapes,
  `one.py` is 41's search with it as a choice, `compared.py` one table with every design on it, `real.py` the real tables, `main.py` the run, `judging.py` and `summary.py` the rules and tables, and `check.py` a second calculation. The rest are 41's, with a ridge where one was missing.
  Development used seeds that start with 51, diabetes and Wisconsin ([development.md](../research/51-tables/development.md)). No table of seed 5151 has been made, and nothing has been fitted to the five new real tables.

  **The cause.** 03 asks each column to prove what it adds beside *all* the others. Two near copies each add nothing beside the other, so both go. With three copies at 0.95 a line that caught 79 caught 61, and with a yes in 10% it fell from 85 to 35. The same rule drops many small effects that only count together:
  on diabetes it reads 3 to 4 columns of 10 and loses 17%. A ridge alone isn't the cure: on made tables it reads what holds nothing, and at 1,200 rows it loses 3 to 30 points to a short model. Two smaller faults: the plain reference and the splits' lines had no ridge, so on Wisconsin, where the outcomes are told apart nearly without a miss, they explode.

  **The new rule, for a branch's own columns.** 03's search for shapes stays. Then, in place of "keep what is proven":
  1. *Hold back.* Every column (a number's line or shape, a category's levels) is put on a standard scale, with a ridge of 1. So are the lines of a split and of the slopes that vary.
  2. *Put them in order.* Start from the average. Add the column the model's misses ask for most, less 2 for each constant, and fit again. A copy of a column already in is asked for no more.
  3. *Say how many.* Five folds of Training, whole Units in one fold: order and fit on four, forecast the fifth. The least log likelihood loss names the length.
  4. *Every column stays, unless* the shorter model is better by over 1.5 standard errors on those rows.
  5. *03's proven columns stand first.* What 4 gives replaces them only if it is better by over 1 standard error on the same rows. (If it isn't, the shorter model of 3 may.)
     While they stand they aren't held back: a ridge of 1 shrank a gap between two close columns, and lost 8 points on 46's.
  - *A child* looks for its own columns the same way, on its own rows.
  - *At the end:* a ridge on every column is the plain reference (over 1 standard error, as before), the slopes that vary need 1 and the set 0.5.
  - **No line needs proof of its own. The model as a whole does:** the one model must beat the average by over 1 standard error on the rows Training left out, and whatever is served must beat it by any gain on Validation. Else the average is served, and nothing is said to be found.

  **The designs,** each through 41's whole readable search on the same rows:
  *41's search,* as it was. *41's with a ridge as the plain reference at the end.* *The new rule.* *A ridge on every column as the floor,* with shapes, ratios and splits added. On real tables also *the new rule without step 4,* so always as short as pays. Groups kept or dropped as one were tried in development:
  adding columns one at a time already leaves one to stand for its group, and leaving copies out of the splits gained nothing.

  **The rivals,** on the same rows and columns: the plain model (least squares, or scikit-learn's logistic regression at its default), a ridge, a small boosting, Codex's loop with its own choice, and today's Toolbox at its defaults, by the first of its leaderboard, whatever kind it is. The Toolbox takes 10 to 40 seconds a table, so it runs on a part:
  01's plans and the ones with three copies at 1,200 rows with a number and a yes in 50%, and the first two repeats of each real table (one for `fair` and `randhie`).

  **Made tables,** seeds that start with 5151, 20% signal, Validation a third of Training, 4,000 fresh rows:
  - *01's plans:* 41's 23, one a type and size (184). A number, and a yes in 50%, 10% and 2%; 1,200 and 5,000 rows.
  - *With near copies:* each planted column gets 1 or 3 copies at 0.5, 0.8, 0.95 and 0.99, 8 plans, 2 tables each of a mixed type and size (128); and 10 copies, 4 plans, 1,200 rows (16). Columns are shuffled.
  - *46's close columns,* both plans, by `open_plans()`: 3 a type and size (48). Its Confirmation and fresh rows are read as one.
  - *Nothing planted:* 600, 150 a type, a sixth with 5,000 rows. In four of five, three columns have three copies each, at each of the four correlations.

  **Real tables.** Five folds, repeated. Four fifths of the rest is Training and one fifth Validation, whole Units. Diabetes and Wisconsin: 6 repeats, on the folds and rows of Codex's 51. The new five, from their documentation alone, run once, after all else:

  | Table | Target | Columns | Unit | Rows, repeats |
  |---|---|---|---|---|
  | `fair` | any affair: `affairs` above 0, yes/no | `rate_marriage`, `age`, `yrs_married`, `children`, `religious`, `educ` as numbers; `occupation`, `occupation_husb` as categories | a row, one woman | 6,366, 2 |
  | `randhie` | `mdvis`, visits to a doctor, a number | `lncoins`, `lpi`, `fmde`, `disea` as numbers; `idp`, `physlm`, `hlthg`, `hlthf`, `hlthp` as yes/no | a row: the person isn't named, so a person's years may fall in two parts | 10,000 drawn by seed 5151, 2 |
  | `anes96` | `vote`, yes for Dole | `popul`, `TVnews`, `selfLR`, `ClinLR`, `DoleLR`, `PID`, `age`, `educ`, `income`, `logpopul`, all numbers. The last repeats the first | a row, one person | 944, 10 |
  | `star98` | share of students above the median: `NABOVE` over `NABOVE` and `NBELOW`, a number | the other 20, its 8 products of columns among them | a row, one district | 303, 10 |
  | `modechoice` | `choice`, yes/no | `ttme`, `invc`, `invt`, `gc`, `hinc`, `psize` as numbers; `mode` as a category. `gc` is made from `invc` and `invt` | the traveller, four rows | 840, 10 |

  **How it is judged.** *Made:* percent caught on fresh rows, paired by table, 95% bootstrap interval. *Matches:* wholly above -0.5. *Exceeds:* wholly above 0. *Real:* squared loss on held-out rows, less the plain model's on the same rows, as a percent of it. The interval is the wider one for folds that share fitting rows (Nadeau and Bengio).
  1. **Real tables.** The mean loss of the new rule is no more than 1% above the plain model's, on each of the seven. The interval is shown, and will often be too wide to prove it.
  2. *01's plans:* the new rule at least matches 41's search.
  3. *Near copies:* it exceeds 41's search, and at least matches the ridge floor. On 46's close columns it at least matches both.
  4. *It exceeds* the plain model, the ridge, Codex's loop and today's Toolbox on 01's plans and on the copies.
  5. *Honesty:* a shape, ratio, split or slopes that vary served in at most 5% of the 600, the whole Wilson interval; and the same with a line counted.
  6. *Proof costs little:* the new rule with proof at least matches itself without.
  - Shown: numbers and yes/no apart, with and without a yes in 2%, by copies and correlation, columns and constants in what is served, fits and CPU, the log ([D56](../decisions.md#d56---a-performance-log-and-how-much-signal-a-model-recovered)). A miss is a miss. A better rule seen afterwards is a lead.

  **What is expected.** The new rule wins: about level with 41's without copies (+1, -1 to +4 in development), 7 to 20 points ahead with them, level or half a point behind on 46's close columns, which 03 can prove, and 2% of empty tables with a line counted. The ridge floor is expected to be best on Wisconsin and diabetes, by 1% or so, and to lose 5 to 10 points on made tables.
  *At risk:* mark 1 on Wisconsin (+0.5% in development, where a bar of 1 in step 4 had +3.7%), and on `star98`, where 194 rows have 20 columns. The models for real tables stay long: 29 of 30 columns on Wisconsin.

  **What it can't decide:** a single plan has 8 tables. A real table is one table, however many folds. Black-box searches aren't run again. Not run: missing values, classes, a Split by time, over 5,000 Training rows but for the real ones.

- 2026-12-30, **the results.** The Toolbox is unchanged. The made tables and the two seen before took 2 hours 7 minutes at two Idle processes, the five new ones 17 minutes. No rule, table or mark changed after they were written (`2e280856`).
  Tables: [judged.md](../research/51-tables/judged.md) has the marks, [real.md](../research/51-tables/real.md), [made.md](../research/51-tables/made.md) by copies, size and plan, [length.md](../research/51-tables/length.md), [cost.md](../research/51-tables/cost.md),
  [performance.md](../research/51-tables/performance.md) the log summed up, and [after.md](../research/51-tables/after.md) what was read later.

  **Eight folds of the new tables crashed at first,** 5 of 10 of `randhie` and 3 of 50 of `modechoice`, in every design or nearly, by two faults carried over from 04 and 03: a group of levels that is empty beside a flag, and a break where no place gains anything.
  Both were mended, only where they had crashed, and those eight were then run. The other results were seen before that. With them `randhie` went from -0.2 to +0.4 and `modechoice` from -46.2 to -45.4. **10 and 14 need both mends.**

  **1. The marks.**

  | Mark | Result | |
  |---|---|---|
  | 1. On each of seven real tables, a loss at most 1% above the plain model's | -45.4 to +0.7 | **met on all seven,** by the mean |
  | 2. 01's plans: at least matches 41's search | +0.8 (-1.0 to +2.5) on 184. Without a yes in 2% +0.7 (-0.0 to +1.7) on 138 | **missed.** Met without a yes in 2% |
  | 3. Near copies: exceeds 41's search, and at least matches the ridge floor | +7.6 (5.2 to 10.2), +12.3 (10.2 to 14.5) on 144 | **met** |
  | The same on 46's close columns, at least matches both | 41's -1.1 (-4.8 to +2.0), floor +16.1 (10.8 to 22.6) on 48. Without a yes in 2%, 41's +0.1 (-0.4 to +0.7) | **missed against 41's.** Met without a yes in 2% |
  | 4. Exceeds the plain model, ridge, Codex's loop and today's Toolbox | 01's plans +42.7, +42.7, +13.8 (11.2 to 16.4), +42.5; copies +44.7, +44.7, +15.9 (13.1 to 18.7), +52.3 | **met** |
  | 5. Something found in at most 5% of tables with nothing planted | 5/600, 0.8% (0.4 to 1.9) | **met** |
  | The same with a line counted | 26/600, 4.3% (3.0 to 6.3). 41's search 72/600, 12.0% | **missed** by the interval, the share itself is under 5% |
  | 6. Asking for proof at least matches not asking | 01's plans -0.6 (-1.4 to -0.1), copies 0.0, close columns -2.2 (-5.6 to 0.0). Without a yes in 2%, 0.0 everywhere | **missed,** by tables with 18 to 30 yeses alone |

  **2. How sure the real tables are.** Folds share their fitting rows, so the honest interval is wide. Only on `fair` (-2.8 to -1.3) and `modechoice` (-59.3 to -31.5) is the new rule shown to be better than the plain model. On the others it holds 0, and reaches past +1%:
  +3.6 on Wisconsin, +2.5 on diabetes, +1.8 on `randhie`, +3.8 on `anes96`, +5.7 on `star98`. So "no worse by over 1%" is what was measured, and isn't proven. Each is also one table, however many folds.
  - Against 41's search it is lower on six of the seven and level on `randhie`.
  - *On `modechoice` a boosting is far better:* -59% on every fold, and today's Toolbox, which picked a boosting each time, -73% on 10 folds. That is for the black-box search (D52). A traveller's four rows compete with each other, and no readable move of ours says so.
  - Codex's loop is ahead by 1.5% on `anes96` and by under 1% on Wisconsin and `randhie`, level on diabetes, and behind on the other three. Today's Toolbox picks by AUC or median error and not by this loss, which costs it on `randhie`.

  **3. By how close the copies are.** Percent caught, on 16 tables a row (4 with ten copies):

  | Copies, correlation | New rule | 41's | Ridge floor | Columns read, new and 41's |
  |---|---|---|---|---|
  | 1 at 0.5; 0.8 | 97.1; 94.5 | 97.3; 94.5 | 86.4; 84.5 | 2.1 and 2.1; 2.7 and 2.6 |
  | 1 at 0.95; 0.99 | 96.0; 94.3 | 89.9; 80.2 | 87.2; 83.4 | 2.4 and 4.0; 2.3 and 4.8 |
  | 3 at 0.5; 0.8 | 92.3; 90.4 | 86.9; 83.3 | 78.4; 78.4 | 2.3 and 1.9; 2.4 and 3.3 |
  | 3 at 0.95; 0.99 | 94.5; 90.2 | 87.0; 77.6 | 84.3; 81.9 | 4.1 and 6.2; 4.8 and 11.8 |
  | 10 at 0.5; 0.8 | 96.5; 82.1 | 96.5; 54.5 | 69.6; 46.2 | 2.5 and 2.5; 2.5 and 35.5 |
  | 10 at 0.95; 0.99 | 82.1; 96.7 | 55.6; 89.8 | 60.2; 78.1 | 2.8 and 17.0; 2.2 and 17.2 |

  - One copy at 0.8 or less does no harm to 41's search. From 0.95, or with three copies, it does.
  - With copies the Segments planted were found exactly in 17 of 20 tables at 1,200 rows, against 7, and 16 of 16 at 5,000, against 12. Without copies they are the same: 14 of 36 and 28 of 36 for both.
  - By Target, copies: a number +3.7 (1.5 to 6.3), yes/no +9.5 (6.1 to 13.1). 01's plans: a number 0.0 (-0.2 to +0.3), yes/no +1.1 (-1.2 to +3.4).
  - *A ridge on every column as the floor* never fails on real tables, and loses 9.5 points on 01's plans, 6 for a number. It reads what holds nothing.
  - *41's search with a ridge at the end* mends Wisconsin (level with the plain model, by serving it) and nothing else: 7.3 points behind with copies.

  **4. Does a line need proof?** Not each line, and the whole model does. With none asked, a line is served in 17.3% of empty tables. One standard error on the rows Training left out leaves 12.2%, any gain on Validation 5.3%, and both 4.3%. It costs nothing with 100 yeses or more, or for a number.
  With 18 to 30 yeses it changed what is served in 11 tables of 29: five lost 24 to 55 points, one lost 17, and in the rest there was nothing to lose. *A lead, seen afterwards:* 1.28 standard errors in place of 1 gives 3.2% (2.0 to 4.9), inside the limit, and caught the same on every planted table.

  **5. How long the models are.** On made tables 3 columns and 8 constants without copies, 2 and 5 with, by the median. The ridge floor reads 11 and 16 columns, today's Toolbox 12 and 21.
  On real tables it can be long, as the table in the answer shows. **Wisconsin's can't be shortened without loss as far as we can tell:** always as short as pays reads 24 of 30 columns there and loses 4.2% instead of 0.7. On `star98` it reads 9.5 of 20 instead of 12 and loses nothing.
  The columns come in the order the model asked for them, so a Report can show the first few and say what the rest add. In development the first 4 of Wisconsin's 30 lost 35%, the first 8 15%, and the first 16 3%.

  **6. Groups of columns.** No grouping is needed. Once one of a group is in, its copies are asked no more. Leaving copies out of a split's lines gained nothing in development.

  **7. Cost.** More fits, small ones: 366 against 154 at 1,200 rows, and 713 against 429 at 5,000. By CPU it is level: 1.0 against 0.9 seconds, and 5.2 against 5.0. With copies most of the time goes to the ratio list, whose pairs grow with the square of the columns.

  **8. Checks.** `check.py` shares no code with the summary: the same means and counts, and intervals within 0.3 but for small groups. 20 tables drawn at random and run again were identical in every value but the seconds, and so were 5 more after the two mends. 41's own four models were made again exactly on four of its tables.

  **9. What weakens this.**
  - The raw results and the whole log are in `v07-51-main-results.zip`, outside git.
  - Seven real tables, two of them seen before. Nothing has over 30 columns, and none has over 6,400 Training rows.
  - The bars of 1.5 and 1, and the columns with no ridge, were chosen in development, on Wisconsin among others. Its +0.7% isn't a fresh test. The five new tables are.
  - `randhie` doesn't name its persons, so a person's years may be in two parts.
  - A near copy here is the planted column with an error of its own. How often the original was read instead of its copy wasn't measured.
  - A ridge of 1 lost 8 points on a gap between two close columns (development). So where the path and not 03 finds such a pair, some is still lost.
  - Not run: the black-box searches with the new rule, missing values, classes, a Split by time.

  **10. Leads.** 1.28 in place of 1, as above. Fitting the chosen model again on Training and Validation together: the plain model gained 0.1 to 3.7% that way on every real table. Neither was tried on fresh tables.

  **For the user:** the search can be built. Three things to know. With under about 30 yeses the honest answer is now often "nothing found", where a model was sometimes there. On some real data the readable model stays long. And where rows compete, as in `modechoice`, only a black-box model does well.
- 2026-12-30, maintainer, **checked.** Computed again from the raw results by separate code: the seven real tables as in the Answer, +7.6 on near copies (5.1 to 10.2), +0.8 on 01's plans (-0.9 to 2.6; without a yes in 2% +0.7, 0.0 to 1.7), +13.8 and +15.9 over Codex's loop, and something found in 5 of 600 empty tables, 26 with a line counted. 46's close columns weren't computed again.

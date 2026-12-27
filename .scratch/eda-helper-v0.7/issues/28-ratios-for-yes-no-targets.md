# 28: Ratios for yes/no Targets

Type: research
Status: resolved
Blocked by: 02, 03

## Question

What makes [02](02-ratios-and-the-order-of-steps.md)'s short list at least match a naive grid on yes/no Targets?

The maintainer's check of 02's raw results, 2026-12-27, 288 Studies of each Target type, percent caught less the grid:

| | Number | Yes/no |
|---|---|---|
| All | +3.63 (2.74 to 4.61) | **-0.28 (-1.87 to 1.34)**, match not shown |
| 5,000 rows | +3.17 (2.31 to 4.19) | **-1.20 (-2.27 to -0.22)** |

By [D34](../decisions.md#d34---judged-against-a-naive-grid-search-not-against-a-fixed-number) that isn't enough, and the user's own case is failures, which are yes/no.

- **The likely cause** [inferred]: the slopes fit a straight line through chances. 03 fits a yes/no Target by a logistic regression and scores places on its
  working response, on the log odds. Try the short list's slopes that way.
- **The fair grid.** 02's grid had one floor where the short list had four, and with one floor each they were level (+0.15, -0.71 to 1.02). D34's grid skips
  nothing, so give it every floor the short list may pick.
- A yes in 10% of rows, as well as half.
- Breaks on a ratio or its parts, where 02 missed the grid by 0.7: put 03's exact placing in the place of 02's one knot.
- A ratio listed where only a curve in one column was planted (119 of 144): do 03's shapes, fitted first, stop that?

## Done when

On fresh seeds the list at least matches the fair grid on yes/no Targets and on numbers, with nothing listed in at most 5% of Studies with nothing planted,
or the shortfall goes to the user with what was tried.

## Answer

**Rank candidates by how much they raise the likelihood, open the list with one gate over all of them, and let Training and Validation choose together.** On 364 new Studies this short list **exceeds** the fair grid
for every Target type and size, with about 10 fits in place of 542:

| Percent caught less the fair grid | Both sizes | 1,200 rows | 5,000 rows |
|---|---|---|---|
| Yes/no | **+6.4 (4.7 to 8.3)** | +9.8 (6.6 to 13.2) | +3.0 (2.1 to 4.1) |
| half a yes | +7.1 (4.4 to 10.2) | +12.0 (6.9 to 17.8) | +2.2 (1.0 to 3.6) |
| a yes in 10% | +5.7 (3.9 to 7.8) | +7.6 (4.2 to 11.3) | +3.9 (2.4 to 5.5) |
| Number | **+2.7 (1.2 to 4.3)** | +4.2 (1.2 to 7.2) | +1.2 (0.5 to 2.2) |

It listed a ratio in 9 of 780 Studies with nothing planted, 1.2% (0.6 to 2.2). Numbers match 02's list (+0.9, -0.4 to 2.2).

- **Why 02's list fell short on yes/no:** its slopes ranked the wrong candidates, its two-step gate threw out planted ratios, and 400 Validation rows picked by luck.
- **Part of the margin is the grid's own luck.** Against the same grid when it picks the ratio by the line first, the strongest I found, the list is +1.0 (0.3 to 1.8); a match isn't shown there for a yes in 10% alone (+0.8, -0.54 to 2.0).
- **Breaks** placed by 03's pass exceed a grid of every break by 1.1 (0.0 to 2.2). For a yes in 10% alone a match isn't shown (-0.1, -1.5 to 1.4).
- **03's shapes fitted first do stop a false ratio:** 5 of 144 listed, against 129. But they cost 0.8 points where a ratio is real. So they decide what the Report calls a ratio, and not what may predict.

## Comments

- 2026-12-27, measuring, **why yes/no Targets fell short, and the rule, its cells and its judging, written before the main run.** The Toolbox isn't changed, at `ac848a06`.
  Scripts are in `28-scripts` (on branch `research/v07-28-yes-no-ratios`): `rule.py` is the short list, `evidence.py` its slopes, likelihood and gate, `breaks.py` the exact placing on a ratio or a part, `first.py` 03's shapes,
  `made.py` the Studies, the candidates and the final models, `main.py` the run and `summary.py` its tables. Development used seeds that start with 28. No Study of seed 2828 has been made.

  **Why (development, 134 Studies in which every candidate was fitted, so any list can be scored; [why.md](../research/28-tables/why.md)).** Percent caught less the fair grid, one step changed at a time:

  | | Number (22) | Half a yes (56) | A yes in 10% (56) |
  |---|---|---|---|
  | 02's list as it is | +2.7 | +3.5 | **-1.7** |
  | without its gate | +2.7 | +3.1 | +3.6 |
  | without a gate, ranked by likelihood | +3.9 | +7.4 | +4.6 |
  | with the new gate | +3.9 | +7.3 | +4.5 |
  | every floor listed by itself, and Training and Validation choose together | +3.9 | +7.9 | +6.4 |
  | the best single candidate, told | +6.0 | +13.4 | +11.7 |

  1. *The slopes.* A robust t of 0 and 1 ranks the wrong candidates first. Slopes on the log odds help where half are a yes. What works for both is how much a candidate raises the likelihood.
  2. *The gate.* Two tests, each corrected over all candidates, threw out planted ratios: at 1,200 rows it passed 56% with a yes in 10% and 76% with half. It costs 5 points there, and nothing for numbers.
  3. *The choice on Validation.* 400 rows can't tell candidates apart, so a wrong one, or boosting, wins by luck. The grid suffers more, with 580 tries. This is what is left to the ceiling, with
  4. *the final models:* were the line the only one, another 2 to 4 points. That suits these truths and not every Study, so it isn't used.

  **The rule (the main arm, "short").**
  1. Fit the raw columns and categories once on Training as lines: OLS, or a logistic regression for a yes/no Target.
  2. Make every candidate: each pair as 02's forms and orders, each with floors of 1, 2 and 3 robust SD and the lowest 5%. 29 a pair.
  3. **The gate, over all of them at once, on Training and Validation together.** Each candidate's score beside step 1's fit (one fit a part) over its spread; the largest is compared with 999 repeats, read two ways:
     one random sign a Unit, and the Target drawn again from the fit (a yes by its chance, a number by shuffling what is left over). Both must be at or below 3%. If not, no ratio is listed.
  4. **Rank by likelihood:** how much twice Training's log likelihood rises with the candidate's own slope free, by a few Newton steps for all candidates at once and no regression solved. For a number it is the squared error's fall.
  5. **List** the best 3, and up to 10 that lie within 8 of the best. Each floor counts as a candidate.
  6. **Choose one:** fit each as a line, and take the one with the most of step 4's rise and Validation's log likelihood together.
  7. Fit boosting with it too. Validation picks among the line and boosting, with it and without.

  *Tried and dropped, on development Studies:* signs alone for the gate (18% false at 10% a yes and 1,200 rows), one floor a form, 5 or 20 listed, all of the list together, and a second ratio after the first (+0.3 for numbers).

  **The rival, "grid":** the same candidates, every one fitted in both final models, and the best by Validation, no ratio included: up to 582 fits. Two more are read from the same fits, to see if a stronger one is
  hidden in it: "line first" picks the candidate by the line's Validation loss and only then the model, and "one floor" is 02's grid. **The verdict is the fair grid's;** the other two are shown.

  **Other arms, none of them the verdict:** 02's list as it was, and on the log odds; "short, breaks", which then tries a break on the chosen ratio or a part; and three uses of 03's shapes, fitted before any ratio: "shapes first" (their
  terms in the fit the ratios are ranked beside, and in the line), "shapes decide" (a ratio is listed only if the gate also opens beside them), and "shapes beside" (they are one more choice for Validation).

  **Breaks, the pair told** (`told.py`): 02's plain ratio and its four breaks at 5,000 rows. Beside the plain ratio, one pass scores a bend, a jump or both after every row, on the ratio, on each part, and on each part inside the ratio.
  Those that pay for themselves (2, 3 and 4 logs of the rows) are ranked, the best 3 fitted, and Validation picks, no break included. The grid fits all 29 candidates, and every kind at every spot and whole percentile, both ways round.

  **The run,** seeds that start with 2828, 1,483 Studies, 1,200 and 5,000 rows, Targets a number, half a yes, and a yes in 10%:
  - planted, with every grid: 02's 13 plans, 5 Studies each for a yes/no Target and size and 4 for a number, 364 in all;
  - nothing planted: 100 a type and size, and 30 more with 4 rows a Unit, 780 in all;
  - a curve or break in one column: six plans, 4 each, 144. One line, and two: 10 each, 120. Breaks: 5 a truth and type, 75.

  **How it is judged.** Percent caught on 4,000 fresh rows, paired by Study, 95% bootstrap interval. **Matches:** wholly above -0.5. **Exceeds:** wholly above 0. It must at least match for number and for yes/no Targets, each share of a yes and
  each size shown apart. Numbers must also match 02's list. "Listed" where nothing is planted: at most 5% for each type, counted before Validation picks. Medians and Studies better and worse are shown, since a few boosted picks move a mean.

  **Cost** (`cost.py`): fits, slopes and CPU time by turns on the same tables, as rows double from 1,250 to 10,000 and number columns from 5 to 20.

  **Seen in development on 78 Studies with grids,** for what the run can be expected to show: +4.5 (2.1 to 7.5) in all, +1.1 (0.0 to 2.4) for half a yes at 5,000 rows, and against "line first" about level there (-1.2, -4.4 to 1.1).

- 2026-12-27, **the results.** The Toolbox is unchanged. The main run took 1,483 Studies, none failed, and nothing in the rule, cells or judging changed after it was written (`cae9ed54`).
  All tables are in [28-tables](../research/28-tables/). "Caught" is percent of the truth on fresh rows; differences are paired, with 95% intervals.

  **1. The main arm against the fair grid.** It exceeds in every row of the Answer's table. Caught: yes/no 86.6 against 80.2, number 94.7 against 92.0.
  - *It isn't a few Studies only, but the size of the mean is.* The list was better in 174 Studies, worse in 37 and level in 153, so the median is about 0. Without the 2 Studies where the grid fell below 0 it is +5.0 (3.8 to 6.3).
  - *What the grid does wrong:* it took boosting in 25% of Studies and the list in 7%, and the planted pair in 73% against 86%. With up to 582 tries on 400 to 1,667 rows, the luckiest one wins.

  | The list less | Yes/no | half a yes | a yes in 10% | Number |
  |---|---|---|---|---|
  | the fair grid | +6.4 (4.7 to 8.3) | +7.1 (4.4 to 10.2) | +5.7 (3.9 to 7.8) | +2.7 (1.2 to 4.3) |
  | the grid, ratio by the line first | +1.0 (0.1 to 1.9) | +1.2 (0.1 to 2.5) | +0.8 (-0.5 to 2.0), **not shown** | +1.2 (-0.3 to 2.9), matches |
  | the grid with one floor, 02's | +6.4 (4.8 to 8.1) | +6.8 (4.3 to 9.6) | +6.0 (4.3 to 8.0) | +4.5 (2.7 to 6.3) |
  | 02's list | +6.5 (4.9 to 8.1) | +6.5 (4.1 to 9.3) | +6.4 (4.5 to 8.5) | +0.9 (-0.4 to 2.2), matches |

  - 02's own list against this grid: yes/no -0.1 (-1.6 to 1.5), number +1.8 (0.8 to 3.0). Only moving its slopes to the log odds gives yes/no +0.9 (-0.6 to 2.5), still not shown. **So the ticket's likely cause was part of it, and not enough.**
  - Numbers against 02's list by size: +1.8 (-0.8 to 4.4) at 1,200 rows and -0.03 (-0.52 to 0.42) at 5,000. Neither is shown to match alone; together they are.
  - By plan, the one where the list was behind is a ratio with a bend and a number Target: -2.5 on 8 Studies, nearly all from one where Validation preferred boosting without a ratio.

  **2. False finds.**

  | | Listed | Taken by Validation | 02's list |
  |---|---|---|---|
  | Nothing planted, number | 1/260, 0.4% (0.1 to 2.1) | 1 | 0 |
  | half a yes | 5/260, 1.9% (0.8 to 4.4) | 3 | 0 |
  | a yes in 10% | 3/260, 1.2% (0.4 to 3.3) | 1 | 1 |
  | of these, 4 rows a Unit | 1/180, 0.6% (0.1 to 3.1) | 0 | 0 |
  | One line or two planted, number | 4/40, 10% | 2 | 0 |
  | One line or two, yes/no | 1/80, 1% | 1 | 30/80 |

  - 02's list took lines for ratios in 30 of 80 yes/no Studies. On the log odds that is gone. The 4 of 40 for numbers is too few Studies to say whether it is over 5%.
  - The gate lists something in 348 of 364 planted Studies: 49 of 52, 60 of 65 and 58 of 65 at 1,200 rows (number, half, 10%), and 181 of 182 at 5,000.

  **3. Does fitting 03's shapes first stop a curve being taken for a ratio?** Yes, and it has a price. 144 Studies with one column's curve or break, and the 364 with a ratio:

  | | A curve listed as a ratio | A curve: caught | A ratio: caught, less the list alone |
  |---|---|---|---|
  | The list alone | 129/144, 90% (84 to 94) | 86.1 | |
  | Shapes decide whether a ratio is listed | **5/144, 3% (1 to 8)** | 89.8 | -0.8 (-1.2 to -0.4) |
  | Shapes are one more choice for Validation | 129 listed, 45 taken | 89.3 | -0.4 (-0.8 to -0.1) |
  | Ratios ranked beside the shapes | | | -1.2 (-1.7 to -0.8) |

  - The price is at 1,200 rows, where a planted ratio can pass for a curve in one of its parts: the gate beside shapes then opens in 115 of 182, against 167. At 5,000 rows it is 153 of 182, and costs 0.2.
  - Shapes as one more choice still exceed the fair grid: +6.1 for yes/no (4.4 to 7.9), +2.1 for numbers (0.7 to 3.5).

  **4. Breaks on a ratio or its parts,** the pair told, 5,000 rows, against the grid of every break at every whole percentile (2,739 fits, the rule 13):

  | | n | No break tried | One break, placed exactly |
  |---|---|---|---|
  | A break planted, all | 60 | -4.1 (-5.2 to -3.1) | **+1.1 (0.0 to 2.2), exceeds** |
  | number | 20 | -4.2 | +1.6 (0.0 to 3.3), exceeds |
  | half a yes | 20 | -3.8 | +1.9 (-0.4 to 4.4), matches |
  | a yes in 10% | 20 | -4.4 | -0.1 (-1.5 to 1.4), **not shown** |
  | A plain ratio planted | 15 | +0.7 | +0.7 (0.3 to 1.1): it never cost anything |

  - Most of the gain is a bend in the part above the line, inside the ratio (+4.7). The other three are level with the grid.
  - Tried after the list in the main Studies, where no pair is told and 1 plan in 13 has a bend, a break adds nothing on average: -0.1 (-0.4 to 0.2). It helps at 5,000 rows for numbers and half a yes (+0.5, +0.6), and not for a yes in 10% (-0.5) or at 1,200 rows (-0.4).

  **5. Cost as growth.**

  By each process's own CPU time, yes/no, 3 tables a size, the methods by turns. Each figure is the ratio for a doubling, with its range:

  | | Fits, list and grid | CPU, the list | CPU, the fair grid |
  |---|---|---|---|
  | Rows, 1,250 to 2,500 | none added | 1.8 (1.4 to 2.0) | 1.4 (1.3 to 1.7) |
  | 2,500 to 5,000 | none added | 1.8 (1.7 to 1.9) | 1.3 (1.1 to 1.3) |
  | 5,000 to 10,000 | none added | 2.0 (1.6 to 2.6) | 1.9 (1.7 to 2.1) |
  | Number columns, 5 to 10 | 1.0, 4.9 | 4.1 (2.1 to 5.8) | 5.0 (3.6 to 5.7) |
  | 10 to 20 | 1.0, 3.9 | 4.7 (2.2 to 6.7) | 5.9 (4.6 to 8.4) |

  - **With columns the grid pays in fits (501, 2,435, 9,486) and the list only in slopes: it fits 8 here, and at most 15 at any width.** Both make every candidate, so both still grow with about the square of the columns.
  - **With rows the list grows a little faster than the grid,** which starts with a large fixed cost a fit. It takes 13 times less CPU at 1,250 rows, 7 at 10,000, and 21 at 20 columns. Over half of its CPU goes to making candidates.
  - My first try at this script stopped at once, on a module name the tests also use. It had measured nothing.

  **6. What weakens this.**
  - The margin depends on what "naive" means. A grid that takes the ratio by the line alone is much stronger, and I found it only in development. The list exceeds it over all Studies and all yes/no ones, but by 1 point.
  - These truths suit a line with the right ratio in it. Where boosting is truly the better model, choosing the ratio by the line could lose; that wasn't tested.
  - What is left is Validation picking the final model. In development, the line alone would have caught 2 to 4 points more. Any rule for near ties belongs to explore's choice of models, not here.
  - Step 6 lets Training's likelihood weigh in the choice among listed ratios. Validation still decides whether any is used, and Confirmation is untouched.
  - The gate and the choice both read Validation. With nothing planted that is harmless, as section 2 shows. A run that searches many Targets multiplies false finds by their number, as today.
  - Planted signals hold 20%. Not run: 5% or 50%, missing values, more than 5 number columns except for cost, several classes, breaks at 1,200 rows with the pair told, and explore's whole search.
  - The figures in "Why" are from development Studies, and the rule was chosen on them. The main run's 02 arms confirm the direction.

  **7. The rule to build.**
  1. Fit raw columns and categories on Training as lines: OLS, or logistic for a yes/no Target. The same again on Validation, for step 3.
  2. Make 02's candidates with its four floors, about 29 a pair, from Training's constants. Leave out one whose power can't be found, and log it.
  3. Gate: the largest score over all candidates, Training and Validation together, against 999 repeats, by one random sign a Unit and again by the Target redrawn from the fit. List only if both chances are at or below 3%.
  4. Rank by twice the rise in Training's log likelihood, the candidate's own slope free (`Beside.falls_of`).
  5. List the best 3, and up to 10 within 8 of the best.
  6. Fit each as a line. Take the one with the most of step 4's rise and Validation's log likelihood together.
  7. Offer that one to the final models. Validation picks, no ratio included.
  8. On its plain ratio, score a break after every row at the five spots (`placed_of`). Fit the best 3 that pay for themselves, and Validation picks, no break included. Skip this step below about 5,000 rows [my reading of section 4, not tested as a rule].
  9. The Report says "ratio" only where step 3's gate also opens beside 03's shapes. Otherwise it says that a curve in one column may explain it.

  **8. What the next tickets should know.**
  - **06:** the order of making holds. 03's shapes must be known before the Report names a ratio, but they don't come before the ratio is listed.
  - **07:** build steps 1 to 7 and 9. This replaces 02's steps for slopes, gate and list, and 02's "slope beside bent columns" for the name. Offer 03's shapes beside the ratio as one more choice: where a curve is the truth that adds 2 to 5 points. Draw the gate's
    repeats in blocks, since it holds rows times candidates and rows times 999 in memory. Several listed ratios fitted together didn't help.
  - **10:** build step 8 from `breaks.py`. A break in a part inside the ratio is 03's pass with each row's weight times the other part, so no new search is needed. For a yes in 10%, say that a match isn't shown.
  - **For the user:** nothing is needed to go on. One thing to decide some day: whether near ties on Validation should go to the simpler model. It would help here, but it changes every search and not only ratios.

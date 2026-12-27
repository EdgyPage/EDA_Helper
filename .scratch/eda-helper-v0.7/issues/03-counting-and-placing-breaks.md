# 03: Counting and placing breaks

Type: research
Status: resolved
Blocked by: 01

## Question

What procedure finds the right number of breaks, in the right places, in a real search?

[D04](../decisions.md#d04---any-number-of-breaks) and [D17](../decisions.md#d17---candidate-split-points-come-from-the-residuals). Start from the probe: the running sum of residuals notices, all breaks are placed
together, and a bootstrap that repeats the search tests one more. Open:

- **It over-counts with much data** and a strong signal (15 of 60 right at 3 breaks). Try placing breaks exactly after the grid.
- Bends against jumps: the probe placed only bends. Which is chosen, and how, when both are offered?
- The raw or the straightened scale, and when a smooth curve is the better answer than breaks.
- Yes/no Targets, other Predictors in the model, several rows a Unit, and errors that spread. The bootstrap must respect Units.
- Many Predictors searched at once: how false finds are held at 5% over a whole run.
- The fewest rows a stretch may have. A load averaged over a varying number of rows can fake a break: how is that noticed?
- **The limit** ([D28](../decisions.md#d28---a-limit-on-breaks-and-breaks-count-towards-a-models-size)): `"unrestricted"`, 50, 3 and 2 on the same tables. What each finds, invents and costs, and
  whether many breaks that are each proven still predict fresh rows worse than few.
- **Breaks before transforms** ([D29](../decisions.md#d29---breaks-first-then-transforms-between-them-and-no-naive-grid)), with one whole curve as the rival, against every transform with its own breaks: on 01's set,
  with skewed columns and jumps, which the probe left out. The cheapest check that a line misses nothing, and what it lets slip.
- **A curve with a break in it over-counts** at 5,000 rows: 14 of 40 right, 24 with each break rechecked once transforms are in, and 39 by
  trying everything ([figures](../research/02-routing-and-several-breaks.md#breaks-or-transforms-first)). Try placing the breaks left again beside the chosen curve, and trying
  the few best curves with their own breaks.
- **The takeoff point** ([D30](../decisions.md#d30---the-takeoff-point-is-what-a-person-is-told)), read from the chosen fit: its interval, relations that fall instead of rise, more than one, yes/no
  Targets (on the chance, or on the log odds?), and how far it moves when the data covers less of the range.
- **Derivatives as the scout,** the user's idea: the second derivative of a smoothed relation says where the slope changes most, in one
  pass over the rows ([figures](../research/02-routing-and-several-breaks.md#by-derivatives)). Can its peaks replace the grid of places tried? It needs a test of whether
  anything is there, since a straight line has a largest value too, and it can't see near the ends of the range.
- Whether boosting, which every run fits, can say where to look.

**Most worth testing,** from [the methods read](../research/03-methods-for-breaks-and-segments.md#most-worth-testing):

1. Breaks placed exactly, then a bootstrap that repeats the search with one random weight a Unit. The largest statistic over all
   Predictors gates the first break. Compare a 5% level with one that falls as rows grow.
2. The same placing, counted by BIC, plain and heavier. It needs no repeats, so it is far cheaper.
3. A test of jump against bend on each break kept, with a bend as the default.

No proof was found for a searched break with rows that share a Unit, so its false finds must be measured here. The lowest
cross-validated error alone is not a rule to use: it bent 22 to 42% of straight lines in one study.

## Done when

One procedure is written down with its figures on 01's set against D23's marks, its cost in time and memory, and where it fails.

## Answer

Score every place in one pass, and search only where a line is shown to miss something. The steps and constants are in the first Comment, and the results in the last.

1. Fit everything as lines. 2. Test each Predictor for a slope, a bend and a jump, against repeats with one random sign a Unit, at 5% over the whole table. 3. For the one furthest above the limit: one whole curve, then breaks
placed exactly and all together, then curves with those breaks. 4. A BIC-like criterion picks, with a bend as the default over a jump, and a find must pass both. 5. Put the shape in, and test the rest again. 6. Name the shape, or "can't tell"
with the kinds still possible. 7. Read the takeoff point, with its interval, from the fit.

Judged as the user asked, against a naive grid on the same tables: at 5,000 rows and 20% signal it caught 98.4% of what the true function catches and **exceeds** the grid, by 0.7 points (0.2 to 1.5) once two tables where the grid's predictions exploded are left out.
It took 17 to 170 times less CPU, less so with more breaks, and the gap widens with more Predictors. It finds something in 1% of tables with nothing planted (0 to 2). The count of breaks and the takeoff point are as good as the grid's to within about 5 points, which these tables can't narrow.

It fails on a yes/no break near the end of the range, on weak signals in small tables, and on an average whose number of days isn't offered. Ticket 10 must add two mends found after the results.

## Comments

- 2026-12-26, measuring, **the procedure and the rules, written before the main run.** The Toolbox is not changed. The code is in
  `03-scripts` (on branch `research/v07-03-breaks`): `shapes.py` is the procedure, `measure.py` scores one Study, `cells.py` is the main run and `summary.py` its
  tables; `scouts.py` compares the scouts. It was developed on seeds that start with 30. No table of seed 303 has been made. From here on
  nothing in the procedure changes, and if a fault forces a change, it is said here and everything is run again.

  **The idea the rest stands on: one pass scores every place.** Sort the rows by the Predictor. The running sum of what the fit leaves over is, once
  scaled, the score of a jump after each row, and the running sum of the Predictor times what is left over gives a bend's score at each row. So the best
  place among *all* rows costs one sort and a few sums. No grid of places is needed to place a break, and none is used.

  **The procedure.**

  1. **One fit of everything as lines:** all number Predictors, and each category's levels. A yes/no Target is fitted by a logistic
     regression, and from there on is a weighted regression on its working response, on the log odds.
  2. **The gate: does a line miss anything, in any Predictor?** For each, score its own slope, and a bend and a jump at 24 evenly spread rows, on what
     the fit leaves over. Each score is over its own spread, summed by Unit. Repeat 999 times with one random sign a Unit, the *same* signs for every Predictor. The limit
     is the 95th percentile of the largest score over all Predictors and places. A slope above it is a relation. A bend or jump above it opens step 3. If
     nothing passes, stop.
  3. **Take the Predictor furthest above the limit,** and find its shape beside all the others:
     1. **One whole curve:** try each scale of a short list (powers -2 to 3 with the log at 0, exponentials, one over what is left to a limit), one fit each. The best one's
        constant is then made exact by a one-dimensional search.
     2. **Breaks on straight lines:** add the best bend, jump or both by one pass; then move each break to its best place and kind given the others, until none moves.
        Go on while the shape still misses something (step 2's test on this Predictor alone, with a small move of each bend counted as fitted) and the criterion
        falls. If one more break doesn't earn its place, two together are tried once.
     3. **Curves with breaks,** unless the whole curve is best and misses nothing: with 1, 2 and 3 breaks at the rows found, try every scale, and place the breaks again on the 3 best.
        Try each break as a root too, a bend that starts at its steepest.
     4. **Take each break out again.** It stays only if the rest, placed again, does worse.
  4. **The criterion** is the squared error over the error variance, plus ln(rows) for each constant past a line's: a scale 1, a bend 2, a jump 3, both 4,
     a root 3. A jump costs one more than it has constants, so that a bend is the default. **A find must pass both** the gate and the criterion; one that passes the
     gate alone is a hint for the Run log, and nothing is said.
  5. **Fit everything again with that shape in, and go back to step 2** for the Predictors left, since one Predictor's misfit shows in those that go with it.
  6. **Name it:** line, curve, bend, jump, or bend and jump. Another kind, or another number of breaks, is still possible where its criterion is worse by less than 1.645
     standard errors of the difference, summed by Unit. Then the answer is "can't tell", with both named.
  7. **The takeoff point:** read the fit from the 1st to the 99th percentile, on the log odds for a yes/no Target. Cut it where it turns by a tenth of its height. In each run, the place furthest
     below the line between the run's ends (above it, where it falls) is a takeoff if that gap is over a tenth of the height.
  8. **Its interval:** 200 draws. Each draws a structure by e to minus half its criterion, then its constants from the fit's own error by Unit, and a jump's place by how well each place fits. The interval is
     the middle 95%. A takeoff that fewer than half of the draws have isn't told.

  **Fewest rows in a stretch:** 30 Units, or 2% of the rows if that is more. `most_breaks` caps step 3. It has bitten where the final shape is at the cap, still misses something, and one more break would lower the criterion.

  **What development settled** (seeds 30; 200 tables at 5,000 rows and 20%, unless said):
  - *The three procedures of research 03.* The repeated search and BIC count alike: 174 of 200 each, on the same tables. The test saves a quarter of the fits, so it says when to stop, and BIC what to
    keep. A heavier BIC (1.7 times) counted worse, 162 against 173 of 194. A level that falls with rows changed nothing, as BIC is the stricter of the two.
  - *A bend as the default* named the kind right in 179 of 194, against 163 without. Hidalgo's repeated test isn't needed for it.
  - *Both the gate and the criterion.* With the gate alone, 34 of 480 tables had a false find, and 12 of 80 with skewed errors. With both, 5 of 480 on other tables.
  - *Fewest rows 5% instead of 2%:* the count 177 against 174, the kind 172 against 181, takeoff intervals that hold it 98 against 107 of 115. I kept 2%.

  **The main run,** seeds starting with 303, `cells.py`:
  - *Marks*, 5,000 rows and 20%, number and yes/no: 01's 18 plans (9 chains, 9 breaks), 20 Studies each a Target type, 720 in all; "nothing" 300 a type; "line" 100; "queue" 20.
  - *False finds:* "nothing" with a yes in 10% (300), 4 rows a Unit (200 a type), skewed errors (300) and 1,200 rows (100 a type); lines with each of those and with spreading errors (100 each); averaging, store levels and one
    kind of store (50 a type); and 60 a type with 45 more columns that hold nothing.
  - *Harder tables:* six shapes with skewed and spreading errors, 4 rows a Unit, a yes in 10%, another column holding 10% (10 each); the 18 plans at 1,200 rows (10), and at 5% and 50% (5 at each size).
  - *Beside others:* BIC alone and `most_breaks` 3 and 2, on the 720; every scale with its own breaks for every Predictor, on 2 a plan and type. Unrestricted, 50, 3 and 2 on "eight bends" and on "wave", two smooth waves that no
    scale here draws (10 a type); both are my own plans, made in `measure.py`, and the generator isn't touched.
  - *Also:* averaging with the number of days not offered; a queue and a bend seen only to their 60th and 80th percentile; a ratio offered as a column; a limit by site, raw and as a share of the site's 95th percentile. Cost at 1,250 to 10,000
    rows, and with 0, 15 and 45 more columns.

  **How it is scored.**
  - **Right curve** (D23): a correlation above 0.98 with the true mean or chance. *Whole*: the final model's predictions on 4,000 fresh rows. *Own*: 01's 40 percentiles of the planted column, over 50 rows. The final model holds only what was found, and each category whose levels differ at 5%.
    Both are shown, and **the whole one is the mark**, as in 01.
  - **Right number of breaks** (D23): as many as planted in the planted column, over the 18 plans; a chain without a hinge has none. A "can't tell" gets no credit: the shape chosen counts. **Placed** is also within 8 percentiles.
  - **Something found** (D23): any relation or shape said of any Predictor, where nothing is planted. On lines, a shape other than a line on the planted one, or anything on another.
  - **Takeoff** (D30): the true ones are read by step 7 from the true curve. Right is: the first one told, that with the largest gap, lies within 10 percentiles of a true one. Stricter, and shown beside it: every true one found, and no more. "None" is scored
    where the true curve has none, over the 18 plans, the line and the queue.
  - Wilson intervals for counts, a bootstrap over Studies for means. **Met** where the count reaches the mark, **shown met** where the whole interval does.
  - `scouts.py`: 40 Studies a plan, number Targets. Each scout names one place, right within 8 percentiles, and is counted again where its size is above that of 95% of lines.

- 2026-12-26, measuring, **the user changed how this ticket is judged, and a second run is added. Its rules, written before it ran.** The user: "I want the best models to at least match the best results
  in the naive grid search with higher performance being greatly preffered. We want to match and/or exceed on model performance with less search time." So D23's and D30's 80% no longer decide. The main run
  had already started when this came, under the rules above. It is left as it is, and none of its results had been looked at when these rules were written. The procedure isn't changed.

  **The rival: the naive grid** (`grid.py`). For every Predictor, whatever the gate says, every curve that a chain of up to three steps draws, and every scale of `shapes.py`, those going together above 0.999 counted once.
  Each has a full break search of its own: a bend, a jump or both at every whole percentile, all moved together, one more kept while the criterion falls. Each break of the winner is also tried as a root at every percentile.
  - **It is made strong on purpose.** The chains use the generator's own steps, so the planted curve itself is among those tried. Its places are scored by the same one pass, so its seconds aren't padded.
  - **All else is the same:** the rows, the criterion that picks the winner, the gate that says whether it is a find, the final model. Neither method reads Validation rows. What the grid says without the gate is counted too.

  **Studies:** the main run's own seeds, the first 5 of each of the 18 plans, the queue and the line for each Target type (200), 20 a type with nothing planted, and of the 18 plans the first 3 at 1,200 rows (108) and the first 2 at 5% and at 50% signal (144).
  492 in all. Every Study is drawn by its own seed, so the first ones are a random subset. `grid_summary.py` makes the tables.

  **How it is judged.**
  1. *Percent caught* on 4,000 fresh rows, 100 being the true function, which the generator gives in closed form. The paired difference, the procedure's less the grid's, with a 95% bootstrap interval over Studies. **Matches:** the interval is wholly above -0.5 points.
     **Exceeds:** wholly above 0. **Worse:** wholly below -0.5. Else **not decided**. The verdict is that of the 18 plans at 5,000 rows and 20%. Everything together, and each kind of shape, Target type, size and signal, are shown beside it.
  2. *Search:* seconds and fits for a table of Predictors. A fit is a regression solved or a kind of break tried at a place. For the procedure, a pass over every row counts as one.
  3. *Right curve, number of breaks, kind and takeoff point:* each a rate beside the grid's own, by the same rule in points.
  4. *Something found where nothing is planted* stays absolute, at most 5%.

  **What it can't decide:** a rate moves by whole Studies, so with 180 a margin of half a point is out of reach unless the two agree nearly everywhere; I expect "not decided" there. Single plans, with 10 Studies, are leads only. A mean can be moved by a few yes/no tables where one method
  fails badly, so the median difference and the number of Studies better and worse are shown too.

- 2026-12-27, **the results.** The Toolbox is unchanged. **In short: the procedure beats the naive grid on fresh rows, by a little, for 17 to 170 times less processor time. It finds something in 1% of tables with nothing planted. Its weak
  spots are yes/no Targets with a break near the end of the range, small tables with a weak signal, and an average whose number of days isn't offered.** Two faults were found after the results. Both have a small mend, measured below, that ticket 10 should build in.

  **What ran.** The main run: 6,020 Studies, 56 minutes, 4 processes. The grid: 492 Studies, 61 minutes, 4 processes and later 2. All tables are in [03-tables](../research/03-tables/).
  - **A fault in the scorer, and what was run again.** 2 of the 6,020 Studies failed: each had a find in one of the 45 added columns, which `measure.py` looked up in the table without them. One word was changed (`scored(study, training, ...)` to `scored(study, table, ...)`), and those 2 seeds were run. The other
    6,018 had been scored before it and weren't run again. The grid run came after the change and scored the procedure again on 492 of the same Studies: all 492 match in every figure but seconds.
  - The rival's rules came after the main run started and before anyone read it. The procedure wasn't changed after a result was seen.

  **1. Against the grid: percent caught on fresh rows.** 100 is the true function. Differences are paired, 95% intervals.

  | Studies | n | Procedure | Grid | Difference, by the rule | Leaving out tables where either is below 0 | |
  |---|---|---|---|---|---|---|
  | **18 plans, 5,000 rows, 20%** | 180 | 98.4 | 72.6 | +25.8 (+0.5 to +75.4) | +0.73 (+0.23 to +1.47) | **exceeds** |
  | Everything planted | 452 | 96.5 | 47.2 | +49.3 (+0.1 to +137.8) | +0.30 (-0.29 to +0.86) | **exceeds** by the rule, **matches** without them |
  | Curves | 60 | 99.5 | 99.4 | +0.08 (-0.10 to +0.31) | the same | **matches** |
  | Bends | 80 | 98.4 | 98.7 | -0.31 (-0.78 to +0.03) | the same | not decided |
  | Jumps | 40 | 97.0 | -18.8 | +115.7 (+1.7 to +335.8) | +3.07 (+1.43 to +5.93) | **exceeds** |
  | Bend and jump | 10 | 98.8 | 95.8 | +3.05 (+1.86 to +4.53) | the same | **exceeds** |
  | Number | 90 | 99.3 | 48.7 | +50.5 (+0.3 to +148.7) | +0.41 (+0.14 to +0.73) | **exceeds** |
  | Yes/no | 90 | 97.6 | 96.5 | +1.03 (+0.11 to +2.44) | the same | **exceeds** |
  | 1,200 rows, 20% | 108 | 93.5 | -70.2 | +163.7 (-1.9 to +493.1) | +0.47 (-0.75 to +1.85) | not decided |
  | 5,000 rows, 5% | 72 | 95.0 | 94.8 | +0.21 (-0.61 to +0.90) | the same | not decided |
  | 5,000 rows, 50% | 72 | 97.1 | 97.9 | -0.79 (-3.45 to +0.71) | the same | not decided |

  - **Don't quote the large differences.** They come from 3 grid tables of 452 whose predictions exploded on a fresh row just outside Training's range. The column that leaves them out was added after I saw that. The median difference is +0.04 on the 18 plans.
  - **Where it wins:** jumps, since it places a break at any row and the grid only at whole percentiles. **Where it may lose:** bends, and strong signals with yes/no late jumps (section 5).

  **2. The other rates beside the grid's,** 18 plans, 180 Studies. The old 80% marks no longer decide. The last column is the main run's 720.

  | | Procedure | Grid | Difference, points | | Main run |
  |---|---|---|---|---|---|
  | Right curve, whole prediction | 95% | 87% | +7.8 (+2.8 to +12.8) | **exceeds** | 683/720, 95% (93 to 96) |
  | Right curve, own column | 96% | 94% | +1.7 (-1.7 to +5.0) | not decided | 696/720, 97% (95 to 98) |
  | Right number of breaks | 89% | 89% | -0.6 (-5.0 to +3.9) | not decided | 644/720, 89% (87 to 91) |
  | Right kind of shape | 89% | 82% | +7.8 (+2.8 to +13.3) | **exceeds** | 649/720, 90% (88 to 92) |
  | Takeoff within 10 percentiles | 91% | 91% | 0.0 (-4.6 to +4.6) | not decided | 438/477, 92% (89 to 94) |
  | Every takeoff, and no more | 77% | 74% | +2.8 (-2.8 to +8.3) | not decided | 378/477, 79% (75 to 83) |
  | No takeoff, where there is none | 100% | 100% | 0.0 | **matches** | 482/483, 100% (99 to 100) |

  - Ticket 01's baseline drew the right curve in 9%, by the same whole-prediction score on tables of the same kind.
  - Main run, number and yes/no apart: whole curve 99% and 91%, count 94% and 85%, kind 96% and 84%, takeoff 94% and 89%.
  - **"Can't tell" is worth saying.** One kind is named for certain in 75%, and is then right in 514 of 537, 96% (94 to 97). The true kind is the one named or among those still possible in 96%.
  - The takeoff's interval holds a true one in 423 of 450, 94% (91 to 96), and is 2.6 percentiles wide at the median. A break's interval holds it in 89% (86 to 91), so it is a little too narrow.

  **3. False finds,** at most 5% wanted:

  | Nothing planted | Something found | | A line planted | Named otherwise, or another column found |
  |---|---|---|---|---|
  | Number | 1/300, 0% (0 to 2) | | Number, yes/no | 1/100, 4/100 (2 to 10) |
  | Yes/no | 5/300, 2% (1 to 4) | | Skewed, spreading errors | 3/100, 3/100 (1 to 8) |
  | Yes in 10% | 0/300, 0% (0 to 1) | | Yes in 10% | 4/100 (2 to 10) |
  | Skewed errors | 3/300, 1% (0 to 3) | | 4 rows a Unit: number, yes/no | 1/100, 2/100 |
  | 4 rows a Unit | 12/400, 3% (2 to 5) | | Averaging, store levels, one kind of store | 2/300, 1% (0 to 2) |
  | 1,200 rows | 6/200, 3% (1 to 6) | | 1,200 rows | 6/200, 3% (1 to 6) |
  | 50 Predictors | 4/120, 3% (1 to 8) | | Beside a planted shape | 11/720, 2% (1 to 3) |

  - Every rate is under 5%. It is *shown* to be only in the four cells of 300 tables with nothing planted and beside a planted shape or the averaging group; elsewhere the interval reaches 5% or past it. **Units matter:** with 4 rows a Unit and the Units ignored, 52 of 400 tables, 13%, had a false find instead of 3%.
  - On the grid's 40 tables both found nothing. The grid's winner without the gate was a shape in 3 of 40.

  **4. Cost, as growth.** 4 Studies each, both methods by turns on the same table, in the process's own CPU time. Times the cost for each doubling; the power is the mean of the 4, with the lowest and highest.

  | One bend planted | Procedure, CPU | Power | Grid, CPU | Power |
  |---|---|---|---|---|
  | Rows: 1,250 to 10,000 | 1.5, 1.8, 2.5 | 0.89 (0.81 to 0.97) | 1.6, 2.6, 2.4 | 1.14 (1.02 to 1.24) |
  | Predictors: 5 to 40, at 1,250 rows | 1.4, 1.7, 1.7 | 0.66 (0.59 to 0.81) | 1.7, 2.3, 2.7 | 1.16 (1.07 to 1.26) |

  | Breaks planted, 5,000 rows | 0 | 1 | 2 | 3 | 8 |
  |---|---|---|---|---|---|
  | Procedure, fits and passes | 6 | 123 | 267 | 490 | 1,440 |
  | Grid, fits | 985,000 | 753,000 | 1,060,000 | 1,660,000 | 4,040,000 |
  | Grid's CPU over the procedure's | 143 | 38 | 36 | 32 | 17 |

  - **With rows, both grow about in step,** and neither makes more fits. **With Predictors the grid falls behind:** it takes 28 times the CPU at 5 Predictors and 75 times at 40; with nothing planted, 94 and 170 times. Most of the procedure's cost is then the gate. Part of the grid's growth is my own: it repeats the gate after each Predictor.
  - **With breaks the procedure grows faster than the number of breaks,** since each new one moves all the others. At 8 it costs 14 times one bend.
  - *Fits* overstate the saving, as one pass counts once and scores every row. By values worked through in the search, it is 85 times less at 1 bend, 30 at 3 and 15 at 8.
  - Peak memory: 8, 16, 31 and 62 to 68 MB at 1,250 to 10,000 rows, mostly the random signs, so in step with rows times 999. 45 more columns took it from 34 to 51 MB. For 50,000 rows, draw the signs in blocks [inferred: about 330 MB otherwise].

  **5. Where it fails.**
  - **A yes/no jump past which every row is a yes: a fault.** The search places it, then loses it: on the log odds those rows have almost no weight in the second pass. "Late jump" was named right in 11 of 20 at 20%. *The mend:* keep whichever pass fits the logistic model better, at the criterion's price. On new development tables late jumps were counted right in 60 of 60,
    against 23 of 60 as run, and no other cell moved by more than one table (`better_pass` in `shapes.py`, off by default).
  - **A prediction just outside Training's range: a fault.** A power of -3 exploded on a value near 0: 1 table caught -815%. *The mend:* hold a curved scale at Training's lowest and highest value. Run again on the same 840 Studies, the worst table of the 120 with 4 rows a Unit went from -815 to 91, and the 720 marked ones kept their mean (`guarded.py`).
  - **A yes/no late bend** is hard: right curve in 11 of 20, often read as a curve. Neither mend helps. Its takeoff point is right in 20 of 20.
  - **A curve that starts at a break** ("inverse, hinge, root", yes/no) is read as a smooth curve in most tables. It predicts as well: right curve in 20 of 20.
  - **Fewer rows, weaker signal.** Right curve: 1,200 rows at 20%, 73% number and 51% yes/no; 5,000 rows at 5%, 72% and 47%; 1,200 rows at 5%, 19% each. A yes in 10%: curve 78%, but the takeoff only 27 of 50.
  - **The averaging trap without its number of days: a bend is found in 40 of 40.** With the number of days offered, 1 of 100 raised an alarm. The bend is truly in the data then, and nothing in the column can say why. Only naming the count can.
  - **A limit by site** on the raw load: right in 0 of 20, about 42% caught. As a share of each site's 95th percentile: right in 20 of 20, 99% caught. D07's second column is needed.
  - **Less of the range.** Seen only to the 80th percentile, a bend at 70 was found in 10 of 20, and a queue's takeoff in 3 of 20. Seen to the 60th, neither. What isn't in the range can't be found, and the Report must give the range.
  - A smooth wave that no scale here draws is told as 3 or 4 breaks. It still catches 96%.

  **6. `most_breaks`.**

  | | Unrestricted | 50 | 3 | 2 |
  |---|---|---|---|---|
  | 18 plans: caught | 98.3 | not run | 98.3 | 96.8 |
  | 18 plans: right number | 644/720 | not run | 644/720 | 564/720, 75 capped |
  | Eight bends: caught, breaks found | 94.3, 8 in 18 of 20 | the same | 47.4, always 3 | 37.1, always 2 |
  | Eight bends: fits and passes | 1,542 | the same | 618 | 365 |
  | False finds | the same gate, so the same at every cap | | | |

  - **Many breaks that are each proven did not predict worse than few.** With 8 planted, a cap of 3 lost half. With 3 or fewer planted, unrestricted invented no more than a cap of 3 did. Keep it as the default.
  - The cap was reported as biting in 75 of the 80 tables with 3 planted and a cap of 2, and in 40 of 40 with 8 planted and a cap of 2 or 3.

  **7. Which scout,** 40 tables a plan, number Targets. Right within 8 percentiles, and larger than on 95% of lines:

  | | One bend | Late bend | One jump | Late jump |
  |---|---|---|---|---|
  | **One pass over every place** | 39 | 40 | 40 | 40 |
  | Running sum of residuals alone | 1 | 12 | 40 | 22 |
  | First derivative of what is left, smoothed | 0 | 40 | 9 | 40 |
  | Second derivative, smoothed | 20 | 0 | 0 | 0 |
  | Boosting's largest step | 1 | 34 | 36 | 40 |

  The user's idea holds in its exact form. The one pass *is* the running sum and its own running sum, each scaled by how well that place could be seen, so it needs no smoothing and sees near the ends. Boosting costs about 50 times more and misses bends.

  **8. The three procedures of research 03.** On the 720 tables, BIC alone counts right in 643 and the test with BIC in 644, with the same curves. The test saves 23% of the fits. A bend as the default does the jump test's work. Trying every scale with exact breaks and no gate, on 80 tables, caught 99.1 against 99.0, at 9 times the time.

  **What weakens this.**
  - The generator and the procedure share some curves (powers, exponentials, a queue), and I had read the plans before I chose them. "Wave" is the only smooth curve that no scale draws.
  - Development used the same plans with other seeds, so the constants suit them. A new kind of shape is untested.
  - The grid is my own build. It had the generator's own steps, but its places are whole percentiles; finer ones would narrow its loss on jumps.
  - Both mends were found after the results, so ticket 10 should measure them on fresh seeds.
  - The takeoff point of a yes/no Target is read on the log odds, so that a line stays steady. Reading it on the chance wasn't measured.
  - Not run: missing values, more than 50 Predictors, over 10,000 rows, two shaped Predictors at once, or shapes inside Segments.

  **What 04, 09, 10 and 11 should know.**
  - **10:** build steps 1 to 5 from the rules Comment, with both mends. The gate reads one random sign a *Unit*. Log a hint where the gate passes and no shape beats the line: 38 of 600 empty tables had one. Offer each kept ratio as a column: a ratio's bend was counted right in 18 of 20 for numbers, 6 of 20 for yes/no.
  - **09:** the whole curve and the scales between breaks come from the same search, so 09 mostly adds names and chains. A scale with one free constant drew every planted chain without a hinge. The test for "a line misses something" is the gate.
  - **11:** lead with the takeoff point and its interval. Name one kind only where no other is possible, else name both. Give the range it was read over. Say where a load is an average and the number averaged isn't offered.
  - **04:** remove what the shapes explain before looking for Segments, and give a load as a share of its own site's peak: pooled, one limit a site looks like several breaks. The gate's repeated signs can serve Segments too [inferred].

  **For the user:** nothing is blocked. The definition of the takeoff point (D30) is still provisional, and worked as written.

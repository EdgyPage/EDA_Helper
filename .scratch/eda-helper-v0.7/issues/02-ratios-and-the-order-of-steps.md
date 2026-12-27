# 02: Ratios, their floor, and what comes first

Type: research
Status: resolved
Blocked by: 01

## Question

Which ratios are offered, in what order are they made, and why are most planted ones lost?

- **The floor.** Check 0.6's `exp(median - 2 x s)` on fresh Studies, since its 2 was picked on the runs that judged it. Include a
  column of few values, where it was weaker.
- **Forms** ([D11](../decisions.md#d11---ratios-provisional)): both ways round, the share, and the log ratio. Offer all, or fewer?
- **Order.** Compare a transform before a ratio with one after it. Compare a break on a ratio with one on its parts.
- **The larger loss.** 0.6 found the untested true form worth 1.89 points more than every form together: 50 of 192 pairs never
  reached the ten places, and the proof on Validation dropped most of the rest. Measure what more places, or another proof,
  gains, and what each invents where nothing is planted.
- A load relative to its own site's usual peak ([D07](../decisions.md#d07---load-provisional)): which statistic is the peak, learned on Training?

## Done when

Each question has a rule to build, with its gain, its harm where nothing is planted, and its cost in fits.

## Answer

**Offer every form, order and floor, rank them by a slope in closed form, and fit only the best 5.** On 576 new Studies this short list caught 1.7 percent more of the truth than
the naive grid (0.8 to 2.6), with 14 fits in place of 162. It listed nothing in 200 Studies with nothing planted. On yes/no Targets alone a match isn't shown (-0.3, -2.0 to +1.4).

- **The floor:** 0.6's 2 is the best fixed number of SDs, but the floor is better picked by the same slope, from 1, 2 and 3 robust SD and the lowest 5%. That matches a grid of floors and adds no fits.
- **Forms:** all of them, as candidates. A candidate costs a slope and not a fit.
- **Order:** the ratio from raw columns first, then the transform. A break may lie on the ratio or on a part, and neither place wins, so both are tried. There a match isn't shown (-0.7, -1.2 to -0.2).
- **The larger loss** is the missing floor and the proof, not the ten places: today keeps 21% of planted pairs, a floor both ways round 55%, and a gate with proof by slope 73%.
- **The peak:** the 3 statistics whose lines cost least on Training, then Validation. The relative load is held at 1.5 peaks, and a site never seen gets the middle one with a flag. The pick matches its grid (+0.26, -0.17 to +0.71).

A listed ratio may stand for a curve in one column, so the Report calls it a ratio only where its slope also passes beside bent columns. No whole search of explore was run. The
figures, the rules in full and what weakens them are in the last Comment.

## Comments

- 2026-12-26, measuring, **the rules, written before the main run.** Nothing in the Toolbox is changed, at `b6946d66`. Scripts are in
  `02-scripts` (on branch `research/v07-02-ratios`): `ratios.py` holds the forms, floors and evidence, `run.py` the Studies, `summary.py`, also written
  now, the tables. Seeds start with 202. Looked at before this: 5 pilot Studies for time, 240 with nothing planted to check that the slopes' p
  values are honest (they are: 5 to 7% of Studies kept a ratio at a 5% limit), a pilot search, and a trial of the scripts, none of them in the run.
  - **A gain** is on 4,000 fresh rows, in points of the baseline's loss, for the better of a line (OLS or Logit) and a small boosting by
    Validation. The baseline is the Training median or share of a yes. **Kept** means any form of the planted pair is kept.
  - **1. The floor.** 1,440 Studies of 1,200 Training rows, gains averaged over a line, 25 neighbours and a linear support vector model: 0.6's nine
    kinds of low column with few values among them, a tenth of few values with zeros, no strays, 1 in 1,000 or 3 in 100, and three
    readings of what the process does with a low value, since a truth with a floor in it favours a like floor. Twelve floors, and the share, which needs none.
    **0.6's 2 stands** unless another floor beats it by 0.1 points with an interval above 0, and is worse on no kind by more than 0.25.
  - **2 and 4. Forms, places, proof.** 1,736 Studies: planted ratios of 01's five kinds and 43's four truths, nothing planted (400),
    lines, lines with skewed or spreading errors, curves and breaks in one column, 4 rows a Unit, and 19 number columns in place of 5.
    Every rule is forms by places by proof, 175 in all, beside today's as it is.
    - *Places:* the first 10 or 25 by today's screen, all pairs, the first 10 by the forms' own slopes on Training, and **a gate**: any
      number of pairs, each with a form whose Training slope passes at 10% false finds over every pair and form.
    - *Proofs:* today's gain in loss; the same by squared miss; **the feature's slope on Validation**, in the direction Training gave,
      beside its pair's two lines; that slope beside every column, each free to bend, so that a curve in one column can't pass for a ratio;
      and that one asked of Training at 5% first. All adjusted by Benjamini and Hochberg at 5% over what was sent.
    - *Fits:* today spends two a form tested. The slopes beside bent columns need two in all, one on each part, however many forms.
    - **The rule chosen** is the one of 15 named in `stage.WORTH_RULES` with the highest mean gain on planted Studies, of those that keep a
      ratio in at most 5% of Studies with nothing planted (each Target type) and 5% of lines and one-column curves. Gains within 0.05
      points go to the fewest fits. It is chosen on the even-numbered Studies, and its figures are read on the odd ones.
  - **3. Order.** 352 Studies of 5,000 rows with the pair told, so that only the order differs: a plain ratio, a transform after it (log, root,
    levelling off), before it (root or log of a part), and a bend or jump on the ratio or on a part. Break places come from the running sum of
    residuals, not a sweep. An order is built if it beats the ratio alone over all truths with an interval above 0; of two, the better one.
  - **5. The peak.** 480 Studies of 4,000 rows, 10 sites from about 1,400 rows to 30, and 2 only in the fresh rows; sites equally busy or not;
    with 1 stray in 200 or none; a bend at a share of what the site can hold, or of its own 95th percentile; nothing; and a line in the raw load.
    The best peak has the highest gain for a line with one bend on seen sites, over all planted Studies. For a new site, the same on unseen sites.
  - **Whole searches,** last: the chosen rule in explore's models step, beside today's and the planted ratio given untested, on 48 new Studies
    of 5,000 rows, 12 with nothing planted, 132 searches.
  - Today's proof draws its resamples once a Study here, not once a test, to save time. In 32 trials it kept the same ratios in 31.
  - Counts have 95% Wilson intervals, gains 95% bootstrap intervals over Studies. At most 4 processes of one thread.

- 2026-12-26, measuring, **an added comparison with a naive grid, its rules written before it runs.** The user changed how 0.7 is judged while the main
  run was going: a method must match a naive grid search on fresh rows, better still exceed it, with less search. The rules and run above stay as
  they are. Written with question 1's tables seen, and nothing yet of questions 2 to 5.
  - **Match:** the paired difference in percent caught, rule less grid, has its whole 95% interval above -0.5 points. **Exceed:** above 0. Fits and
    seconds are shown beside it. A ratio kept in at most 5% of Studies with nothing planted stays an absolute limit.
  - **Forms, places, proof** (`grid.py`): on 276 of the stage's own Studies, by number and none the choice was read on, 224 planted and 52 with nothing:
    all 10 pairs by 8 candidates (the four forms, the ratio both ways straightened after, and both ways made of straightened columns), each added
    to the line and to boosting, 162 fits, and the best of all taken by Validation, no feature included. Beside it, every candidate held to today's proof, the only
    one of the two that can meet the 5%.
  - **Order, floor, peak:** the same Studies again, with Validation's loss kept as well. The grid takes the arm with the lowest one in each Study. Order:
    all 352. Floor: 720, half of each cell. Peak: all 480, for the line.
  - **The ceiling** is the planted truth itself: 100% caught, and its gain in points is shown.

- 2026-12-26, measuring, **a second rule, written before its run, after the first one lost to the grid.** The chosen rule caught 3.4 percent less than the grid (5.3 to
  1.5 less), nearly all of it on yes/no Targets and on log truths, which a bent column already explains. `explore.py` tried 16 cheap rules on the
  grid's 276 Studies. One came level, so those Studies chose it and can't judge it.
  - **The short list** (`short.py`): the grid's 80 candidates, each with its slope on Training beside plain lines, in closed form. Those that
    pass at 10% false finds there, then at 5% on Validation in the same direction, are ranked by the Training slope. The best 5 are fitted, one
    at a time and together, and Validation picks, no feature included: at most 16 fits, with the two for slopes. A ratio kept may stand for a curve in one
    column, which these slopes can't tell apart, so it is counted, and not against the 5% where nothing is planted.
  - **A second arm** picks each candidate's floor by the same slope, from 1, 2 and 3 robust SD and the lowest 5%, each counted in the family.
  - **992 new Studies:** 576 planted and 60 with nothing planted beside the grid, 140 more with nothing planted, 144 curves in one column, 72 lines.
    Match and exceed as above; "listed" on nothing planted must be at most 5%.
  - **The floor by slope,** on 720 new Studies of question 1: the floor with the strongest Training slope, against the grid over the 12.
  - **The whole searches** take 200 seconds each while the machine is shared. They ran for 7 minutes, were stopped unread for these, and go
    on last, by Study, for as long as fits. They hold the first rule.

- 2026-12-27, measuring, **how cost is shown, written before it is measured.** The user wants cost as growth, not wall time. `scaling.py` takes the short list and the
  grid in turn on the same tables, 3 a size, by the process's own CPU time, fits and slopes: 1,250 to 10,000 Training rows with 5 number columns, and 5, 10
  and 20 columns at 1,250 rows. It gives the ratio for each doubling with its range. Seconds noted earlier were taken on a shared machine and are kept, but no
  finding rests on them. From here on the runs use 2 processes at the lowest priority, since 0.6's session comes first. No rule, seed or cell changed.
  - **The whole searches are cut.** At 200 seconds each on 2 processes the 132 would take over 3 hours, and they hold the first rule, which the grid
    beat. 8 had run and weren't read.

- 2026-12-27, measuring, **the same idea for order and for the peak, its rules written before it runs.** Seen by now: every table but the cost's. No fixed order, floor or
  peak matches its grid, while the short list exceeds its own and the floor taken by its slope on Training matches. So, on 352 and 240 new Studies with a relation planted:
  - **The rule:** each arm's line is solved once on Training and ranked by Schwarz's cost, which charges the log of the rows for each term. The best 3 are fitted
    in full and Validation picks. The single best is shown beside it. The grid fits every arm: 12 for order, breaks included, and 18 for the peak, which are
    the nine statistics as they are, and each held to 1.5 peaks with a new site given the middle relative load. Match and exceed as above.
  - Question 5's gain on sites never seen is shown with it, since the held peak and that answer for a new site weren't tried together before.

- 2026-12-27, measuring, **what order's and the peak's picks find where nothing is planted, written before it runs.** 240 Studies, 120 for each. An arm is taken only if its cost on
  Training is below that of the line without it, the raw columns or the load alone with its own bend. The best 3 taken go to Validation, which may
  still prefer the line without. What it then keeps must be at most 5%. If it is more, the pick needs a proof of its own, and I say so.

- 2026-12-27, **the results.** Nothing in the Toolbox was changed, at `b6946d66`. **In short: offer every form, order and floor, but fit almost none of them. A slope
  in closed form ranks them on Training, a gate drops the rest, and the best 5 are fitted. On new Studies that catches 1.7 percent more than the naive grid with 14 fits in place of
  162, and lists nothing in 200 Studies with nothing planted. Most planted ratios are lost today to the floor and to the proof. More places find fewer.**

  Every table is in [02-tables](../research/02-tables/). "Caught" is the percent of the truth caught on fresh rows: 100 is the ceiling. "Less the grid" is paired by Study.

  **1. The rules beside the naive grid**, each on Studies that didn't choose it:

  | Question | Rule | Caught, less the grid | Fits, rule and grid | |
  |---|---|---|---|---|
  | Forms, order, places, proof | the short list, its floor by slope (576 Studies) | **+1.68 (+0.77 to +2.62)** | 14, 162 | **exceeds** |
  | | the short list, one floor of 2 SD | +0.15 (-0.66 to +1.03) | 14, 162 | level, match not shown |
  | | my first rule, by bent slopes alone (224) | -3.38 (-5.34 to -1.50) | 4, 162 | **misses** |
  | Floor | the strongest Training slope of four (720) | -0.10 (-0.44 to +0.21) | none added, 11 a model | **matches** * |
  | | always 2 robust SD | -2.88 (-3.35 to -2.41) | | misses |
  | Order, pair told | best 3 of 12 on Training, then Validation (352) ** | -0.07 (-0.32 to +0.15) | 6 and 12 lines solved, 24 | **matches** |
  | | the same, where a break is planted (128) ** | -0.68 (-1.18 to -0.22) | 6, 24 | match not shown |
  | A site's peak | best 3 of 18 on Training, then Validation (240) | +0.26 (-0.17 to +0.71) | 3 and 18 lines solved, 18 | **matches** |
  | | the single best on Training, shown beside it | +0.75 (+0.08 to +1.52) | 1 and 18 solved, 18 | exceeds, not the written rule |

  \* With 1e-9 left out of the grid, after the results. With it, the grid took it once and its line ran off to millions in that Study, so the mean says nothing. The median is +0.03 then.

  \*\* Each arm must also beat the line without it on Training, a gate I added last, for the harm below. Without it, as first written, these are +0.03 (-0.19 to +0.24) and -0.52 (-0.91 to -0.15).

  - The ceiling in points of the baseline's loss is 7.65 over the 576. No ratio gives 5.51, the grid 6.52, the short list 6.69: +0.16 on the grid (0.10 to 0.23).
  - **By Target:** number +3.63 (2.71 to 4.62), and **yes/no -0.28 (-1.97 to +1.39), so a match isn't shown there.** At 5,000 rows yes/no is worse: -1.20 (-2.25 to -0.22), or 0.06 points.
  - The grid had one floor and the short list four, so part of the +1.68 is a wider choice. With the same candidates they are level.

  **2. Where a planted ratio is lost** (918 Studies, any form of the planted pair kept):

  | | Kept | Nothing planted | A curve in one column taken for a ratio |
  |---|---|---|---|
  | Today | 197, 21% (19 to 24) | 1/446 | 15/192, 8% (5 to 12) |
  | With a floor, both ways round | 505, 55% (52 to 58) | 4/446 | 62/192, 32% (26 to 39) |
  | The same, every pair in place of ten | 53% | 1% | 36% |
  | Ten places, proof by the bent slope | 586, 64% (61 to 67) | 19/446, 4% | 6/192, 3% (1 to 7) |
  | The gate in place of ten, bent slope | 650, 71% (68 to 74) | 2/446 | 1/192, 1% (0 to 3) |
  | The same with the share (my first rule) | 672, 73% (70 to 76) | 1/446, 0% (0 to 1) | 1/192, 1% (0 to 3) |

  - **The ten places lose little here:** 40 of 918 planted pairs were past ten, 4% (3 to 6), and none of 32 with 19 number columns. 0.6 found 50 of 192, at 1,200 rows. More places only lengthen the list the proof corrects for.
  - Zeros and negatives below the line: 0 of 240 kept today, 208 of 240 by the first rule. At 1,200 rows with a yes/no Target it still keeps only 38% (32 to 45).
  - Today's proof asks for a gain in loss on Validation, which is weak for a small sample. A slope asks only for the direction and its spread. One fit then serves every form.

  **3. The rules to build**

  - **Forms (question 2): all of them, as candidates.** Both ways round, the share, the log ratio, and each ratio straightened after it is made and made of straightened columns. No form is best for
    every truth: told the pair, the ratio gained 1.27 points where a ratio was planted, the share 1.57 on a share, the log ratio 1.26 on a log, and each little elsewhere. A candidate costs a slope, not a fit.
    The share is `a / (|a| + |b|)` with b's sign: the plain share for positive columns, and between -1 and 1 always.
  - **Places and proof (question 4): the short list.**
    1. One additive fit on Training, every column a plain line. Each candidate's t is its slope beside that fit, with a spread that holds where errors spread, summed by Unit.
    2. The gate: Benjamini and Hochberg at 10% over every candidate and floor. Then the same slope on Validation, in the same direction, at 5% over those sent.
    3. The best 5 by Training's t are fitted one at a time, then together. Validation picks, no ratio included.
    - *Harm:* listed in 0 of 200 Studies with nothing planted (0 to 2%). The grid took a ratio in 60 of 60 and lost 0.3 to 0.4 points.
    - *It doesn't prove a ratio.* In 119 of 144 Studies with only a curve in one column it lists one, which stands for the curve and gains 0.6 points. **So the Report says "ratio" only where
      the slope beside bent columns also passes** (1 of 192 false). Otherwise it says a curve may explain it. Once 10 and 09 offer breaks and curves, those should compete first.
  - **The floor (question 1): by slope, from 1, 2 and 3 robust SD and the lowest 5%.** 0.6's 2 is the best single number of its kind: 1.5 and 2.5 are 0.05 to 0.06 points worse, 1 and 3 0.2, the lowest 1% 0.31 (0.26 to 0.37).
    By my written rule it stands. But no fixed floor comes near choosing one. On few values 2 SD caught 4.5 less than the grid, on a column that crosses 0 9.8 less, and on few values with zeros 6.4 less; by slope those are +0.5, -0.9 and -0.2.
    The lowest 5% is as good as 2 SD on average (+0.02) and better on few values (1.54 points against 1.03). It would fail with over 5% strays. Never 1e-9.
  - **Order (question 3): the ratio from raw columns first, then the transform.** Beside the ratio, straightening it adds 0.18 points (0.15 to 0.21), and a ratio of straightened columns 0.06 (0.04 to 0.08). In place of the ratio, both lose.
    Keep both as candidates, since the slope is free. **A break: neither place wins.** A jump on the ratio is worth +0.44 there and 0.00 on the parts. A bend in a part is worth +0.35 to +0.43 as a ratio of the bent part, and +0.02 to +0.04 on the ratio. A bend on the ratio is worth the same either way (+0.23, +0.24).
    So 03's search runs on each listed ratio and on each part. Training's cost (Schwarz's, below) keeps the best 3 arms that beat the line without them, and Validation picks.
    - *Harm:* 0 of 120 Studies with nothing planted kept one (0 to 3%). The grid took one in 104.
  - **The peak (question 5): each statistic is one line on Training, the 3 of lowest cost go to Validation.** Schwarz's cost, for the median, mean, 75th, 90th, 95th and 99th percentiles, the largest and 2 robust SD above the median. If only one can be built, the 95th.
    - **Hold the relative load at 1.5 peaks.** With 1 stray in 200 the unheld 95th gained a line 0.2 to 0.5 points, and the held one 3.2 to 4.4.
    - **A site never seen gets the middle relative load, and a flag.** The middle of the sites' peaks, or the peak of all rows, did far worse. Held and with that answer, new sites gained 9.5 points on the raw load (5.6 to 14.0), whose own line runs off there.
      That last figure takes the single best of the 9 held arms on Training. Both limits were set after the results, so 07 should check it.
    - *Harm:* 0 of 120 with nothing planted kept one (0 to 3%), where the peak must beat the load alone on Training and then on Validation. The grid took one in 83. With a line in the raw load, the 95th's slope passed in 6 of 120. Mixing small sites with the rest made them worse.


  **4. Cost as growth**, by each process's own CPU time, 3 tables a size, the methods in turn. Each figure is the ratio for a doubling, with its range:

  | | Fits | Slopes | CPU, short list with 4 floors | CPU, grid |
  |---|---|---|---|---|
  | Rows, 1,250 to 2,500 | none added | none added | 1.6 (1.2 to 2.0) | 1.3 (1.2 to 1.4) |
  | 2,500 to 5,000 | none added | none added | 1.7 (1.2 to 1.9) | 1.3 (1.2 to 1.5) |
  | 5,000 to 10,000 | none added | none added | 1.7 (1.4 to 2.2) | 1.7 (1.5 to 1.8) |
  | Number columns, 5 to 10 | short 1.0, grid 4.5 | 4.5 | 2.8 (2.5 to 3.5) | 5.3 (4.7 to 5.8) |
  | 10 to 20 | short 1.0, grid 4.2 | 4.2 | 4.2 (3.7 to 4.7) | 5.5 (5.1 to 5.8) |

  - Both make every pair, so both grow with the square of the columns. **The grid pays for that in fits (162, 722, 3,042), the short list only in slopes: it fits at most 16 at any width.** Its CPU goes mostly to
    making the candidates, and I think to the search for each ratio's power [inferred]. With one floor it grows by 1.8 and 3.4 with the columns.

  **5. What weakens this.**
  - **No whole search of explore was run,** so what the +1.68 is worth among its own models isn't known. The gains are for the better of a line and one small boosting. Boosting alone gains about 0.2 points from a ratio, a line about 3. 07 should run explore before and after.
  - The grid came after the main run began, at the user's word. The short list was chosen on the first grid's Studies and tested on others. The rules for each run were committed before it ran.
  - The comparison with the grid is by one ratio at a time. A grid over pairs of ratios wasn't tried.
  - Plain yes/no lines list a ratio in 4 of 24. Where a second column counts too, the bent slope passed in 7 of 30. I think this is because the slopes fit a straight line through chances, which two columns together bend [inferred].
  - Yes/no at 1,200 rows is where most is still lost: 70 caught of 100, by the grid as well.
  - Planted signals hold 20%. 5% and 50% weren't run, nor missing values, several classes, or a ratio inside one Segment.
  - Two scripts gained outputs after the main run. The same seeds gave the same figures to the last digit. Two processes in place of four from midnight changes none.
  - For order and the peak the pair, or the load, was told. In use they come after the short list, not in its place.

  **6. What the next tickets should know.**
  - **06:** the order of making is raw columns, ratios, breaks, then transforms, as D29 has it. `fitted_power_of` can fail on a ratio: SciPy raised `BracketError` on one in a table of 20 columns. Leave that candidate out and log it.
  - **07:** the short list replaces ten places and the proof by loss for ratios. `rows_a_unit` above 1 was tested in the bent slope only (29 of 30 planted ratios kept, 4 rows a Unit). Products and slopes by level still use today's stage. The same list may serve them: not tested.
  - **10:** offer breaks on each listed ratio and its parts, and take the best 3 by Training's cost. That misses the grid by 0.7 on breaks, so 03's exact placing should be tried in place of my one knot from the running sum.
  - **For the user:** nothing is needed to go on. Two things to know: a ratio may be used to predict where the Report can't call it one, and a match on yes/no Targets isn't shown.

# 03: Methods for counting breaks and finding Segments

Reading for tickets 03 and 04, 2026-12-26. **[read]** is the paper's own text at the place given, **[abstract]** an abstract
or another paper's account, **[inferred]** my reasoning. Numbers in brackets are sources. Nothing was run.

## In short

1. **No paper read covers our whole case:** many bends, many Predictors, several rows a Unit.
2. **Over-counting is built into** any test at a fixed 5%. Remedies: exact placing, a level that tightens with rows, or a BIC penalty.
3. **The lowest cross-validated error over-counts breaks:** it bent 22 to 42% of straight lines [read, 5, Table 12].
4. **Ignoring that rows share a store invents Segments:** in 33% of tables, against 4% [read, 9, p. 19].
5. **A model for each store is a poor default.** Slopes held back were never worse on average [read, 15, §5.2].

## A. Breaks

### Bai and Perron: many jumps

I read their 1995 working paper [1] and a 2018 survey by Perron and a co-author [2].

1. Set the fewest rows a stretch may have. Store the squared error of every stretch from row i to row j.
2. Find the best single break for every end point, then the best two from those, and so on: the true best placing for each number of
   breaks [read, 1, App. B].
3. With l breaks placed, search each stretch for one more. Accept the best if it passes a critical value that allows for the
   search. Repeat until one fails [read, 1, §5.2.2].

- **Constants.** Breaks at least 5% of rows apart [read, 1].
- **Cost.** About n²/2 stretches, whatever the number of breaks [read, 2, p. 4]; 20,000 on 200 bins [inferred].
- **False finds.** Each step at a fixed level keeps a chance of one too many. A level falling slowly to 0 as rows grow fixes
  that [read, 1, Prop. 9].
- **Failures.** It can stop too early. So first test "none" against "up to 5"
  [read, 2, pp. 10-11]. False finds can be severe if the errors' variance changes [read, 2, p. 12].
- **It doesn't fit bends directly.** Step 2 needs stretches that share no coefficient [read, 1, App. B]; lines that meet share some [inferred].

### Muggeo: bends placed exactly

1. Guess each bend c. Regress on `x`, `max(x-c, 0)` and `-(x>c)` for all bends together, beside the other Predictors.
2. Move each c by the third coefficient over the second, until that gap is near 0 [read, 3, p. 20].
3. Restart from bootstrap samples to escape poor solutions [read, 4].

- **Constants.** 10 restarts, 30 iterations, bends kept off the outer 5%, at least 2 rows a stretch [read, 4].
- **Cost.** One regression an iteration. Yes/no Targets use a logistic one [read, 3].
- **Counting.** He advises BIC. The ordinary test's false finds are three to five times nominal [read, 3, p. 21], as our probe found.

### Counting rules compared

Priulla and D'Angelo: 500 tables a cell, at most 3 bends, strong signals. Percent with the right number [read, 5, Tables 2, 3, 12]:

| Rule | Straight, 500 rows | 3 bends, 100 rows | 3 bends, 500 rows | Yes/no, 3 bends, 500 rows |
|---|---|---|---|---|
| AIC | 56 | 99 | 100 | 51 |
| BIC | 99 | 90 | 100 | 8 |
| BIC, penalty times log(log n) | 100 | 73 | 100 | 1 |
| Score test of each bend, at 5%/3 | 99 | 65 | 100 | 13 |
| Lowest 5-fold error | 78 | 71 | 100 | - |

**On counts, every rule but the score test gave a straight line 3 bends** in 61 to 90% of tables; the score test was right in about 35%
[read, 5, Table 5]. The likely cause is scatter the model didn't allow for [inferred].

### Hansen: testing a searched break

1. Fit the straight model; keep residuals e. Compute F for the best bend over a grid.
2. Set y* = e·u, with u standard normal for each row, and repeat the whole search. The p-value is the share of F* above F [read, 6, Algorithm 1].

- **Constants.** At least 5% of rows on each side; 10,000 repeats advised, all fitted at once [read, 6].
- **Cost.** Rows x places x repeats, for each Predictor [inferred]. **Size** was 10.6% at a nominal 10%, with modest power, on 218 rows [read, 6].
- **Several rows a Unit.** His panel paper redraws each Unit's residuals as a block and repeats the search [read, 7, p. 351]. For a second
  break it starts from the one-break fit, and he expects less accuracy [read, 7, p. 355].

**Clusters in general** [read, 8, §5.3, §9]. Multiply all of a cluster's residuals by one random +1 or -1, from the fit without the tested
effect. It is often accurate, but unreliable when clusters are few or unequal, or few carry the effect. **I found no proof for a searched
break with clusters.**

### Lin, Wei and Ying: the running sum of residuals

1. Sum residuals in the Predictor's order; take the largest distance from 0.
2. Compare with sums where each *Unit's* residuals get one random normal, corrected for the fitted coefficients [read, 10, §2.2, §3.2].

- 1,000 to 10,000 draws; covers yes/no Targets, repeated rows and errors that spread [read, 10].
- **A moving sum** over half the Predictor's range was slightly stronger, and sound at 50 rows. Small values dominate the plain sum
  [read, 10, p. 4], so a bend high up is its weak spot [inferred].
- **It can accuse the wrong column:** one Predictor's misfit shows in another that goes with it [read, 10, p. 6].

### Jump or bend: Hidalgo and others

1. Fit the best free break (jump and new slope), then the best bend. T = n(bend's error - free error) / free error.
2. Make new Targets from the bend's curve plus the free fit's residuals times random weights; refit both. Call it a jump if T is
   beyond 95% of the repeats [read, 11, Algorithm 1].

- **Constants.** Outer 10% of values left out; n/2 even places tried [read, 11, §5].
- **False jumps** 4 to 9% at a nominal 5%, with spreading errors. **Power** near 100% for big jumps at 250 rows, about 5% for small ones
  [read, 11, Tables 1-3].
- **Say which kind it is.** A bend's place sharpens with the square root of n if a bend is imposed, only with the cube root if not
  [read, 11, p. 2].
- One break only.

### Many Predictors at once: Romano and Wolf

1. In each repeat use the *same* random weights for every Predictor. Keep the largest statistic over all Predictors and places.
2. Accept every Predictor above the 95th percentile of those. Drop them, recompute over the rest, and repeat until none is added [read, 12, Algorithm 2.1, §4].

This holds the chance of *any* false find at 5%, less strictly than Bonferroni where Predictors go together. A few hundred repeats are enough. Refitting after each accepted break is outside its proof [inferred].

## B. Segments

### Model-based partitioning (read in full) [13]

1. Fit one model. A row's scores are its residual times each column, intercept included.
2. **Number column:** order the scores by it and form running sums, scaled by their covariance. Take the largest squared size over all cuts,
   divided by t(1-t), t being the share of rows below. Its p-value allows for the search.
3. **Category of C levels:** sum the scores in each level; chi-square on k(C-1) degrees of freedom, for k coefficients.
4. Multiply p-values by the number of columns. Split on the smallest if it is under 5%, else stop.
5. Cut where two models leave the least error. Repeat inside each part.

- **Constants.** 10% trimmed at each end, for the test only; fewest rows 10 on 180 rows, 40 on 500 to 700 [read, 13, §3-4].
- **Cost.** One fit a node; each column costs a sort and k sums. Splitting a category in two tries about 2^(C-1) groupings [read, 13, §3.3]:
  2,047 for 12 stores, hopeless for 40. Clustering stores by slope is the way out [inferred].
- **False finds and power.** 500 rows, six columns: 19 of 500 stable tables were split. A change of 1 in intercept or slope, equal to the
  errors' standard deviation, was found in 500 of 500 [read, 13, §5].
- **Failures** [read, 13, §5]: greedy; can miss columns that matter only together; a column both in the model and split on needs another test.
- **With many rows** tiny differences pass. The authors' manual advises a far smaller level, or pruning by BIC [read, 14, §3.5].

### Clustered rows: GLMM trees

I read the 2015 working paper.

1. Set store effects to 0. 2. Grow the tree with them as a fixed offset. 3. Fit a mixed model: the tree's leaves, and a random intercept a store.
4. Repeat 2 and 3 until the log-likelihood moves under 0.001 [read, 9, §2.4].

- **Constants.** 5% with Bonferroni, 20 rows a leaf, depth 4 [read, 9, §3.3].
- **It found** the true tree in 90% of tables, against 61% when stores were ignored [read, 9, §5].
- Only intercepts varied in the test. **A column measured once a store** needs its scores' covariance taken by store, a setting in the R
  package [read, 22].

### M5

The part worth taking is smoothing: a leaf's prediction p becomes (n·p + 15·q)/(n + 15), with q
the parent's and n the leaf's rows. It lifted one correlation from 0.91 to 0.92, and slightly hurt where the split was real
[read, 16, Tables 1, 3]. A smoothed row has no single model, against D14 [inferred].

### Clusterwise regression

1. Assign groups at random. 2. Fit a regression a group. 3. Move each row, *or each whole store*, to the regression with least squared error. 4. Repeat
2 and 3; restart many times [read, 17, §3.1]. DeSarbo and Cron fit a mixture by EM instead; Späth moves rows [abstract].

- **By row it is a trap.** It finds a high R² where nothing is related, and a new row can't be placed without its outcome [read, 17, §1, §6.1].
  The original warning compares with shuffled Targets [abstract, 18].
- **By store it is what ticket 04 needs.** Moving whole hospitals did best of the methods tried on 400,000 claims from about 2,000
  hospitals [read, 17, §6.3].
- **Number of groups.** AIC did very poorly, BIC-like rules well [read, 19, §5]. With a free error variance for each group, BIC was right in 17 to 62%
  of tables at 200 rows; with variances held in bounds, 90 to 99% [read, 20, Table 5].

### The rival: one model, slopes held back

Fit each store: slopes b, error variance s². Take the stores' mean slopes m and covariance D. Use
(X'X/s² + D⁻¹)⁻¹ (X'y/s² + D⁻¹m) [read, 15, eq. 44]. With 12 stores D is poorly known and needs a simpler form [inferred].

- **Separate models lose** when their estimation error, which shrinks with rows, exceeds how much slopes truly differ [read, 15, eq. 24]. At 20
  rows and little difference, full pooling cut error by up to 25%. At 100 rows and large differences it was up to 60% *worse* [read, 15, Table 1].
- Home radon: error 0.84 pooled, 0.86 separate, 0.79 held back [read, 21, p. 4].

## Ticket 03's open questions

| Question | What the papers say |
|---|---|
| Over-counting | Place exactly [3]; tighten with n [1] or use BIC [3, 5]. That our grid caused it stays [inferred] |
| Bend or jump | A test for one break [11]. Small jumps will be called bends |
| Scale, smooth curves, boosting as scout | Not answered |
| Yes/no Targets | The pieces extend, but the third bend was mostly missed at 500 rows [5] |
| Other Predictors | Keep them in every fit; reread residuals after each accepted break [10] |
| Rows within Units, spreading errors | One random weight a Unit [8, 10] |
| Many Predictors | Largest statistic over all of them [12] |
| Fewest rows | Only customs: 5% [1, 6] or 10% [11, 13]. Count Units too [inferred] |
| A break faked by averaging | Not answered. Put the number of rows averaged in the straight model, and plant it in 01's set [inferred] |
| The limit | Nothing read tests above 5 |

## Ticket 04's open questions

| Question | What the papers say |
|---|---|
| Smaller differences | One standard deviation is easy at 500 rows [13]; less is unmeasured |
| Any column, nested splits | Yes; "weekend" costs one cheap test [13] |
| Breaks or Segments first | Not answered. Try both orders on fresh rows [inferred] |
| The rival | Favoured with few rows a store [15, 21] |
| Fewest rows | 10 to 40 by custom [9, 13]; rows must outweigh slope error [15] |
| A new store | Only a split on a known column can place it; else the all-rows model [inferred] |
| Segments by looks | Lost to whole-hospital groups on the claims [17] |
| False Segments | Bonferroni in a node; a split counts only if all above it passed [13, §5], store effects removed first [9] |

## Where they disagree

- **Tests or criteria?** Perron's survey reports sequential tests beating criteria [2, p. 11]. Priulla and D'Angelo find a heavier BIC best for number
  Targets, tests better for yes/no and counts [5].
- **One at a time, or together?** One at a time is sound for jumps with many rows [1, 7]. Our probe found it fails for bends.
- **Validation as judge.** Priulla's lowest error over-counted; our probe on kinds of store, which asked for a gain clear of noise, didn't.

## Most worth testing

**Ticket 03**
1. **Place exactly, then test with one weight a Unit.** Grid, all bends moved together, Muggeo's steps, then Hansen's test of one more. The largest
   statistic over all Predictors gates the first break. Compare 5% with a level that falls with rows.
2. **The same placing, counted by BIC,** plain and heavier. No repeats, so far cheaper.
3. **The jump test** on each break kept, with a bend as the default.

**Ticket 04**
1. **Partitioning with store effects removed first,** covariance by store for store-level columns, and BIC pruning.
2. **Whole stores moved between regressions,** many starts, 02's slope clusters among them. Keep a number only if clear of noise on
   Validation and better than on shuffled Targets.
3. **The held-back model,** as the rival both must beat.

## Sources

1. Bai, Perron (1995 working paper of the 1998 article). archive.org/details/estimatingtestin00baij
2. Casini, Perron (2018), Structural Breaks in Time Series. arxiv.org/abs/1805.03807
3. Muggeo (2008), segmented. journal.r-project.org/articles/RN-2008-004
4. Muggeo, manual of `segmented`, `seg.control`. cran.r-project.org/package=segmented
5. Priulla, D'Angelo (2024). doi.org/10.1007/s10651-024-00605-x
6. Hansen (2017), Regression Kink. doi.org/10.1080/07350015.2015.1073595
7. Hansen (1999), Threshold effects in panels. users.ssc.wisc.edu/~bhansen/papers/joe_99.pdf
8. MacKinnon, Nielsen, Webb (2022), Cluster-robust inference. econ.queensu.ca, working paper 1456
9. Fokkema and others (2015 working paper of the 2018 article). www2.uibk.ac.at/downloads/c4041030/wpaper/2015-10.pdf
10. Lin, Wei, Ying (2002). doi.org/10.1111/j.0006-341X.2002.00001.x
11. Hidalgo, Lee, Lee, Seo (2022). arxiv.org/abs/2203.00349
12. Romano, Wolf (2005), Stepdown methods. econ-papers.upf.edu/papers/727.pdf
13. Zeileis, Hothorn, Hornik (2008). zeileis.org/papers/Zeileis+Hothorn+Hornik-2008.pdf
14. Zeileis, Hothorn, vignette of `mob`. cran.r-project.org/package=partykit
15. Pesaran, Pick, Timmermann (2024). arxiv.org/abs/2404.11198
16. Quinlan (1992). sci2s.ugr.es/keel/pdf/algorithm/congreso/1992-Quinlan-AI.pdf
17. Gitman and others (2018). arxiv.org/abs/1804.10742
18. Brusco and others (2008). doi.org/10.1080/00273170701836653
19. Sarstedt (2006). epub.ub.uni-muenchen.de/1252
20. Di Mari, Rocci, Gattone (2018). arxiv.org/abs/1804.05185
21. Gelman (2006), Multilevel modeling. Technometrics 48(3)
22. Manual of `glmertree`. cran.r-project.org/package=glmertree

# 05: Where explore's time goes

Research for [ticket 05](../issues/05-profiling.md), on 04's code (`fb93904`, the 0.5 build's
dev with 03 and 04 merged). Probes are on the `research/05-profiling` branch in
`research/05/`; nothing in the Toolbox changed. Explore is the every-model run the Runtime
profile makes (02's mode: every model named, a Target of each type, the models step's
Proposals accepted), on the wide synthetic Study at order scale 0.05 (2,504 Raw orders) and
0.1 (5,010), and one profiled run at 0.2 (9,941).

**How it was measured.** One explore run at each scale with each sitting under cProfile
(`probe_explore.py`), then targeted probes without a profiler that rebuild a finished run's
rows and fits as `segments_and_leads` does and time one piece with a perf_counter pair per call
(`probe_segments.py`, `probe_importance.py`, `probe_knn.py`, `probe_rows.py`,
`probe_reuse.py`). Other heavy work (the maintainer's every-model profile and these probes,
each one thread) shared the machine throughout, so the seconds below are inflated and
noisy; the counts, the ratios between two ways of the same work on the same machine, and the
byte comparisons are the evidence. cProfile adds about 2 times to the steps that make
millions of small calls (the Unit draws), so profiled shares are read only where an
unprofiled probe confirms them. "Default scale" is the full build of 2026-12-19 (50,183
orders, `Prototype/full-build-2026-12-19/performance.md`, git-ignored), the one measurement at
that size; it ran before 04, so its models step fitted twice.

## Summary

At every size measured, **explore's time is mostly Unit-resampled intervals, not models.**
Two families of interval dominate, and neither is a fit or a prediction:

1. **Permutation importance's intervals** (`understanding._importance_of`): for every fit,
   every Predictor and collinear cluster gets an interval of its score drop on 2,000 Unit
   resamples, each resample scoring the original and five shuffled predictions. At 2,504
   orders importance took 766 s for the final fits, 686 s (90%) of it intervals and 78 s
   (10%) predictions. This is the "about 93 of 206 minutes" of the models step at the default
   scale that was none of fits, predictions or the search.
2. **The Segment tables' intervals** (`segments.segment_table_of`): every measure of every
   Segment of every compared model (about 28 per number Target), 20,679 table rows at 2,504
   orders. 766 of `segments_and_leads`' 830 s; its fits are 52 s. Most of it is not even the
   statistics but the draws: 40.5 million one-resample `rng.integers` calls.

The pure speed-ups found (tickets 22 to 26) are worth about 3 times on `segments_and_leads`
and a third of importance's predictions; the larger savings move numbers and go to 06.
The exact rank-one kNN update is exact only with a fallback, and slower than scikit-learn's
own brute force at every size probed: it is not a speed-up here.

## Where explore's time goes at 2,504 orders

From the cProfile run (seconds under the profiler, which inflates the draws), sittings 2.4,
44.8, 900.9 and 4,145.0 s. The models step runs twice (sitting 3 is its first pass, then the
Decision accepts features, which changes every design, so 04's read-back reads nothing back in
the second pass: every list of Predictors gained the accepted features).

| where | seconds (profiled) | inside it |
|---|---|---|
| models, first pass | 891 | importance 453 (intervals 349, predictions 102); search 274; plain and interaction fits 83; validation scores 41 |
| models, second pass | 1,379 | importance 805 (intervals 646, predictions 157); search 327; plain and interaction fits 148; validation scores 48 |
| segments_and_leads | 2,446 | Segment tables 2,300 (of which Unit draws about 1,900); fits again 98; Leads 19; interaction Segments 16 |
| confirmation | 198 | fits again 122; Confirmation scores 33; Segments again 17; coverage 13 |
| the other steps | 45 | `predictors_against_targets` 28 |
| Report and outside steps | about 100 | the Report 87 |

Without a profiler (`probe_segments.py`, `probe_importance.py`): `segments_and_leads` 830 s
(Segment tables 766, fits again 52); importance on the final fits 766 s (intervals 686,
predictions 78).

## Each cost over a minute at the default scale

Shares are of the full build's explore (412.5 minutes; its models step's two passes 131.5
and 205.9 minutes), split by the probes' shares where the full build doesn't split them.
Growth is between 2,504 and 5,010 orders unless said; the stated cost is `rules.json`'s.

### 1. Permutation importance's intervals: the models step's biggest cost

- **Share.** At 2,504 orders 90% of importance and 47% of the models step's second pass
  (profiled). At the default scale, the "93 of 206 minutes" of the second pass that the full
  build couldn't place (45%), and the same share of the 131.5-minute first pass: about
  2 hours of the 412.5 minutes, the single largest cost in explore.
- **What it is.** Per fit: (Predictors + clusters) intervals, each 2,000 resamples, each
  resample scoring 6 statistics (the original score and 5 shuffles) over the Validation
  sample's rows. Work = fits × groups × 6 × 2,000 × rows. At 2,504 orders: 1,247 intervals in
  the first pass, 1,677 in the second.
- **Per Target and model** (final fits, 2,504 orders, unprofiled, seconds of importance):
  order_value 337, late 248, items 103, channel 45, priority 33. The number Targets score a
  resampled median and late a resampled AUC (30 to 41 and 143 to 175 ns per resample-row,
  `auc_variant.py`); channel and priority score a mean log loss, two matrix products per
  batch, and their importance is 5 to 10 times cheaper. Within a Target every model's
  intervals cost about the same (7 to 30 s a fit), since the work doesn't depend on the
  model: a cheap model (ols, 0.2 s of predictions) pays 14 s of intervals.
- **Growth.** Linear in the Validation sample's rows up to `IMPORTANCE_ROWS` (20,000), flat
  above; linear in fits and groups. Intervals 349 → 622 s (1.78×, profiled first pass) for
  2,504 → 5,010; unprofiled 686 → 999 s (1.46×) on the final fits. The stated cost (`rules.json`) counts the predictions only, not the
  intervals, so its seconds per million Operations stand out for every model.
- **Pure speed-ups.** 22 (one-call Unit draws: small here, about 20 ms of 400 a interval at
  562 rows, nothing above about 1,500 Units) and 25 (the AUC in whole numbers, 1.3 to 1.8
  times on the AUC; the importance's AUC reads the AUC alone). Neither changes the work's
  size.
- **Result changes (06).** Fewer resamples for importance's intervals (2,000 → 200 is 10
  times on this cost); one set of draws per fit shared by its groups, so the original's
  resampled score is made once per fit (about a sixth of the statistics, all but one draw);
  importance only for the fits the leaderboard keeps (at 2,504 orders 93 fits had importance
  in the second pass; the leaderboard's 10 slots held fits making 53% of importance's
  seconds at 2,504 orders and 46% at 5,010, its 5 slots 32% and 24%); fewer shuffles; a
  smaller stated sample.

### 2. Permutation importance's predictions, kNN first

- **Share.** At the default scale, predictions in the models step were 62 minutes of the
  second pass (30%): kNN 41.4 minutes over 1,795 calls, the approximate kernel SVM 7.6,
  gradient boosting 7.4, the random forest 4.9. Nearly every call is importance's: a fit's
  1 + 5 × groups calls (161 for order_value's full list). At 2,504 orders predictions are only
  10% of importance (78 s): the Validation sample (562 rows) and kNN's kept rows (about 1,100)
  are small, so the models' predictions are cheap there and grow as rows × kept rows for kNN.
- **Growth.** kNN's prediction is O(n_v · m_k · q) by brute force: quadratic in rows until
  `KNN_ROWS` (20,000) caps m_k, then linear. The baseline shows kNN's predictions growing
  5.1 to 5.7 times per doubling between 5,010 and 9,941 orders against 2 to 3.7 for the other
  models: both n_v and m_k double. At the default scale each importance call is about 10,000
  Validation rows × 20,000 kept rows (1.4 s, 6.4 ns a pair; `knn_pair_costs.py` measures 6.4
  to 7.0 ns a pair for scikit-learn's own brute force at 40 columns).
- **Pure speed-up: 26.** A row predicted alone gives the same bytes as in any batch for
  gradient boosting, the forest, the shallow tree, kNN and naive Bayes (`probe_rows.py`: whole,
  reversed, batches of 37 and rows alone, every fit; not the BLAS-backed linear models, the
  linear and kernel SVMs, LDA or the quantile regressions, whose bytes move with the batch).
  For those, a shuffled row whose donor holds its own values is the baseline row (21.5% of
  rows at 2,504 orders), and over a group's five shuffles the same (row, donor values) comes
  up again: of 4.72 million rows importance predicts, 2.82 million are distinct and changed
  (60%). Predicting each once is 40% fewer prediction rows for exactly the costly models;
  at the default scale about 0.4 × (41 + 7 + 5) ≈ 21 minutes. `probe_reuse.py` built it for
  every row-independent final fit at 2,504 orders: 2.09 million prediction rows became 1.25
  million (60%), the prediction seconds 120 → 56, and every importance table was the same to
  the byte.
- **The rank-one kNN update is not a speed-up** (D24's candidate; §kNN below).
- **Result changes (06).** A smaller `KNN_ROWS` (the cost is linear in it), a smaller
  importance sample for kNN, importance only for the leaderboard's fits.

### 3. The Segment tables: what `segments_and_leads` spends besides fits

- **Share.** The full build's `segments_and_leads` took 62.0 minutes (15% of explore), 5.9 of
  them fits and predictions. The rest is the Segment tables: at 2,504 orders 766 of its 830 s
  unprofiled (92%), and under the profiler 2,300 of 2,446 s, of which the Unit draws are about
  1,900 (40.5 million `_units_drawn` calls) and the statistics the rest. By Target at the
  default scale: order_value 18.0 minutes, priority 17.9, channel 15.3 (one view per class:
  4 and 3 views), items 6.7, late 4.1.
- **What it is.** For each Target and view (each class of a Target of classes), for every
  compared model (all but `quantile_p90`, about 28 for a number Target), for every Segment
  found (naive, tree, scan, clusters; about 130 a table at 2,504 orders): `error_measures_of`
  draws 2,000 Unit resamples and measures 5 statistics. Work = views × models × Segments ×
  2,000 × (Units + rows). The draws are one `rng.integers` and one `bincount` per resample, so
  a Segment of a few Units costs about 20 ms of Python whatever its size.
- **Growth.** The baseline's `segments_and_leads` grew 1.79× then 0.95× (1,163 → 2,081 →
  1,980 s): Segment counts change with the data (the tree's and scan's finds), not only the
  rows. Per Segment row, the cost is flat (the per-resample overhead) until a Segment's Units
  reach about 1,000, then linear in them.
- **Pure speed-ups: 22 and 23.** One call per batch of draws (22): 830 → 251 s (3.3×), every
  result the same to the byte (`probe_segments.py`, all six Targets). Each Segment's draws
  made once for every model (23; they depend only on its Units, rows and the one `SEED`):
  251 → 210 s more, every result the same; order_value's 3,782 interval calls drew 38 distinct
  sets of resamples. At 5,010 orders: 1,071 → 409 → 356 s, every result the same (2.6× and
  3.0×). At the default scale the second matters more, since the one-call draw
  stops helping above about 1,500 Units and the draws themselves are the cost.
- **Result changes (06).** Segment tables for fewer models (the leaderboard's, or the best and
  the runner-up), fewer resamples for a Segment's interval, or the Segment's draws shared with
  the overall row's.

### 4. The fits again in `segments_and_leads` and `confirmation`

- **Share.** 333 s and 339 s at the default scale (11 minutes, 2.7%); 52 s of
  `segments_and_leads` at 2,504 orders (unprofiled).
- **Pure speed-up: 24.** Both steps fit every model again (`_rows_and_fits_again_of`); since
  04 the models step keeps each plain fit under its design and the runner writes every final
  fit with its hash. Reading them back is the same fit.

### 5. The search and the models' own fits

- **Share.** At the default scale, the search 24.3 minutes and the plain fits 26.9 (second
  pass); the kernel SVM's fits alone 24.7 minutes over 65 fits (23 s each, the solver's
  iteration cap: the research's §2). At 2,504 orders the search is 274 and 327 s of the two
  passes (profiled), 190 and 224 of it the halving's candidate fits and scores.
- These are 15 to 18's (S1, S2, S3, S5) and 06's: S1 drops halving's duplicate rungs below
  25,000 Training rows (31% of halving's fits, no number moves only if scores are reused
  exactly), S2 ends the kernel SVM's iteration-cap outliers. Not repeated here.

### 6. `confirmation`

10.6 minutes at the default scale (2.6%): fits again 5.6 minutes (24), Confirmation scores and
Segments again (22, 23 apply to its Segments).

### 7. Explore's time outside its steps

The baseline (`2026-12-19-a559956`, before 03) put 543 to 1,479 s of explore outside its steps,
almost all in its third sitting. That was the models step's first pass, whose Run summary
line the second pass replaced: the third sitting is the first pass (1,449 s at 9,941 orders
against 2,189 for the second). Since 03 every sitting's lines are kept: in the probe's run at
2,504 orders the third sitting (900.9 s) holds the models step's first-pass line (891.2 s),
and the time outside steps is 3 s in the third sitting and 104 s in the fourth, 87 of them the
Report. Nothing is lost there now; 04's profile agrees (below).

## kNN

- **Cost.** At the default scale 41.4 minutes of predictions in the models step over 1,795
  calls (10% of explore), nearly all importance's. Per call 10,000 × 20,000 pairs.
- **The exact rank-one update, probed** (`probe_knn.py`, every kNN fit at 2,504 orders, every
  importance shuffle replayed with the Toolbox's generator and donors). The update computes
  the base distance block once per chunk of query rows and, for each shuffle, adds only the
  changed design columns' terms; the k nearest are then selected by `argpartition`. Two
  findings:
  - **Exact only with a fallback.** Floating-point rounding differs from scikit-learn's own
    (GEMM-based) distances, so a row whose k-th and (k+1)-th distances, or two of its first k
    (a number Target's mean reads their order), lie within the rounding bound is ambiguous.
    Handing those rows back to scikit-learn, every one of 1,000 shuffles over 8 fits gave the
    same bytes. Ambiguous rows: 0 to 5% on Targets with a measured Predictor, 97% on priority
    (site, channel and items only: thousands of exact ties), where nothing is saved.
  - **Not quicker.** Although it does 15 to 25 times fewer pair × column operations, the
    update took 1.3 to 3 times scikit-learn's seconds at every fit. A pair costs scikit-learn
    6.4 ns at 40 columns (`knn_pair_costs.py`), and the update's own passes cost more than
    that before any distance work: about 8.6 ns a pair to update a block in numpy (memory
    bound) and 5 ns a pair to select the k nearest. The distance GEMM is not where
    scikit-learn's time goes; selection and memory traffic are, and the update keeps both.
  - It is dropped as a speed-up. Its exactness with the fallback is recorded for 06.
- **What does help.** 26's reuse by row (kNN is row-independent: 40% fewer rows), and the
  result changes in §2.
- **An aside for 06:** with 15 or fewer design columns scikit-learn's `algorithm="auto"` picks
  a tree, not brute force (`knn_pair_costs.py`: 29.7 ns a pair on 15 random columns, 4.7 times
  brute force's). Priority's design has 19 columns; a fit with fewer would be slower per pair.

### kNN's options for 06, with their trade-offs

kNN's cost is almost all importance: every kNN fit (2 to 3 a Target: full, pruned, searched)
predicts 1 + 5 × groups times, each a brute-force search of all kept rows. At the default
scale that is 41.4 minutes of predictions (10% of explore) plus its fits' share of the
intervals (about 10 minutes; the intervals cost the same for any model). Each option's saving
is on the 41.4 minutes, from the cost model n_v × m_k per call (linear in each, which the
probes' 16 → 36 ms a call bear out below the caps), and what a reader sees change:

| option | kNN's predictions at the default scale | what moves (D07) |
|---|---|---|
| leave it, stated in the Run plan's estimate (08) | 41 min | nothing |
| 26, reuse by row (pure) | about 25 min | nothing: held by the byte check |
| the rank-one update | slower than today | nothing, but no gain: rejected above |
| `KNN_ROWS` 20,000 → 5,000 | about 10 min (6 with 26) | kNN's fit: its scores, leaderboard place, Segments and card; the card states the kept sample |
| a stated importance sample for kNN, 10,000 → 2,000 Validation rows | about 8 min, and its intervals' share 5 times smaller | kNN's importance values and intervals, about 2.2 times wider (√5); the card states the sample |
| 2 shuffles in place of 5, for every model | about 17 min, and every importance's intervals 2.5 times cheaper | every importance value and interval (noisier means of 2); every card |
| importance only for the leaderboard's 10 slots | at 2,504 and 5,010 orders kNN fits were in the 10 slots 7 and 5 times of 9 and 10; little saving for kNN; importance as a whole 53% and 46% of today | cards outside the slots say importance wasn't measured |
| importance only for the leaderboard's 5 slots | kNN kept 6 and 1 times; importance as a whole 32% and 24% | as above, for more cards |

What kNN gives for its cost, on this synthetic Study: at 2,504 orders it was first and
second of late's leaderboard (AUC 0.65, interval 0.60 to 0.71, overlapping the next models')
and third of items'; at 5,010 orders ninth and thirteenth of late's and eleventh of items'.
Its rank moves within overlapping intervals, so on this data it is a contender, not a clear
winner; on real data with local structure it may be. The cheapest option that keeps every
number is 26; the cheapest that keeps kNN's own fit is a stated importance sample for kNN;
the largest saving is a smaller `KNN_ROWS`, which changes the model itself.

## The models step outside fits, predictions and the search

Answered by §1: importance's intervals. In the second pass at 2,504 orders (profiled, 1,379 s):
importance's intervals 646 (47%), the search 327 (24%), importance's predictions 157 (11%),
the plain and interaction fits 148 (11%; the interaction evidence 46 of it), the validation
scores 48 (their own Unit intervals), the rote features 14, the network 2.

## How each grows against its stated cost

The probes at 2,504 and 5,010 orders (unprofiled, the same machine and load; the Validation
sample 562 → 943 rows, 1.68×):

| cost | 2,504 | 5,010 | growth | stated cost, and how it reads |
|---|---|---|---|---|
| importance, final fits | 766 s | 1,128 s | 1.47× | `rules.json` states each model's prediction, O(n_v ...) per call; it doesn't state the intervals (fits × groups × 6 × 2,000 × n_v), 89 to 90% of the work at both sizes, so importance's seconds per million stated Operations are high for every model, highest for the cheap ones |
| importance's intervals | 686 s | 999 s | 1.46× | linear in n_v, as the work says (per resample-row 30 to 41 ns for a median, 143 to 175 for an AUC) |
| importance's predictions | 78 s | 126 s | 1.61× | linear in n_v for most models |
| kNN's importance predictions | 15.5 s | 35.5 s | 2.29× | O(n_v · m_k · q): n_v and m_k both grow below the 20,000 caps; 16 → 36 ms a call |
| `segments_and_leads` as it is | 830 s | 1,071 s | 1.29× | flat per Segment row while a Segment has few Units (the draws' fixed cost); Segment counts move with the data |
| with 22 | 251 s | 409 s | 1.63× | 3.3× → 2.6× quicker than as it is: the fixed cost removed, the draws' own work left |
| with 22 and 23 | 210 s | 356 s | 1.70× | 4.0× → 3.0× |
| fits again in `segments_and_leads` | 52 s | 84 s | 1.62× | the fits' own growth |

Profiled step totals (cProfile, each sitting; 2,504 → 5,010): the models step's second pass
1,379 → 1,457 s, `segments_and_leads` 2,446 → 3,874 s (Segment tables 2,300 → 3,668; Unit
draws' calls 40.5 → 46.6 million), `confirmation` 198 → 553 s (its fits again 122 → 315).
The profiler roughly doubles the draws' seconds, so the unprofiled rows above are the ones to
read.

The third probe run, at 9,941 orders (scale 0.2, profiled), keeps the picture: the models
step's second pass 4,102 s, of it importance 2,719 (66%: intervals 2,294, predictions 437)
and the search 767; `segments_and_leads` 3,769 s, of it the Segment tables 3,497 (54.5
million one-resample draws); the first pass's importance 2,355 s of 4,084. Importance's
intervals in the second pass grew 646 → 700 → 2,294 s (profiled) as the Validation rows
doubled twice, while the Segment tables grew 2,300 → 3,668 → 3,497.

Toward the default scale the shares move: the Segment tables' fixed per-draw cost gives way
to the draws' work (a 10,000-Unit overall row is 20 million draws a model and view), so 23
matters more than 22 there; importance's intervals stay linear in n_v up to 20,000; kNN's
predictions keep growing until both caps bind (m_k at 20,000 Training rows, about 33,000
orders), then grow as n_v alone.

## Reconciled with 04's profile (`runtime-history/2026-12-20-ea4efa2`)

The maintainer's every-model profile on 04's code landed after the probes. It ran on the same
machine while these probes ran, so its seconds are inflated: explore 3,616, 7,159 and
11,122 s against the baseline's 2,420, 3,668 and 5,865 before 04. 04 saves nothing in this
run, since the accepted features change every design and both passes fit in full. Read within
itself:

- **Its step table double-counts.** Since 03 a step's inner lines ("<Target> · <model> fit
  k/n", "every model fitted again 1/1") are in the Run summary beside its piece lines, and the
  report's "Steps within each Workflow" sums them all: `segments_and_leads` shows 4,417 s at
  2,504 orders when its piece lines sum to 2,191, and explore's "other" is negative (−2,640 s).
  Summing piece lines only (the inner lines have a "·" in their piece), explore's steps are:

  | step | 2,504 | 5,010 | 9,941 |
  |---|---|---|---|
  | models (both passes) | 1,150 | 2,642 | 7,250 |
  | segments_and_leads | 2,191 | 3,974 | 3,334 |
  | confirmation | 148 | 334 | 339 |
  | the rest | 36 | 54 | 78 |

  This is for 08, which reads `runtime_growth.py`'s sums for the first run's estimate: the
  estimate and the report should read each step's piece lines, never its inner lines (03's
  `run_summary.latest_piece_lines` already does this for the Run plan's rates).
- **Its shares agree with the probes.** At 2,504 orders `segments_and_leads` is 61% of
  explore's steps and its fits and predictions 75 s of 2,191: the rest is the Segment tables.
  At 9,941 orders the models step is 65%; inside it the search 1,542 s (919 of them the
  approximate kernel SVM's fits, the iteration-cap zone S2 ends), plain fits 296, predictions
  693 (gradient boosting 284, kNN 180, the forest 108, the kernel SVM 90), which leaves about
  4,700 s (65% of the step) outside fits, predictions and the search: importance's and the
  scores' intervals.
- **Growth.** The models step 2.3× then 2.7× per doubling, against its fits' and predictions'
  2 to 2.5: the intervals grow with the Validation rows and the kernel SVM's fits jump at
  9,941 (60 → 919 s, the solver zone). `segments_and_leads` 1.8× then 0.84×: its Segment
  counts move with the data. `confirmation` 2.3× then 1.0×, half of it fits again (24).
- **Time outside steps.** Explore's sittings (1, 37, 616 and 2,962 s at 2,504 orders) now hold
  their steps' lines; the third sitting is the models step's first pass, recorded.

## Pure speed-ups and result changes

| cost | pure speed-up (task ticket, held by the byte check) | result change (for 06) |
|---|---|---|
| importance's intervals | [22](../issues/22-unit-draws-in-one-call.md) (small), [25](../issues/25-resampled-auc-in-whole-numbers.md) | fewer resamples; one draw per fit; importance for the leaderboard's fits only; fewer shuffles; smaller sample |
| importance's predictions | [26](../issues/26-importance-predicts-each-row-once.md) | smaller `KNN_ROWS`; smaller sample for kNN; leaderboard only |
| Segment tables | [22](../issues/22-unit-draws-in-one-call.md), [23](../issues/23-segment-draws-once-for-every-model.md), [25](../issues/25-resampled-auc-in-whole-numbers.md) | tables for the leaderboard's models only; fewer resamples |
| fits again in later steps | [24](../issues/24-later-steps-read-the-kept-fits.md) | - |
| search and fits | 15 to 18 (S1) | S2, S3, S5 (15 to 18) |

## The runtime target for the full build (D18)

For the user to set. The full build's explore, every model named at the default scale
(50,183 orders), took 412.5 minutes before 04; every other Workflow together under 4. 04
reads nothing back when the models Decision accepts features (every design changes), so its
two passes stay. Estimated from the shares above, each saving at the default scale:

| what | explore at the default scale |
|---|---|
| today (the full build) | about 410 min (6.9 h) |
| the pure speed-ups, 22 to 26: Segment tables about 62 → 25 min, importance's predictions about -21, the fits again -11, the AUC about -10 | about 330 min (5.5 h), every number the same |
| and 15 to 18's rules if they pass (S1: a third of halving's fits; S2: the kernel SVM's iteration-cap fits, 24.7 min of fits today) | about 290 min |
| and 06's importance options (importance for the leaderboard's 10 slots: about half; 500 resamples for its intervals: a quarter of the rest) and Segment tables for the leaderboard's 5 models | about 150 min (2.5 h) |

**Proposed target: explore's every-model full build at the default scale in 2.5 hours or
less (150 minutes), the whole build in under 2 hours 45 minutes**, measured by the Runtime
profile's every-model mode and the full build's own timings on an idle machine. It needs
06's choices; with the pure speed-ups and the verified search rules alone the honest
figure is about 5 hours. A growth target goes with it: between the profile's order counts no
explore step's seconds grow faster than its stated cost says (each stated cost counting its
intervals, which `rules.json` doesn't yet), so the target holds as rows grow toward the caps.

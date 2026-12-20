# 15: Verifying the reduction procedure

Research for [15](../issues/15-verifying-the-reduction-procedure.md), on
`research/15-reduction-procedure` from 14's harness (`c6075da`). Nothing in `eda_helper/`
changed. Two scripts were added beside the harness:

- `research/verification/reduction_procedure.py` runs steps 1 to 7 of
  [the report](model-cost-and-search-stopping.md)'s §3 on one sample. It records every
  number the steps read, for each variant of step 4 and with and without step 6, and kNN's
  Validation and Confirmation scores on every space step 7 may compare.
- `research/verification/judge_reduction.py` applies steps 3, 5 and 7. It tunes step 5's
  limits on seeds 0 to 9 and judges on seeds 10 to 19.

The measures are in `research/verification/reduction_measures.jsonl`: 620 samples. That is
scenarios (a) to (d), `e_clear`, a 12-column noise scenario of this ticket's own (`c12`) and
the swiss roll, each at 2,000, 5,000 and 20,000 rows with 20 seeds. It also holds the wide
orders (both Targets, the same row counts and seeds) and four bundled datasets at 20 splits
each. The record (`trials.csv`) holds 946 trials under ticket "15". Every rate below is from
it, with a Wilson 95% interval. The runs were single-threaded and shared the machine with
other heavy work, so seconds are rough. The decisions and scores are not.

## In short

**Verified with changes.** As the report writes it, the procedure misses two of D23's
criteria and refuses kNN on the orders data, where kNN beats the baseline. With four changes
it meets every criterion D23 sets on decisions, on the judging half of the seeds:

| D23 criterion (judging seeds) | The report's procedure | With the changes |
|---|---|---|
| kNN refused on noise, (c) (at least 90%) | 30/30 = 1.00 (0.89 to 1.00) | 30/30 = 1.00 (0.89 to 1.00) |
| Wrongly refused on good data, (a), (b), (d), `e_clear`, swiss roll (at most 10%) | 0/150 = 0.00 (0.00 to 0.02) | 0/150 = 0.00 (0.00 to 0.02) |
| Components within ±1 of the best number, (a), (b), (d) | **60/90 = 0.67 (0.56 to 0.76)**: (d) 0/30 | 90/90 = 1.00 (0.96 to 1.00) |
| kNN on the reduced columns no worse than on all, low-dimensional data, Confirmation | **59/82 = 0.72 (0.61 to 0.81)**: swiss roll 0/22 | 60/60 = 1.00 (0.94 to 1.00) |
| The same, on Validation (D23's wording) | **57/82 = 0.70 (0.59 to 0.78)** | 60/60 = 1.00 (0.94 to 1.00) |
| Thresholds tuned on half the seeds, judged on the other | done: the gaps match (below) | done |
| Intrinsic dimension within ±20% of planted (every seed) | (c) **0/60**; every other 60/60 | the same: an estimator limit |
| *Not D23's:* the refusal agrees with kNN's Validation, real data | **44/100 = 0.44 (0.35 to 0.54)** | 97/100 = 0.97 (0.92 to 0.99) |

The changes:

1. **Step 4 keeps k = ceil(d), capped by the 90% variance count, with no parallel
   analysis.** Parallel analysis over-counts one-hot columns. On (d) it keeps 5 to 13
   components for a planted 3, so the report's max(PA, ceil d) never lands within ±1. kNN
   on those components is worse than on 3: on one 20,000-row seed of (d), Validation is
   0.314 on 12 components against 0.233 on 3. With TwoNN alone, (d) gets 3 every time.
2. **Step 5 refuses on the relative contrast alone, below 1.85**, measured in the space
   kNN would read, on the 5,000-row sample. There is no "d above about 20" refusal. The
   orders data reads d = 17.1 to 20.7, where any limit that separates (b) from (c) falls.
   The tuned 17.6 refuses 56 of the 100 orders and bundled samples. The report's literal 20
   still refuses 5% to 15% of the orders. kNN beats the baseline in 59 of 60 orders samples
   (Validation, paired). The contrast separates every planted case on its own, with no
   overlap at any row count.
3. **Step 3 leaves every design of at most 15 columns as is.** The report's "and d ≥ 0.7 q"
   reduces the swiss roll (q = 3, d = 1.9 to 2.1) to 2 linear components, which can't hold
   a curved sheet. There kNN is worse than on all 3 columns in 22 of 22 seeds. Wine and
   diabetes, both small, show the same: their reduction is worse on Validation, and step 7
   would reject it.
4. **Step 6 (pruning by boosting's importance) is dropped.** On noise it keeps the columns
   that happened to score above 0. That raises the contrast, so with the other changes (c)
   is refused in only 26/30 judging seeds (24/30 on the tuning half). Refusing by both
   limits, as the report has it, its tuned d limit falls to 11.9, which wrongly refuses (b)
   in 4 of 30 seeds. It never helped a criterion, and it was the costliest step (median 11 s
   at 20,000 rows, against about 1 s for steps 2 to 5).

Step 7, keeping the reduction only where kNN's paired Validation interval favours it, stays
as written. Every reduction it kept was no worse on Confirmation: 44/44 = 1.00 (0.92 to
1.00), on (d) and on the orders' `order_value` at 20,000 rows.

## How it was run

On each sample, steps 1 to 4 run on the design kNN reads (`geometry.design`: standardized,
one-hot, fitted on the Training rows). TwoNN, the median relative contrast and parallel
analysis read a seeded sample of at most 5,000 Training rows. The PCA is fitted on every
Training row. The relative contrast is measured again on each reduced space's standardized
scores, as kNN reads them. Step 6's importance is histogram gradient boosting, fitted on one
half of the Training rows and measured on the other, both ways, with three permutations of
each Predictor. Step 7 scores kNN at its defaults on all columns and on each reduced space,
against the baseline, on Validation and Confirmation (`reference.reference_search`, paired
by `Reference.paired`). At 20,000 rows, steps 2 and 4 are measured again on all 12,000
Training rows with no sample.

36 variants were judged. They cross step 3 (as the report writes it, or as is for every
small design), step 4's count (the report's, ceil d, or parallel analysis alone), step 6 on
or off, and step 5 refusing by both limits, by the contrast or by d. Each variant's limits
sit at the geometric middle of the gap between the good scenarios' and the noise scenario's
values, read on the tuning seeds. The changed procedure is the best variant on the tuning
half too. There it meets every criterion but two of 60 reduced-no-worse cases, and agrees
with kNN's Validation on 97 of 100 real samples. The reduced-no-worse criterion on the tuning
half is 58/60 for the changed procedure and 51/79 for the report's.

**The limits held across the halves.** On the tuning seeds, the good data's d is at most
11.86 and the noise's at least 26.00. The good data's contrast is at least 2.44 (always
(b)) and the noise's at most 1.40. On the judging seeds the same four values are 11.95,
26.02, 2.46 and 1.38. The contrast limit is sqrt(2.44 × 1.40) = **1.85**. The changed
procedure needs no d limit. The report's d limit would be 17.6.

## Each criterion

**Intrinsic dimension (TwoNN, every seed, ±20%).** (a) 60/60, (b) 60/60, (d) 60/60, swiss
roll 60/60, `c12` 60/60. (c) **0/60 = 0.00 (0.00 to 0.06)**: it reads 26.0 to 29.7 for a
planted 40, 14's known bias in high dimension. The criterion is missed on (c). Under the
changed procedure no decision compares d with a limit. In (c), d only sets which space's
contrast is read (k = 27 to 30 components), and that space's contrast is 1.13 to 1.40, well
under 1.85. A truer d would give more components and a lower contrast still.

**Refusal.** Noise (c): 30/30 refused. Good data: 0/150 refused. The contrast in the space
read, at 2,000 / 5,000 / 20,000 rows:

| Scenario | d | Space read | Relative contrast |
|---|---|---|---|
| (a) | 3.06 to 3.54 | 3 components | 22.7 to 45.6 |
| (b) | 10.5 to 12.0 | as is, 12 | 2.44 to 3.37 |
| (c) | 26.0 to 29.7 | 27 to 30 components | 1.13 to 1.40 |
| (d) | 2.44 to 2.98 | 3 components | 24.0 to 48.4 |
| `e_clear` | 3.81 to 4.28 | as is, 4 | 11.5 to 22.0 |
| swiss roll | 1.86 to 2.10 | as is, 3 | 39.5 to 96.0 |
| `c12` | 10.4 to 11.8 | as is, 12 | 2.45 to 3.36 |

**What geometry can't see.** `c12` is 12 noise columns and an unrelated Target. Its
geometry is (b)'s, so no rule of distances refuses it: 0/30. Whether the Target relates to
the columns is the baseline comparison's question, not this procedure's. The same holds for
diabetes, where kNN fails to beat the baseline in 2 of 10 judging splits.

**Components.** With the changes: (a) always 3, (d) always 3 (TwoNN 2.44 to 2.98, ceiling
3), and (b) as is at 12. That is 90/90 within ±1 of the planted number. Against each
sample's Validation optimum from 14's components check, it is 87/90 = 0.97 (0.91 to 0.99).
The misses are (b) at 2,000 rows, where kNN's optimum is 10 components (14's finding). As
the report writes it, (d) gets 11 to 13 at 20,000 rows and 5 at 2,000.

**Reduced no worse.** On (a), kNN on 3 components ties all 40 columns (30/30 no worse, 0/30
better). On (d) it is better in 30/30, on Confirmation and on Validation: the 3 components
leave out the noise category's 9 one-hot columns and the columns' own noise. The swiss roll is no longer
reduced.

## The orders and bundled data

kNN's Validation agreement is whether the refusal matches kNN beating the baseline by a
paired Validation interval (judging splits):

| Data | Rows | q | d | Contrast read | Decision | Step 7 kept the reduction | kNN beats the baseline | Agrees |
|---|---|---|---|---|---|---|---|---|
| orders `order_value` | 2,000 | 60 to 63 | 18.0 to 20.7 | 2.09 to 7.26 | 20 components | 1 of 20 | 19 of 20 | 0.95 |
| | 5,000 | 75 to 79 | 18.2 to 20.5 | 2.81 to 6.38 | 20 components | 6 of 20 | 20 of 20 | 1.00 |
| | 20,000 | 128 to 134 | 17.1 to 18.4 | 3.13 to 7.22 | 18 components | 20 of 20 | 20 of 20 | 1.00 |
| orders `late` | 2,000 to 20,000 | 60 to 134 | 17.1 to 20.7 | 2.09 to 7.22 | 18 to 21 components | 0 of 60 | 59 of 60 | 0.95 to 1.00 |
| digits | 1,797 | 64 | 7.9 to 8.9 | 19.9 to 36.8 | 8 to 9 components | 0 of 20 | 20 of 20 | 1.00 |
| breast cancer | 569 | 30 | 8.1 to 10.0 | 6.5 to 11.0 | 7 components | 0 of 20 | 20 of 20 | 1.00 |
| wine | 178 | 13 | 5.8 to 8.3 | 2.80 to 3.29 | as is | - | 20 of 20 | 1.00 |
| diabetes | 442 | 10 | 6.3 to 7.8 | 3.77 to 4.65 | as is | - | 16 of 20 | 0.80 |

(Each row covers every split. The agreement rates in the summary table are the judging
splits': 97/100.)

The procedure never refuses kNN on real data, and kNN beats the baseline in 95 of 100
judging samples. Step 7 does its job. On `order_value` the 18 to 20 components win on
Validation more often as the rows grow (median Validation gain 0.13, 3.4 and 15.3 in the
Target's units). Every kept reduction held on Confirmation. On `late`, digits and breast
cancer the components are slightly worse, and step 7 keeps all the columns. 14's question
was why kNN trails gradient boosting on the orders (79.5 against 24.7). Not because its
space is meaningless: its contrast is 2 to 7, and it beats the baseline. More likely, a d of about 18 is
too many dimensions for 25 neighbours to average well, which no rule of the procedure
judges.

## Does a 5,000-row sample hold at 20,000 rows?

Yes, for every decision that matters. Steps 2 to 5 on the 5,000-row sample give the same
refusal, the same reduce-or-not and k within ±1 as on all 12,000 Training rows in **89/90 =
0.99 (0.94 to 1.00)** of the judging samples. The one miss is (c), at k = 29 against 31,
both refused. k is exactly equal in 68/90. TwoNN's ceiling moves k by one where d sits by a
whole number: (d) reads 2.9 on the sample and 3.0 on every row. The contrast grows with the
rows, so the limit belongs to the sample size it was tuned at. On every row, (c) reads 1.41
to 1.49 and (b) 3.54 to 3.72. That still separates, but on the far side of the limit's
middle. The procedure has to read it at s = min(n_Training, 5,000), as the report says.

## Cost

Steps 2 to 5 (TwoNN, the contrast, the PCA and the contrast again; median seconds, shared
machine):

| Rows | Planted (q 3 to 40) | Orders (q 60 to 134) | On every Training row, 20,000 |
|---|---|---|---|
| 2,000 | 0.11 | 0.18 | - |
| 5,000 | 0.40 | 1.1 | - |
| 20,000 | 1.2 | 5.9 | 4.4 (planted), 15 (orders) |

These are upper bounds: the measuring script also scores the contrast in up to three
reduced spaces, where the procedure needs one. TwoNN itself takes 0.3 to 0.6 seconds at
20,000 rows. The sample holds the estimators' cost flat above 8,300 rows. What still grows
is the PCA on every Training row and q. Step 7 costs one more kNN fit and its Validation
predictions per Target, where it reduces (a median 3.5 seconds per kNN fit at 20,000 planted
rows, 3 to 4 on the orders). A refusal saves kNN's fit if it is skipped. Step 6 would have
cost 11 seconds at 20,000 rows (median), more than everything else together.

## Limits

- Every planted scenario's Target is a number. Yes/no and classes are judged only by the
  orders' `late` and the bundled sets, where nothing is planted.
- The variants were chosen on the tuning half, but the real data guided the choice between
  refusing by d or by the contrast (both meet D23 on planted data). Its agreement is
  reported on both halves, 97/100 each.
- The kernel SVM (step 8, the reduced space for its `gamma`) was not tested. The shipping
  ticket covers kNN only.
- (b)'s contrast, 2.44 at 2,000 rows, is the nearest good case to the limit (1.85). A
  meaningful space of about 15 to 20 truly independent relevant directions would read near
  2 and may be refused. The orders, at d about 18, read 2.09 at worst.

## The ticket that ships it

[30](../issues/30-knn-reduced-or-refused-by-its-geometry.md): a result change (D07) with its
`CHANGES.md` line. What a refusal does (skip kNN, or fit it as a comparison only) is the
user's to decide before it is built.

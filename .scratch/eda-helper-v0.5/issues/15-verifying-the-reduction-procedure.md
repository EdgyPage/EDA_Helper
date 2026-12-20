# 15: Verifying the reduction procedure for kNN and the kernel SVM

Type: research
Status: resolved
Blocked by: 14

## The question

Does [the report](../research/model-cost-and-search-stopping.md)'s §3 decision procedure (intrinsic dimension, distance contrast, PCA by
parallel analysis and the 90% variance rule, refuse kNN when contrast stays low, keep a
reduction only if Validation agrees) choose right on data whose answer is known?

- Run steps 1 to 7 of the procedure on every scenario of 14, every row count and seed.
- Tune step 5's thresholds (the distance contrast below which kNN is refused, the intrinsic
  dimension above which it is) on half the seeds and judge on the other half.
- On the orders data and the bundled datasets: what it decides, and whether kNN's Validation
  score agrees.
- Its cost at each row count; whether a 5,000-row sample holds its decisions at 20k.

## Files

Research: no Toolbox file changes. Scripts on `research/15-reduction-procedure`, from 14's
branch; findings in `.scratch/eda-helper-v0.5/research/15-reduction-procedure.md` and this
ticket's Answer come to dev.

## Done when

Each of [D23](../decisions.md#d23---pass-criteria)'s criteria for the reduction procedure is met or
missed, with its rate and interval. The Answer says verified, verified with changes (which),
or rejected, and for a verified procedure writes the task ticket that would ship it, a result
change ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)) with its `CHANGES.md` line.

## Answer

**Verified with changes.** [The findings](../research/15-reduction-procedure.md) were
measured on `research/15-reduction-procedure` from 14's harness. There are 620 samples: (a)
to (d), `e_clear`, a 12-column noise scenario and the swiss roll at 2k, 5k and 20k rows with
20 seeds, plus the orders and four bundled sets. The record holds 946 trials under "15".
Limits were tuned on seeds 0 to 9 and judged on 10 to 19. Every rate is a Wilson 95%
interval.

As the report writes it, the procedure misses two of D23's criteria. Components within ±1
is 60/90 = 0.67 (0.56 to 0.76): parallel analysis keeps 5 to 13 for (d)'s 3. Reduced no
worse is 59/82 = 0.72 (0.61 to 0.81): the swiss roll is cut to 2 linear components. Its
"d > ~20" refusal (tuned: 17.6) refuses the orders, where kNN beats the baseline: it agrees
with kNN's Validation in 44/100 real samples. With four changes, every criterion on
decisions is met:

1. Step 4: k = ceil(TwoNN d), capped by the 90% variance count. No parallel analysis.
2. Step 5: refuse on the relative contrast of the space kNN reads alone, below **1.85**
   (tuned: the good data's least, 2.44, and the noise's most, 1.40, on both halves), on the
   5,000-row sample. No d limit.
3. Step 3: every design of at most 15 columns as is.
4. Step 6 dropped: pruning noise raises its contrast (noise refused 26/30), and it costs the
   most.

Step 7 stays: every reduction it kept was no worse on Confirmation, 44/44.

| D23 criterion, judging seeds | Rate |
|---|---|
| Noise (c) refused, at least 90% | **met**, 30/30 = 1.00 (0.89 to 1.00) |
| Good data wrongly refused, at most 10% | **met**, 0/150 = 0.00 (0.00 to 0.02) |
| Components within ±1, (a), (b), (d) | **met**, 90/90 = 1.00 (0.96 to 1.00) |
| Reduced no worse, Confirmation (Validation) | **met**, 60/60 = 1.00 (0.94 to 1.00), (60/60) |
| Tuned on half, judged on half | **met** |
| TwoNN within ±20% | **missed on (c)**, 0/60 (reads 26 to 30 for 40); met on (a), (b), (d), swiss roll, `c12`, each 60/60. No decision reads d against a limit now. |

On the orders and bundled data the procedure never refuses. The refusal agrees with kNN's
Validation in 97/100 = 0.97 (0.92 to 0.99). The 3 misses are diabetes and one `order_value`
split, where kNN fails to beat the baseline. That is the Target's relation to the columns,
which geometry can't see; neither can it refuse 12 noise columns (0/30). On `order_value` at
20k, step 7 keeps 18 components in 20 of 20 splits, gaining a median 15 in the Target's
units. A 5,000-row sample holds the decisions at 20k: 89/90 = 0.99 (0.94 to 1.00), the
miss being k 29 against 31 on (c), both refused. Steps 2 to 5 cost about 1 second at 20k
planted rows and 6 seconds on the orders' 130 columns (upper bounds, shared machine), plus
one kNN fit where it reduces.

The task ticket that ships it is
[30](30-knn-reduced-or-refused-by-its-geometry.md): a result change (D07) with its
`CHANGES.md` line, for kNN only (step 8, the kernel SVM, was not tested). Before it is
built, the user decides what a refusal does: skip kNN, or fit it as a comparison only.

## Comments

- From 14: use TwoNN for the intrinsic dimension (Levina-Bickel misreads scenario (d) above
  2k rows and (b) at 2k). Both read high dimensions low (scenario (c), 40, reads 22-30), still
  above the refuse-near-20 line. Parallel analysis over-counts on one-hot columns ((d): 5-13
  for 3) and returns 0 on (b), which must read as "don't reduce".

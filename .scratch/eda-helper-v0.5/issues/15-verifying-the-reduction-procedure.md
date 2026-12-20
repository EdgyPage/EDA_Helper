# 15: Verifying the reduction procedure for kNN and the kernel SVM

Type: research
Status: open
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

## Comments

- From 14: use TwoNN for the intrinsic dimension (Levina-Bickel misreads scenario (d) above
  2k rows and (b) at 2k). Both read high dimensions low (scenario (c), 40, reads 22-30), still
  above the refuse-near-20 line. Parallel analysis over-counts on one-hot columns ((d): 5-13
  for 3) and returns 0 on (b), which must read as "don't reduce".

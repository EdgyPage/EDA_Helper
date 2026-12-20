# 17: Verifying S2, models that stop themselves

Type: research
Status: resolved
Blocked by: 14
Findings: `research/17-models-stop-themselves`, [17-models-stop-themselves.md](../research/17-models-stop-themselves.md)

## The question

[The report](../research/model-cost-and-search-stopping.md)'s §2 and §5, S2: the kernel SVM's 20x jump in the baseline is liblinear
reaching its 1,000-iteration cap when a fold's rows are near the number of kernel columns,
which the search draws from 100 to 1,000. Does capping the kernel columns at about the fold's
rows ÷ 4 end it, and does gradient boosting's own early stopping (`early_stopping=True`,
`n_iter_no_change=10`) replace the search's draw of its iterations?

- Confirm the SVM's cause: log `n_iter_` against rows ÷ components over the search's
  space, at the requirements' minimum scikit-learn and the newest.
- The cap: its picks and Confirmation scores against the reference search, its fits and
  seconds; the memory of the largest setting (200k rows × 1,000 columns, past the budget in the
  report).
- Gradient boosting's early stopping: its picks and scores against the reference, its seconds,
  and the 10% of rows it holds out.
- Cost on each side of the caps (D22), at most one 250k single-model timing per model.

## Files

Research: no Toolbox file changes. Scripts on `research/17-models-stop-themselves`, from
14's branch; findings in `.scratch/eda-helper-v0.5/research/17-models-stop-themselves.md`
and this ticket's Answer come to dev.

## Done when

D23's S2 criterion is met or missed for each of the two, with the SVM's cause confirmed or
not. Each verified one writes its task ticket, a result change (D07).

## Answer

The SVM's cause is confirmed, with a correction. Its cap meets S2 and becomes ticket
[35](35-kernel-columns-capped-by-the-fold-rows.md). Gradient boosting's early stopping
misses S2. [The findings](../research/17-models-stop-themselves.md) were measured on
`research/17-models-stop-themselves` from 14's harness (`c6075da`), with `research/17/`'s
scripts. The 351 trials are in the harness's record under ticket "17". Seconds were taken
under heavy load from other research processes; iterations, fits and memory are exact.

- **The cause.** For a Target of classes, liblinear's iterations follow a fold's rows over the
  kernel columns. Across the Toolbox's 7,575 fits over the search's space: below 1, every fit
  reaches the 1,000 cap. From 1 to 2, a third do (median 762). From 4 to 6 the median is 182,
  and above 10 it is about 20. The probe's iterations are the same at scikit-learn 1.5.2 (the
  minimum) and 1.9.1 (the newest, run outside the venv; nothing installed), 305 of 305 fits.
  The correction: the cap marks only the zone's edge. Most of the cost is hundreds of
  uncapped iterations at ratios 2 to 6, and more columns take more iterations at any ratio.
  A number Target's LinearSVR reaches the cap at every ratio and shows no jump.
- **The cap (columns at most a fold's rows ÷ 4): met.** Its pick is within one Confirmation
  SE of the reference's in **50 of 50** samples where it changed a candidate (0.93 to 1.00):
  (a) as yes/no at 2,000 and 5,000 rows (20 seeds each), and as four classes at 2,000 (10
  seeds). It picks the same candidate in 48. It makes a fifth to a half of the effective fits
  and 23% to 77% of the iterations, and no fit reaches the cap (the reference: 588). It runs
  2.1 to 10.5 times faster. As the search counts fits, the count is the same 25 a sample,
  since capped candidates differ only in a `rows` setting that can't bind. So 35 narrows the
  draw instead.
- **Gradient boosting's early stopping (`iterations` 1,000, `early_stopping=True`,
  `n_iter_no_change=10`): missed.** Its pick is within one SE in **255 of 300** (0.85, 0.81
  to 0.89). On (b) it is within in only 6 and 7 of 20 at 2,000 and 5,000 rows: its 10%
  hold-out (120 rows at 2,000) stops at a median of 417 trees where the reference's pick
  grows 754. It saves no fits (13 a sample), and it grows about twice the trees at 20,000
  rows, where today's "auto" already stops. No ticket.
- **Cost across the caps.** At 3,000 Training rows, a fit at 1,000 columns took 203 s and 824
  iterations. Capped at 500, it took 40 s and 347. Past the 50,000-row cap, the default fit
  reads 50,000 rows and takes 18 to 24 iterations. Gradient boosting at the defaults took 6.3
  s and 100 trees at 6,000 Training rows, 5.0 s and 81 trees at 15,000 ("auto" on), and 6.9 s
  and 100 trees at 60,000, against the rule's 3.1, 3.5 and 10.8 s. The rule's one 250k
  timing: 150,000 Training rows, 267 trees, 22.5 s.
- **The largest SVM setting's memory.** 200,000 rows read at 1,000 columns peaked at **5.4
  GB** of working set (3.1 GB traced in Python) and took 4,941 s. That is past the 2 GB peak,
  and no S2 cap reaches it. A bound on the drawn `rows` × `components` is the maintainer's
  to place (noted in 35's Comments).

For the user, not S2's: the number Target's kernel SVM never converges (LinearSVR at
`epsilon=0`), and settling it would be a result change.

## Comments

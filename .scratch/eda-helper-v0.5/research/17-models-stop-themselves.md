# 17: Models that stop themselves (S2)

Research for [17](../issues/17-verifying-models-that-stop-themselves.md), on
`research/17-models-stop-themselves` from 14's harness (`c6075da`). The scripts are
`research/17/` on that branch: `probe.py` (liblinear's iterations, standalone), `common.py`
(the two rules and the fit recorders), `rules.py` (each rule against the reference search),
`cost.py` (single-model timings) and `summary.py` (the rates below). Nothing in `eda_helper/`
changed: the rules act through `suite_models`' own names, swapped for the length of a check.
The 351 trials are in the harness's record, `research/verification/trials.csv`, under ticket
"17". Every liblinear fit the SVM check made is in `research/17/svm_fits.csv`. The probe's
tables are `probe_1.5.2.csv` and `probe_1.9.1.csv`, and the timings are in `costs.csv`.

**Seconds are under load.** About fourteen other single-threaded research processes shared
the machine throughout, and each process got about a quarter of a core. Read iterations, fits
and memory first. Compare seconds only side by side within one check.

**Versions.** The requirements' minimum, scikit-learn 1.5.2, is the dev venv's. Every rule
check ran there. The newest, 1.9.1, can't be installed in the venv offline. It is already on
this machine under another Python (3.11, outside the venv). `probe.py` needs only numpy and
scikit-learn, so it ran there on the same data. Nothing was installed.

## In short

- **The SVM's cause: confirmed, with a correction.** For a Target of classes, liblinear's
  iterations are set by a fold's rows over the kernel columns. They are the same, fit for
  fit, at 1.5.2 and 1.9.1. Below a ratio of 1 every fit reaches the 1,000-iteration cap.
  Between 1 and 2, a third of the Toolbox's fits reach it, with a median of 762 iterations.
  Above 10, the median is about 20. But the cap is the edge of the zone, not the whole cost:
  at ratios 2 to 6, fits run hundreds of iterations without reaching it. On this
  low-dimensional data, iterations also rise with the columns at a fixed ratio: at a ratio
  of 8, 100 columns take 15 iterations and 1,000 columns take 412. A number Target is
  another matter. Its LinearSVR reaches the cap in every fit at every ratio, at both
  versions.
- **The kernel SVM's cap (components at most a fold's rows ÷ 4): S2 met.** Its pick is within
  one Confirmation SE of the reference's in **50 of 50** samples where it changed a candidate
  (interval 0.93 to 1.00). It picks the same candidate in 48 of 50. It makes a fifth to a half
  of the effective fits, a quarter to three quarters of the iterations, and no fit reaches the
  cap. It runs 2.1 to 10.5 times faster. Task ticket 35.
- **Gradient boosting's early stopping: S2 missed.** Its pick is within one SE in **255 of
  300** samples (0.85, interval 0.81 to 0.89). On (b) at 2,000 and 5,000 rows it is within in
  only 6 and 7 of 20. Stopping on a 10% hold-out stops too soon where many weak terms each
  need trees. It saves no fits: the same 13 a sample. It grows more trees at 20,000 rows
  (about twice as many on (a), (b) and (d)), because today's "auto" already stops there at a
  lower cap. It saves work only on pure noise. No ticket.
- **The largest kernel SVM setting is past the budget at any cap.** 200,000 rows read at
  1,000 columns peaked at **5.4 GB** of working set (3.1 GB traced in Python, the rest
  liblinear's own copy). It took 4,941 s under load and 44 to 62 iterations. The cap doesn't
  reach it: a fold's 133,333 rows ÷ 4 is far above 1,000.

## The kernel SVM's cause

The search draws `components` from 100 to 1,000 (and `rows` from 10,000 to 200,000, which
doesn't bind below 20,000 rows). For a Target of classes, the Toolbox fits
`CalibratedClassifierCV(LinearSVC(C=1), cv=3)` on the scaled kernel columns. That is three
liblinear fits on two thirds of the rows read, one-vs-rest within each.

**The probe** (`probe.py`) makes scenario (a)'s design and kernel columns as
`_kernel_columns_fitted_on` does. It fits LinearSVC (yes/no, and four classes at the world's
quartiles) and LinearSVR (the number) over Training rows 1,200, 3,000, 6,000 and 12,000 (four
classes to 3,000) by 100 to 1,000 columns, with 2 seeds. **All 305 fits the two versions share
have the same `n_iter_`.** LinearSVC's iterations by a fold's rows over its columns, from the
probe at both versions and from the Toolbox's own fits across the search's 25 drawn settings:

| rows ÷ columns | probe: median, share at cap | Toolbox, 1.5.2 (7,575 fits): median, 90th percentile, share at cap |
|---|---|---|
| under 1 (the dual) | 1,000, 100% | 1,000, 1,000, 100% |
| 1 to 2 | 1,000, 63% | 762, 1,000, 33% |
| 2 to 3 | 606, 25% | 518, 791, 1.7% |
| 3 to 4 | 559, 0% | 247, 489, 0.2% |
| 4 to 6 | 330, 6% | 182, 425, 0% |
| 6 to 10 | 166, 0% | 70, 204, 0% |
| 10 to 20 | 106, 0% | 22, 102, 0% |
| 20 and more | 17, 0% | 18, 54, 0% |

At a fixed ratio, more columns take more iterations. With yes/no at a ratio of 8, 1,200 rows
by 100 columns take 15 iterations and 12,000 by 1,000 take 412. With 1,000 columns, the median
falls only from 1,000 to 760, 744 and 412 as the rows go from 1,200 to 12,000. Scenario (a)'s
kernel columns are nearly collinear, since its rows lie on a 3-dimensional sheet. The report's
probe, on 40 independent columns, settled in 7 iterations at a ratio of 4. A fit costs
iterations × rows × columns. With yes/no at 3,000 Training rows, a fit at 1,000 columns took
97 s in the probe and one at 300 took 4 s.

**A number Target is not in the zone.** LinearSVR (`epsilon=0`, so liblinear's dual) reaches
1,000 iterations in every fit, at every ratio from 1.2 to 120, at both versions. Its cost is a
steady 1,000 iterations, linear in rows × columns: 3 s at 1,200 × 1,000 and 44 s at 12,000 ×
1,000. It never converges, so its fits are under-solved, but it shows no jump. The baseline's
jumps were Targets of classes: `channel` at 166 s and `priority` at 109 s
(`runtime-history/2026-12-19-a559956.md`).

**Verdict: confirmed, with a correction.** The cost is liblinear's iterations, which rows ÷
columns governs. The cap marks the zone's edge (a ratio under 2). The cost below a ratio of
about 6 is hundreds of uncapped iterations, and more columns cost more at any ratio.

## The cap: components at most a fold's rows ÷ 4

The rule (`common.capped`): each candidate's `components` is at most `max(100, fold_rows //
4)`. A fold's rows are two thirds of the rows the fit reads. At 2,000 rows (1,200 Training,
folds of 800) the cap is 200. At 5,000 rows it is 500. At 20,000 it is 2,000, so it changes
nothing. The space is the halving's plan for the kernel SVM alone, 25 candidates and the same
at every seed. The reference fits each as drawn; the rule fits each with its cap. Each picks
the smallest Validation loss. The pick is judged on Confirmation against the reference's
winner.

| Scenario, rows | within one SE | same pick | effective fits, rule / reference | iterations | fits at cap | seconds (under load) |
|---|---|---|---|---|---|---|
| (a) yes/no, 2,000 (20 seeds) | **20/20** (0.84-1.00) | 19/20 | 100 / 475 | 160,429 / 690,941 | 0 / 221 | 643 / 4,165 |
| (a) four classes, 2,000 (10 seeds) | **10/10** (0.72-1.00) | 10/10 | 50 / 240 | 186,947 / 511,139 | 0 / 355 | 1,152 / 12,064 |
| (a) yes/no, 5,000 (20 seeds) | **20/20** (0.84-1.00) | 19/20 | 240 / 480 | 374,292 / 487,903 | 0 / 12 | 13,340 / 27,587 |
| (a) yes/no, 20,000 (1 seed) | unchanged by construction | 1/1 | 24 / 24 | 9,483 / 9,483 | 0 / 0 | 5,052 / 5,052 |

Pooled where the rule changed a candidate: **50 of 50 within one SE, interval 0.93 to 1.00**.
D23's S2 criterion is met.

- **Fits.** As the search counts fits, the rule makes as many (25 a sample). Capped candidates
  differ only in a `rows` setting that can't bind below its 10,000 floor, so they fit the
  same thing. Read as what they do, the rule makes a fifth (2,000 rows) to a half (5,000) of
  the reference's distinct fits. The task has to keep capped candidates from repeating a fit:
  either cap the draw's range from the data, or read a candidate's effective settings.
- **At 5,000 rows**, only 12 of the reference's 1,500 fits reach the cap, yet the rule halves
  the seconds. It cuts the hundreds of uncapped iterations a fit takes at a ratio of 2 to 4.
- **Four classes** cost the most. Each fold makes four one-vs-rest problems, and 355 of the
  reference's 750 fits reached the cap.
- **Default settings bind too.** The default 300 columns is above the 200 cap at 2,000 rows.

Single fits (D22, `cost.py`, yes/no, under load):

| Fit | columns | seconds | iterations (3 folds) | traced peak |
|---|---|---|---|---|
| 3,000 Training rows, in the zone | 1,000 | 202.7 | 824, 550, 802 | 56 MB |
| the same, capped | 500 | 39.5 | 347, 266, 252 | 25 MB |
| 30,000 Training rows (reads 30,000) | 300 | 120.2 | 45, 28, 23 | 142 MB |
| 60,000 Training rows (reads its 50,000 cap) | 300 | 156.7 | 24, 18, 20 | 235 MB |
| 200,000 rows read of a 250,000-row sample, the range's top | 1,000 | 4,941 | 62, 44, 53 | 3,079 MB traced; **5,393 MB** process peak |

The rows cap holds: past 50,000 Training rows the fit reads 50,000, and its iterations fall
with the rows. The range's top is the memory problem the report predicted, and larger. The
1.6 GB of kernel columns becomes 3.1 GB traced (the columns, their scaled copy and the folds'
working copies) plus liblinear's own sparse copy, which tracemalloc can't see. That is 2.7
times the work computer's 2 GB peak. The cap leaves it unchanged. Only a memory bound on the
drawn `rows` × `components` removes it. That is not S2's to do, and is the maintainer's to
place (see 07's budget work).

## Gradient boosting's early stopping

The rule (`common.stopping_space` and `common.early_stopping`): every candidate's
`iterations` is the range's top, 1,000. Each fit runs with `early_stopping=True` and
`n_iter_no_change=10`, on scikit-learn's 10% hold-out with loss scoring. The space is the
halving's plan for gradient boosting alone (13 candidates). Scenarios (a) to (d) are numbers
on the absolute error; (a) as yes/no is the classifier.

| Scenario | within one SE, 2,000 / 5,000 / 20,000 rows (20 seeds each) | trees grown, rule / reference, 2,000 → 20,000 |
|---|---|---|
| (a) | 17, 19, 19 | 51,985 / 76,780 → 106,817 / 52,673 |
| (a) yes/no | 20, 20, 20 | 43,064 / 76,240 → 38,885 / 31,595 |
| (b) | **6, 7**, 19 | 102,341 / 76,780 → 148,660 / 62,487 |
| (c) | 19, 20, 20 | 4,296 / 76,780 → 3,448 / 3,448 |
| (d) | 17, **13**, 19 | 49,669 / 76,780 → 112,134 / 55,427 |

Pooled: **255 of 300, 0.85 (0.81 to 0.89)**. D23's S2 criterion is missed.

- **Why it misses.** At 2,000 rows the rule fits its trees on 1,084 of the 1,204 Training rows
  and judges the stop on the other 120. On (b), where twelve weak terms each need trees, that
  stop comes too early. The rule's pick grows a median of 417 trees where the reference's
  pick grows 754, and it loses a median of 1.6 Confirmation SEs (at most 4.2). On (d) at 5,000
  rows it loses 0.4 SEs (at most 2.1). Above 10,000 Training rows the two converge (19 or 20
  of 20), since today's `early_stopping="auto"` already holds out the same 10%.
- **It saves no fits.** The plan's 13 candidates differ in leaves, learning rate and least
  rows a leaf as well, so none collapses when `iterations` goes. 260 fits a scenario and row
  count on each side.
- **It saves trees only on noise and small data.** On (c) it grows 4,296 trees against 76,780.
  At 20,000 rows it grows more than today on every planted signal: today's fits stop at their
  drawn `iterations` (as low as 37) or at the stop, whichever comes first, and the rule's run
  to 1,000.
- **Its seconds.** Summed over 20 seeds, it is faster at 2,000 rows (for example 226 s against
  290 s on (a)) and slower at 20,000 (2,373 against 1,737 on (a), 1,993 against 1,210 on (b)).
- **Single fits** (D22, at the defaults, on (a), under load):

  | Training rows | today | the rule |
  |---|---|---|
  | 6,000 (below the 10,000 switch) | 100 trees, 6.3 s | 97 trees, 3.1 s |
  | 15,000 (above it: "auto" stops too) | 81 trees, 5.0 s | 81 trees, 3.5 s |
  | 60,000 | 100 trees (its cap), 6.9 s | 152 trees, 10.8 s |
  | 150,000 of a 250,000-row sample | not run (one 250k timing a model) | 267 trees, 22.5 s, 116 MB traced |

**Verdict: missed.** Early stopping doesn't replace the search's draw of `iterations`. The
search's own Validation choice among drawn `iterations` picks better below 10,000 Training
rows than a 10% inner hold-out does, and above that the two already agree. No task ticket.

## What the user or maintainer may want, not S2's

- **Log `n_iter_`.** The kernel SVM's fit doesn't record its iterations, so the Runtime
  profile can't show this zone. The cap's ticket records them on the fit.
- **The number path never converges.** LinearSVR at `epsilon=0` runs to 1,000 iterations in
  every fit. The Toolbox already reports scikit-learn's ConvergenceWarning. Whether to settle
  it (another loss, or a scaled Target) would be a result change: the user's to decide.
- **The kernel SVM's memory at the range's top**, above: a bound on `rows` × `components` by
  the memory budget.

## Limits

- Every scenario is (a)'s world, its Target a number, cut at the world's median (yes/no) or
  quartiles (four classes). Its kernel columns are unusually collinear, which makes the
  iterations high at every ratio. On wider, higher-dimensional data the zone is narrower.
- Four classes ran 10 seeds at 2,000 rows only. Each reference took about 20 minutes a seed
  under load. 20,000 rows ran one seed, where the cap changes nothing.
- The cap was verified as a clamp on each candidate's `components`. Ticket 35 narrows the
  search's draw to the same range, so its candidates stay distinct. Its tests rerun this
  check against that draw.

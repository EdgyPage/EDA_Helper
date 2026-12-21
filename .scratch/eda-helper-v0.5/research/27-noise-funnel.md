# 27: Verifying the noise funnel

Research for [27](../issues/27-verifying-the-noise-funnel.md), on `research/27-noise-funnel`
from dev 9f6c67c, with 14's harness and 15's scripts (`research/verification/`) and this
ticket's own (`research/27/`). Nothing in `eda_helper/`, `tests/`, `tools/` or `docs/`
changed. The trials are in `research/verification/trials.csv` under ticket "27". Every rate
has a Wilson 95% interval. The runs were single-threaded on a machine shared with other heavy
work, so costs are counted (fits, shuffles, intervals) and any seconds are upper bounds.

## In short

**What passed.**

- **The shuffle test (part 1) passes.** It is exact, as the formula promises: on pure-noise
  Targets it keeps 68/1,100 = 0.062 (0.049 to 0.078) at alpha 0.05 and B = 99. As the Target
  gate it keeps every clear relation, both orders Targets and the interaction-only scenario,
  and it never refused a Target where any of today's default models beat the baseline (0 of
  54). It costs 2 fits and 99 re-scorings a Target. Tickets 50 (the module), 51 (the gate)
  and 54 (kNN's refusal).
- **Four screens are sound (part 2):** the test grid's one-Predictor tests, mutual
  information with the shuffle test, ReliefF with the shuffle test, and stability selection.
  Each keeps noise at or below its stated rate. Each misses something (the grid and
  stability miss interaction-only relations; ReliefF and stability keep short lists that
  drop weak Leads), so none is safe as the only list, and each is safe as an option beside
  "full". Ticket 52.
- **The rounds pass with one change (part 3):** round 4 must never drop a Predictor that a
  screen kept. With that, or with no round 4 at all, the funnel's pick is no worse on
  Confirmation in 0.97 to 0.99 of samples, keeps every planted Lead in 0.92 to 0.96, refuses
  noise Targets, and saves 70% to 81% of the importance intervals. Ticket 53.
- **The record (D27) works, with a test of its own for interactions:** every Predictor the
  pick leaves out is classed, and none is lost (0 missing in 160 samples). A planted
  near-copy (a Celsius and Fahrenheit pair, or a 0.97 duplicate) is left out of the
  prediction list in 43 of 80 pairs, and classed redundant with its partner named in 43 of
  43. The interaction-only pair needs its own shuffle test (the largest interaction
  information with any partner, the Predictor shuffled): it finds the pair in 240 of 240
  samples and names the right partner every time, against 6 of 20 for a rule that reads the
  models' importance.

**What failed.**

- **Shadow Predictors (Boruta's idea) are unsound as written:** some Predictor is kept on
  11/90 = 0.12 (0.07 to 0.21) of noise Targets, 0.20 at 2,000 rows. Not an option until its
  null is made a Target shuffle.
- **Round 4 as D25 writes it loses planted Leads:** every Lead kept in only 91/126 = 0.72
  (0.64 to 0.79). Weak Leads (`r_weak`) and the interaction pair have importance intervals
  that touch 0 in a model fitted on a short list, and once dropped, nothing brings them
  back.
- **Per-model lists (AutoGluon's rule) are never worse and rarely better:** against one
  shared list, the pick is the same in 143 of 160 samples, worse on Confirmation in 0, better
  in 7 (0.04, 0.02 to 0.09; 6 of them the orders' late flag). It costs no fit in the
  funnel, which fits every model on every list; against today's stand-in it doubles the
  fits (2,588 against 1,287).
- **The smallest competitive list is a report, not a pick:** each model's smallest list
  within one Validation SE of its best holds on Confirmation in 0.65 (kNN) to 1.00
  (logistic) of the samples where it is smaller, as 18 found for the pick.

**What to build** (each a result change but 50):

- [50](../issues/50-the-shuffle-test-module.md), the shuffle test module (no result change
  alone);
- [51](../issues/51-the-target-gate.md), the Target gate;
- [52](../issues/52-screens-as-predictors-stage-options.md), the four sound screens as
  options of the predictors stage;
- [53](../issues/53-the-rounds-and-the-record.md), the rounds with round 4 protected, the
  `rounds` rule, and D27's record with its interaction test;
- [54](../issues/54-knn-refused-by-the-shuffle-test.md), kNN's refusal (30) on the module;
- [55](../issues/55-models-read-by-their-predictor-count.md), the leaderboard by Predictor
  count and each model's smallest competitive list;
- [56](../issues/56-each-model-keeps-its-own-list.md), each model's own list.

The user's to decide: the rounds' default level (53), what a refused Target shows (51), and
D27's open clause on per-model lists (56). The mirror picked the best list by Validation;
60's stricter rule ("full" unless shown better) should only reduce the screens' harm.

## Part 1: the shuffle test, as the Target gate

`research/27/gate.py`, judged by `judge_gate.py`; measures in `gate_measures.jsonl` (1,820
samples: every scenario at 2k, 5k and 20k rows, 20 seeds, and 100 seeds of the noise Targets
at 2k and 5k).

**The statistic:** the baseline's Validation loss less the smaller of a linear least-squares
fit's and kNN's (25 neighbours) on the same one-hot, standardized design. The loss is the
median absolute error for a number and the Brier score for a class. **The copies:** B
shuffles of the Training Target. Each copy re-reads the linear fit's pseudo-inverse (one
matrix product) and kNN's neighbour table (one re-average): 2 fits a Target, never a refit.
`p = (1 + copies at least as good) / (B + 1)`, kept where p <= 0.05.

| | Result |
|---|---|
| False keeps, five noise Targets (number, class, wide, the orders' design) | B = 99: 68/1,100 = 0.062 (0.049 to 0.078); B = 49: 0.046; B = 19: 0.068 |
| Each noise source, B = 99 | 0.050 to 0.059; `n_num` 19/220 = 0.086 (0.056 to 0.131), a chance high: every interval holds 0.05 |
| Power: a, b, d, `e_clear`, `e_tie`, `p_cls`, both orders Targets | 20/20 at every size |
| Power: `p_num` | 18/20 at 2k, then 20/20 |
| Power: weak planted signals (strength 0.10, 0.20, 0.35) at 2k / 5k / 20k | 0, 0, 7 of 20; 2, 4, 10; 4, 10, 20 |
| Never refuses what the search would find | of 240 weak and `p_num` samples, a default model beat the baseline (paired Validation interval) in 54; the gate kept all 54 (0/54 refused, 0.00 to 0.07), and kept 41 more where none did |
| Both stand-ins needed | `e_clear`: linear alone keeps 1/60, kNN alone 60/60 |
| kNN alone on noise (ticket 30's refusal) | 57/1,100 = 0.052 |
| B's effect | B = 19 differs from B = 99 in 59/1,820 = 0.032 decisions, B = 49 in 33 = 0.018; four in five on noise near the line |
| Cost | 2 fits and B re-scorings; median seconds (upper bounds) 0.07 at 2k, 0.18 at 5k, 1.09 at 20k |

## Part 2: the screens

`research/27/screens.py`; measured inside the study (`study.py`, `study_five_screens.jsonl`
for all five on the planted sources at 2k and 5k, `study_sound_screens.jsonl` for the four
sound ones on every source with the orders data, 232 samples) and alone at 20k rows
(`measure_screens.py`). Judged by `judge_study.py`. Each screen ran on the Training rows; its
survivors were VIF-pruned at 10 before being fitted.

| Screen | Noise Targets, any kept | Each noise Predictor kept, beside real ones | The interaction-only relation | Refit on its survivors no worse on Confirmation | Share of the full search's used Predictors kept | Cost a Target |
|---|---|---|---|---|---|---|
| grid (BH p <= 0.05) | 2/80 = 0.03 (0.01 to 0.09) | 0.019 | misses `e_clear` and the mixed designs' pair in every sample | 179/232 = 0.77 | 0.68 | none: the grid has run |
| mutual information (10 equal-count bins, pooled null of 1,999, BH) | 3/80 = 0.04 (0.01 to 0.10) | 0.020 | finds `e_clear` every time; misses the mixed designs' pair | 202/232 = 0.87 | 0.79 | 1,999 re-scorings per bin shape |
| ReliefF (500 queries, 10 neighbours, 999 copies, BH) | 5/80 = 0.06 (0.03 to 0.14) | 0.004 | finds `e_clear`; misses the pair, `b`'s weak Leads and `e_tie` | 127/232 = 0.55 | 0.40 | one neighbour search, 999 re-scorings |
| shadows (3 boosting fits, beat the best shadow in 2) | **11/90 = 0.12 (0.07 to 0.21)**; 0.20 at 2k | 0.036 | finds both | 183/186 = 0.98 | 0.86 | 3 fits, 132 predictions |
| stability selection (25 pairs, L1 path, pi = 0.75, E[V] <= 1) | 0/80 (0.00 to 0.05) | 0 | misses both, and most Leads of the mixed designs | 113/232 = 0.49 | 0.30 | 50 L1 paths |

**Shadows are unsound.** The fault is its null: a noise Predictor that happens to relate to
this sample's Target beats the fresh shadows in every fit, so the "2 of 3 fits" vote counts
one chance finding three times. Its false keeps fall with rows (0.05 at 20k) but are well
above the rest at 2k. It is left out of the options and of part 3.

**Sound, but none safe alone.** Every sound screen keeps noise at or below the shuffle
test's 0.05 (the grid and mutual information by BH, ReliefF by BH on its own null, stability
by its bound). Each misses Leads: the one-Predictor screens can't see an interaction-only
relation; ReliefF and stability keep short lists. As the only list they hurt the pick in
13% to 51% of samples. As options beside "full", they don't (part 3), which is D26's design.

**Searching over the screens** (D26's gain), on 175 samples past the gate: a search allowed
only "full", "pruned" and one screen's list was worse on Confirmation (paired) than the
search over every list in 19 samples for the grid or stability (all on `e_clear`, where the
full list carries 2 noise columns beside the interaction pair), 5 for mutual information, 0
for ReliefF; it was better in at most 1. So here ReliefF alone matched the full search, but
no screen is known best in advance: the grid and stability lost `e_clear` every time. The
search's pick used every option (labels, a list may carry several): pruned 63, full 58,
mutual information 53, grid 32, ReliefF 23, stability 12.

## Part 3: the rounds, against today's single pass

`research/27/study.py`, judged by `judge_study.py`. **A faithful, simplified mirror:**

- Today's single pass: baseline, OLS or logistic, gradient boosting, a shallow tree and kNN,
  each at its default settings on the full and the pruned lists; the pick is the smallest
  Validation loss; every non-baseline fit gets permutation importance with an interval
  (counted: one interval a Predictor a fit).
- The funnel: round 0, the gate; round 1, the lists (full, pruned, each sound screen's
  survivors pruned, deduplicated); round 2, every model on every list; round 3, a model is
  kept where its paired Validation interval against the baseline lies above 0; round 4, a
  Predictor leaves the prediction lists where its importance interval's low end is <= 0 in
  every surviving model's best fit; back to round 2, at most 3 cycles, stopping when a cycle
  removes nothing. Importance intervals are computed for the surviving models' best fits
  only.
- **Left out:** each model's settings search and halving (defaults only), the other search
  stages (fills, rote features, interactions, class balance), the elastic net option,
  quantile models, Segment tables (counted only through the importance intervals), Unit
  keys, and 60's pick rule (the mirror picks the smallest Validation loss). Resampled
  intervals used 500 resamples, not 2,000.
- No limit was tuned: alpha, B, the BH line, VIF 10, pi = 0.75 and the cap of 3 were fixed
  before the runs, so every seed is a judging seed.

The sources: the mixed designs (`p_num`, `p_cls`: a linear, a sine, a category, a weak
Predictor, a 0.97 duplicate, an interaction-only pair, 15 noise), the noise Targets (`n_num`,
`n_cls`, `c`), scenarios b, d, `e_clear`, `e_tie`, and both orders Targets; 2k and 5k rows,
10 seeds, and 3 seeds at 20k of the mixed designs and the orders.

| Arm | Pick no worse on Confirmation (paired), D25's 90% | Every planted Lead kept in the pick's list, D25's 90% | Importance intervals | Fits |
|---|---|---|---|---|
| today | | | 35,816 | 1,768 |
| funnel as D25 writes it | 222/232 = 0.96 (0.92 to 0.98) | **91/126 = 0.72 (0.64 to 0.79): fails** | 10,554 (70% saved) | 4,202 |
| round 4 protected (never drops what a screen kept) | 226/232 = 0.97 (0.94 to 0.99) | 116/126 = 0.92 (0.86 to 0.96) | 10,825 (70% saved) | 3,812 |
| one cycle (no round 4) | 229/232 = 0.99 (0.96 to 1.00) | 121/126 = 0.96 (0.91 to 0.98) | 6,783 (81% saved) | 2,892 |

- The unprotected round 4 lost `r_weak` 22 times, `r_cat` 9, the interaction pair 6, and
  scenario b's weak Leads. Protected, it loses the pair 7 times and `r_weak` 4.
- The funnel fits more models than today (every model on every list), but intervals are the
  costly unit (05): each is 2,000 resampled scorings, a fit is one.
- **Noise Targets:** the funnel refuses 57 of 60 at the gate or round 3 (one cycle: 60 of
  60); today picks a non-baseline model in 48 of 60. Spurious Leads (noise Predictors with
  importance above 0 in the pick) fell from 14 to 2.
- **Shrinkage:** the protected rounds' pick on the mixed designs reads a median 6 or 7
  Predictors against today's 21; on the orders, 13 (late) and 8 (order value) against 35;
  one cycle leaves the mixed designs' pick on 21.
- Every arm is no worse than today on `e_clear` in 20 of 20 and better in 19: the screens'
  lists drop its 2 noise columns.

**Models by Predictor count (D26).** Of round 1's fits, the overall best fell in the bucket
1-2 in 32 samples, 3-4 in 16, 5-8 in 10, 9-16 in 26 and 17+ in 91. The smallest bucket
holding a model within the best's paired Validation interval was 1-2 for `e_clear` and
`e_tie` every time, 3-4 for `d` in 16 of 20, 9-16 for `b`, 1-2 for the orders' order value
in 13 of 23, and 17+ for the orders' late flag in 19 of 23 and mixed for the mixed designs.
So the bucket view says something real on every source: a short list is often as good.

## The AutoML measurements and D27's record

`research/27/discovery.py`, judged by `judge_discovery.py`; measures in `discovery.jsonl`
(160 samples past the gate: the mixed designs, `p_dup`, b, d, `e_clear` and `e_tie` at 2k
and 5k with 10 seeds, the orders' two Targets with 5). Each sample runs the four sound
screens, round 1's lists, every model on every list, and the protected rounds.
`p_dup` is `p_num` with a near-copy pair beside it: a temperature in Celsius that moves the
Target, and the same in Fahrenheit (1.8 C + 32, plus reading noise); either is enough.

**1. Per-model lists against one shared list.** *Shared*, as today's predictors stage:
gradient boosting (the stand-in) picks its best list by Validation and every model fits it;
the pick is the best model there. *Per model*, AutoGluon's rule: each model keeps its
best list by Validation only where it beats that model on the full list; the pick is the
best model on its own list.

| | Result |
|---|---|
| Same pick | 143/160 |
| Per-model pick worse on Confirmation (paired) | 0/160 (0.00 to 0.02) |
| Per-model pick better | 7/160 = 0.04 (0.02 to 0.09): the orders' late flag 6 of 10, `e_tie` 1 |
| Each model's list (medians) | boosting keeps the long list (21 to 24 on the mixed designs); kNN, OLS and logistic keep 2 to 6 |
| Fits | shared 1,287; per model 2,588. In the funnel, which fits every model on every list, no more |
| Deduplication | 524 screen lists, 423 distinct (101, 19%, the same list twice); 406 distinct after VIF pruning: 118 fits saved (23%) |

**2. Discovery against prediction.** Every Predictor of the full list that the pick's list
doesn't hold got one class and its evidence (`record_of`): *redundant* (associated alone by
the grid or mutual information, and a Predictor the pick reads correlates with it at
|r| >= 0.8; the pair named with r), *interaction-only* (not associated alone, but some
model relies on it or ReliefF keeps it), *noise* (neither), *uncertain* (associated alone,
no near-copy, not needed).

| Planted kind, left out of the pick's list | noise | redundant | interaction-only | uncertain |
|---|---|---|---|---|
| noise Predictors (967) | 947 | 0 | 13 | 7 |
| relevant Predictors but the pair (156) | 2 | 92: `dup` 19, `r_lin` 18, `t_c` 7, `t_f` 5, b's and d's correlated Leads 43 | 2 | 60: `r_cat`, `r_sin`, `r_weak`, b's and d's |
| the interaction-only pair (`i1`, `i2`) | 13 | 0 | 6 | 1 |

- **Nothing is lost from the record:** every planted Predictor is in it, removed or not,
  in 160 of 160 samples.
- **The near-copies:** of 80 planted pairs, the pick's list left out one member in 37 and
  both in 6 (where the pick is the baseline or a 1- or 2-Predictor list). Each left-out
  member was classed redundant, its partner named, in 43 of 43 pairs. So the funnel
  removes a relevant-but-redundant Predictor from the prediction list in 0.54 of pairs, and
  the record says which and why every time.
- **The interaction pair, with the rule above, is mostly called noise** (13 of 20): where
  the pick doesn't read it, no model's importance relies on it, and ReliefF misses it
  beside other real Predictors. So `interaction_probe.py` measured a test of its own: the
  largest interaction information I(y; X, Y) - I(y; X) - I(y; Y) over every partner Y, on
  quartile bins of the Training rows, against 99 shuffles of X alone (the Target and every
  partner kept as they are, so it is exact). On `p_num`, `p_cls` and `p_dup` at 2k and 5k,
  20 seeds:

  | | p <= 0.05 |
  |---|---|
  | the interaction pair | 240/240 (0.98 to 1.00); the partner named is the other member 240/240 |
  | noise Predictors | 89/1,800 = 0.049 (0.040 to 0.061) |
  | Predictors associated alone | 91/680 = 0.13: not read, since they are classed by their association |

  With it, the pair left out of the pick's list is classed interaction-only, the partner
  right, in 19 of 20 (the 20th was associated alone by chance: uncertain), and noise
  Predictors are classed interaction-only in 38 of 870 (0.044) against 13 by the importance
  rule. Within a Target's family of m Predictors, BH over these p needs B >= m/0.05 - 1.
- *Uncertain* is the class of a relevant Predictor that the pick could do without and that
  has no near-copy in it: 60 of the 156 (`r_cat`, `r_sin`, `r_weak`, b's and d's). It is
  honest: each is associated alone, and the prediction list did as well without it.

**3. Size.** For each model, the smallest list whose Validation loss is within one SE of
that model's best list's, and whether it holds on Confirmation (its loss within one
Confirmation SE of the best list's):

| Model | Smaller than its best list | Of those, holds on Confirmation | Sizes, best and smallest (medians) |
|---|---|---|---|
| gradient boosting | 55/160 = 0.34 | 41/55 = 0.75 (0.62 to 0.84) | 21, 12 |
| kNN | 31/160 = 0.19 | 20/31 = 0.65 (0.47 to 0.79) | 4, 3 |
| OLS | 69/130 = 0.53 | 53/69 = 0.77 (0.66 to 0.85) | 5, 2 |
| logistic | 10/30 = 0.33 | 10/10 = 1.00 (0.72 to 1.00) | 4, 4 |
| shallow tree | 101/160 = 0.63 | 83/101 = 0.82 (0.74 to 0.88) | 5, 2 |

By source, it holds every time on b, `e_clear` and `e_tie`, and least on the mixed
designs (28 of 47 on `p_num`) and the orders' late flag (6 of 12). It is worth showing
beside each model's best, in D26's buckets, and never as the pick: 18 found the same.

## The trials

Under ticket "27" in `research/verification/trials.csv`: `gate_B19`, `gate_B49`,
`gate_B99` (one a gate decision), `screen_<name>` (one a screen on one sample),
`funnel_<arm>` (one an arm on one sample), and `per_model_lists` (one a discovery sample).

## Scripts and measures

In `research/27/`: `planted.py` (the planted sources), `shuffle.py`, `gate.py` and
`judge_gate.py` (part 1), `screens.py` and `measure_screens.py` (part 2), `study.py` and
`judge_study.py` (parts 2 and 3), `gate_versus_search.py`, `discovery.py`,
`judge_discovery.py` and `interaction_probe.py` (the AutoML measurements and D27's record).
The measures: `gate_measures.jsonl`, `study_five_screens.jsonl`,
`study_sound_screens.jsonl`, `screens_20k.jsonl`, `screens_orders_shadows.jsonl`,
`discovery.jsonl` and `interaction.jsonl`.

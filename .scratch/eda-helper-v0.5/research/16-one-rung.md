# 16: One halving rung when the rungs coincide (S1)

Research for [16](../issues/16-verifying-one-rung-when-the-rungs-coincide.md), on
`research/16-one-rung` from 14's harness (`c6075da`). The scripts are `research/16/` on that
branch: `one_rung.py` (S1 against today's halving, the repeat fits, the rung test either
side of the caps, the point past 25,000 Training rows) and `real_cache.py` (explore's own
`_halve` and loss cache, counted). Nothing in `eda_helper/` changed. Everything ran
single-threaded on a machine other work kept at full load, so it is judged by fits, scores
asked, cache hits, stated operations charged and picks, not seconds. Every trial is in the
harness's record, `research/verification/trials.csv`, under ticket "16" (860 trials).
Each rate is a Wilson 95% interval (`one_rung.py summary`).

## In short

**Verdict: S1 is verified, and not worth a ticket.** D23's S1 criterion is met: S1 picks
exactly what the reference picks in every seed, and it asks for 32% fewer fits than today's
halving (31% to 43% a sample). But explore's loss cache already answers every ask S1 would
drop, so against the fits actually made S1 saves none. It has nothing left to save:

- **The picks.** On every scenario of 14, (a) to (e), at 2,000, 5,000 and 20,000 rows and
  20 seeds each (360 samples, all under 25,000 Training rows), S1 picks exactly what today's
  halving picks, overall and for each model, and exactly what the reference search picks:
  **360 of 360** (rate 1.00, interval 0.99 to 1.00). Its Validation scores and predictions
  equal today's bit for bit on every candidate, though S1 fitted each one afresh.
- **The fits.** Explore's loss cache (`steps_explore_models._score_on_validation`) already
  fits each candidate once: today's halving makes **6,400 fits** for 9,460 scores asked,
  and S1 makes the same 6,400 fits for 6,400 asked. S1 asks 31% to 43% fewer scores
  (35 to 24 on (a) to (d) at 2k and 5k, 34 to 23 at 20k, 7 to 4 on `e_clear`, 12 to 8 on
  `e_tie`), but every ask it drops is a cache hit today: **0 fits saved**, so no seconds.
- **No model's fit varies between calls.** Every model of the suite the halving reaches
  (23 of them; the Bayesian network needs a drawn Causal graph), fitted twice afresh on the
  same rows at its default and at a drawn setting, gives the same predictions and loss, bit
  for bit: **138 of 138** comparisons (126 with a fit; interval 0.97 to 1.00), over number,
  count, yes/no, class and ordered Targets. The cache is exact as well as free.
- **What S1 would still change** is bookkeeping, and it is all visible in the Report: the
  halving's rounds table (one round in place of three) and the search's path (24 entries in
  place of 35: `_settings_loss` counts each score asked "as a fit spent"). The allowance
  charge it would cut (by 32% of the stated operations) is never read: the allowance is
  local to `run_halving`, explore never saves the halving's Checkpoints, and the charge
  never reaches the allowance (at most 70% of it), so the over-allowance warning
  cannot fire with or without S1. The cache's entries are the same either way, so no memory
  is saved.

So S1 is not a pure speed-up: it saves no fit, no second and no byte of memory, and it moves
two Report tables, which the byte check would catch. No task ticket is written.

## Today's halving under 25,000 Training rows

`halving._nested_samples` gives every rung the same rows where the Training part fits under
the first cap, and `run_halving` scores rungs 1 and 2 on every Validation row where they fit
under `RUNG_VALIDATION_ROWS` (50,000). So the three rungs ask the fit for the same
candidate on the same Training and Validation positions, and explore's loss cache, keyed on
the candidate's choices and those positions' bytes, answers rungs 2 and 3 from rung 1.

Explore's own `_halve` with its own cache (`real_cache.py`, (a), seed 0, the four models of
14's check):

| Rows (Training) | Candidates | Scores asked (path entries) | Fits | Cache entries |
|---|---|---|---|---|
| 2,000 (1,204) | 24 | 35 | 24 | 24 |
| 20,000 (12,011) | 23 | 34 | 23 | 23 |
| 45,000 (26,980) | 23 | 34 | 31 | 31 |

The harness's `Scorer` gives the same counts on every sample (each sample used one set of
Training and Validation positions for all its asks). Its rounds table, as the Report shows
it, at 2,000 rows: gradient boosting 11 entered round 1, 5 reached round 2 and 3 round 3;
kNN 8 entered and 3 reached round 2; the shallow tree's 4 and OLS's 1 went no further. Under
S1 the table would have one round.

## S1 against today's halving

S1 as tested (`one_rung.one_rung`): where every rung would read the same Training rows and
rungs 1-2 every Validation row (the rows `run_halving` would draw, checked from
`_nested_samples` itself), score each distinct candidate once on them and pick the smallest
loss, the earlier on a tie; each model's pick the same way. S1 ran with a fresh scorer of its
own, so its scores are fits made again, not today's read back.

| Scenario | Rows | Samples | Same pick as today (and per model) | Same as reference | Scores and predictions bit for bit | Today: fits / asked | S1: fits / asked |
|---|---|---|---|---|---|---|---|
| (a) | 2k, 5k, 20k | 60 | 60/60 | 60/60 | 60/60 | 24/35, 24/35, 23/34 | 24/24, 24/24, 23/23 |
| (b) | 2k, 5k, 20k | 60 | 60/60 | 60/60 | 60/60 | 24/35, 24/35, 23/34 | 24/24, 24/24, 23/23 |
| (c) | 2k, 5k, 20k | 60 | 60/60 | 60/60 | 60/60 | 24/35, 24/35, 23/34 | 24/24, 24/24, 23/23 |
| (d) | 2k, 5k, 20k | 60 | 60/60 | 60/60 | 60/60 | 24/35, 24/35, 23/34 | 24/24, 24/24, 23/23 |
| `e_clear` | 2k, 5k, 20k | 60 | 60/60 | 60/60 | 60/60 | 4/7 | 4/4 |
| `e_tie` | 2k, 5k, 20k | 60 | 60/60 | 60/60 | 60/60 | 8/12 | 8/8 |

Over all 360: same pick 360/360, rate 1.00, interval 0.99 to 1.00. Ties: `e_tie` at 2,000
rows has two boosting settings that fit identically (14). Both rules keep the earlier
candidate (`nsmallest` is stable, and explore's rank ends in the candidate's place), so a
tie can't split them.

Why the picks must agree, given exact repeats: a candidate goes on from a round only if its
loss is among the smallest third, so within each model the candidate that reached the
latest round has the smallest loss, and explore's rank (latest round, then smallest loss,
then place) picks the smallest-loss candidate of each model and overall. S1 picks the same
by its loss alone. The trials confirm it.

## Does every model's repeat fit give the same result?

`one_rung.py repeat`: each model the halving can reach, for each Target type it fits, at its
default and at one setting the halving's plan draws, fitted twice with fresh scorers on the
same Training rows and scored on the same Validation rows. Samples: (a) and (d) at 5,000
rows (number), the orders' `order_value` (number, positive) and `late` (yes/no), (a)'s
Target as counts (exp of half of it, rounded) and in four ordered levels, and wine (classes).

| Sample | Target | Models | Comparisons | Same |
|---|---|---|---|---|
| (a), 5,000 rows | number | 15 | 22 | 22 |
| (d), 5,000 rows | number, with categories | 15 | 22 | 22 |
| orders, 5,000, `order_value` | number, above 0 | 15 | 22 | 22 |
| (a) as counts, 5,000 | count | 12 | 18 | 18 |
| orders, 5,000, `late` | yes/no | 12 | 18 | 18 |
| wine, 178 | classes | 12 | 18 | 18 |
| (a) in four levels, 5,000 | ordered | 12 | 18 | 18 |
| **All** | | 23 models fitted | 138 (126 with a fit) | **138**, interval 0.97 to 1.00 |

Every comparison was the same, bit for bit, including the seeded models (gradient boosting,
the random forests, the approximate kernel SVM, sampled elastic net and kNN). Not
compared, since they fit nothing here: the Bayesian network (it needs a drawn Causal graph),
gamma and log OLS on (a) and (d) (a Target below 0), and kNN at 169 neighbours on wine's 106
Training rows. `cox` is fitted outside the halving. Multinomial logit on wine fitted (with
its library's warning) but predicts missing chances for every Validation row, so it has no
score there, though its two fits agree (see the last section).

## Where the rows cross 25,000

`one_rung.py coincide` reads the rungs' rows from `_nested_samples` itself:

| Training rows | Rung rows | Rung 2 same as 1 | Rung 3 same as 2 | S1 on |
|---|---|---|---|---|
| 1,200 to 25,000 | all, all, all | yes | yes | yes |
| 25,001 to 75,000 | 25,000, all, all | no | yes | no |
| 75,001 to 200,000 | 25,000, 75,000, all | no | no | no |
| above 200,000 | 25,000, 75,000, 200,000 | no | no | no |

S1 switches off one row past 25,000. Between 25,000 and 75,000 Training rows rungs 2 and 3
still coincide, and the cache already makes round 3 free there too: (a) at 45,000 rows
(26,980 Training) made 31 fits for 34 scores asked, 23 on 25,000 rows and 11 asks on all of
them, 8 fitted and 3 read back. One more case turns S1 off where the Training rows alone
would not: Training under 25,000 with Validation over 50,000 (an unusual Split): rungs 1-2
then score 50,000 Validation rows and round 3 all of them, a different score.

## What S1 still saves, given the cache

| What | Today | S1 | Saved |
|---|---|---|---|
| Fits (and their seconds) | 6,400 | 6,400 | 0 |
| Scores asked (the search's path entries) | 9,460 | 6,400 | 3,060 (31% to 43% a sample) |
| Stated operations charged | | | 32% of today's |
| Charge as a share of the allowance | at most 70% | less | never read |
| Over-allowance warnings | 0 | 0 | none |
| Cache entries (memory) | one per candidate | the same | 0 |
| Seconds per cache hit | building a key from the row positions' bytes | | microseconds |

The charge is the cost each round states for a fit, spent from the allowance `_halve` gives
`run_halving`: every planned candidate's cost at every round, three times the plan's cost.
The three rounds charged at most 70% of it in any sample, so the warning that a fit costs
more than the allowance has left can't fire below 25,000 Training rows, with or without S1.
Nothing reads the allowance after the halving. The past-budget warning reads the search's
seconds, which the cache already keeps free of the repeat fits.

What S1 would move is the Report: the rounds table (`_search_rungs_table`, "round,
candidates entered, went on") would show one round, and the search's path
(`_search_path_table`, the best Validation score by fits spent) would lose the halving's
repeat asks, 11 of its 35 entries on (a). An S1 that kept both tables as today's would have to call the fit for the
dropped rounds, and that is today's code.

## For the user: the plan still charges for rounds the cache makes free

One finding is not S1's but follows from it. `_halve` plans as many candidates as the
budget's fits buy after the stages, divided by 1 + 1/3 + 1/9 (1.44), because it counts every
round's fits. Under 25,000 Training rows rounds 2 and 3 cost no fit, so the search spends
about 69% of the fits it plans for the halving (24 fits for the 35 it charges on (a)). Planning
them as free would buy about 44% more candidates at the same budget. That changes the
candidates, so the picks and Reports: it is not a speed-up for 05 but a decision about what
the budget buys, for 06's list if the user wants it. No ticket is written for it here.

An aside for 07 (memory at size): each cache entry's key holds the bytes of its Training
and Validation positions, 2.9 MB for (a)'s 23 entries at 20,000 rows and 8.6 MB for 31 at
45,000. Small within 1 GB, but it grows with the rows times the candidates; a hash of the
positions would hold the same key in a few bytes.

Seen in passing, not checked in a whole run: on wine, multinomial logit fits with its
library's warning and predicts missing chances, and the search's loss
(`_score_on_validation` through `_loss_of`) then refuses ("A Segment's error measures are
measured on complete rows...") where it returns None for a loss that isn't finite. If
explore's search can reach that fit, it stops the models step rather than skipping the
candidate. Worth a look by whoever owns the search's scoring.

## Limits

- The halving spaces are the plan for 14's four models on (a) to (d) and (e)'s own grids.
  The other models' repeat fits were checked one by one, not inside a halving.
- One seed past 25,000 Training rows, on (a), as the ticket asks.
- The harness's `Scorer` mirrors explore's cache, keyed by the candidate and a hash of the
  positions; `real_cache.py` checked the real cache on three samples, with the same counts.

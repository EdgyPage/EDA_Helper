# 06: What explore misses across Nodes, measured

Research for [06](../issues/06-planted-interactions-across-nodes.md), against the Toolbox at `8ca6638`.
Scripts are in `research/06/` on branch `research/v06-06-planted-interactions-across-nodes` and stay there.
Every Study is synthetic.

## In short

184 synthetic Studies, 144 with a pair planted across Nodes (or, in one kind, inside one dataset). "Points" are
points of excess loss: how far the final pick's loss on 20,000 fresh rows is above the best possible, in percent.

**What is missed today.**

- **Everything across Nodes, since explore can't join.** Joining the last value took 14.4 points off the loss
  (95% interval 13.8 to 14.9). Most of that is other Nodes' main effects, not the pair. No other change comes close.
- **Two thirds of the pairs, once joined.** The search as built kept the planted pair in 46 of 144 Studies
  (0.25 to 0.40), and the pick used it in 41.
- **Sometimes the whole answer.** In 14 of 144 the final pick was the baseline, which reads no Predictor, though
  the Predictors mattered. Round 3 or the Target gate had thrown out every real model.

**What helps the final model, ranked** (change in points, 95% interval):

| | Change | Planted Studies | No interaction | Verdict |
|---|---|---|---|---|
| 1 | Join the last value | -14.36 (-14.92 to -13.80) | -26.49 (-27.06 to -25.95) | Helps |
| 2 | Repair a key, or split a mixed dataset (8 Studies each) | -5.65 (-8.22 to -3.33); -3.33 (-6.22 to -1.32) | not run | Helps where the fault exists |
| 3 | Drop the main-effect rule | -0.63 (-0.90 to -0.40) | -0.01 (-0.03 to 0.00) | Helps |
| 4 | Judge round 3 by the mean miss, and set the gate aside | -0.70 (-1.00 to -0.41) | 0.00 | Helps, all of it in 13 Studies |
| 5 | Take a list at a lower loss, no interval | -0.26 (-0.55 to -0.01) | -0.20 (-0.48 to +0.09) | Helps, barely |

**What doesn't, or isn't shown.**

- **The lean fit and the all-pairs scan** changed nothing here: -0.05 (-0.14 to 0.00) and -0.01 (-0.16 to +0.13).
  Without the rule, the top 10 already held the pair in 144 of 144. With 24 to 46 Predictors there is no
  room to improve. 02's gain was at 200.
- **01's gate change never fired**, in 184 Studies. Whenever the gate refused, round 3 had also failed every plain fit.
- **Sending unproven pairs to the search harms.** It helps where a pair is real (-0.54, -0.89 to -0.19) and costs
  more where none is (+1.15, +0.56 to +1.60).
- **Summaries help or hurt by what the Target follows:** -2.51 where it follows the highest, -8.39 the mean, +3.25
  the last.

**What they cost.** Dropping the rule: under one more fit a search (21.8 against 21.0). The scan: 0.3 seconds.
Round 3 by the mean: no fit. Summaries: about twice the fitting time (22 against 11 seconds).

**False finds.** Without the rule, a false pair was kept in 1 of 40 Studies (0.00 to 0.13), against 2 of 40 with it.

## The plan, fixed before any judged run

Written after a tuning run of one Study of each kind (base seed 2061). It found bugs in the scripts, set the
number of Studies, and led me to add the readings of round 3 below, since round 3 threw out real models.
The judged runs use base seed 2062, 8 Studies of each kind (184 in all), and are read once, when
all are done.

### How the models step is run

By the Toolbox's own functions, with the arms put in by replacing functions in memory. Run as built: model rows
and fills, the plain fits, the one-Predictor tests, the interaction screen with its tree pairs and
rules, its Validation test, the whole of `_with_search`, the Target gate, round 3 and the ranking.
Left out: rote features (quantile bins and the like), the pruned list (both wait on a Decision in a first run), the Report, and
Confirmation's own scoring. Two settings differ: the budget is 10 minutes, not 20 (30 fits, not 60), and the
search's intervals use 500 resamples, not 2,000. The fill Proposal is taken as accepted, so an unmatched row
is still predicted. One real explore run is compared with the mirror.

### The Studies

Three datasets share a Unit key: the Target's own, Receiving and Baking. Each has 6 numbers, a
6-level category and a yes/no column. A last-value join offers 24 Predictors (276 pairs). Summaries of
several events offer 46 (1,035 pairs). Unless the table says otherwise there are 3,000 Training
and 1,000 Validation rows, main effects explain 20% of the Target's variance, and the planted pair 6%.
The pair is always one Receiving column with one Baking column. 20,000 fresh rows take Confirmation's
place, and no choice reads them.

| Kind | What is planted |
|---|---|
| nn0, nn0 weak, nn0 strong | number x number, no main effect: 6%, 2%, 15% |
| nn1 | a number that matters only where the other is high: one main effect |
| nn2 | number x number, both with a main effect |
| ny0; cc0; cc2 | number x yes/no; category x category without and with main effects |
| nn0 yes/no; ny1 yes/no | a yes/no Target, 10% on the log-odds scale |
| several, last; highest; mean (yes/no Target) | 2 to 6 bakes a Unit, the pair reading that summary; one Unit in ten also has a bake after its outcome |
| partly matched | nn0, and 30% of Units have no bake that matches |
| two spellings | nn0, and half the Units' key is written another way in Baking |
| mixed processes | nn0, and Baking also holds a later rework row for 60% of Units, on another scale |
| small, pair alone | 1,200 Training and 400 Validation rows, a 20% pair and nothing else |
| one dataset, nn0 | nn0 with every column in one dataset |
| five with no interaction | strong main effects (55%, curved ones too) in one dataset, across three, with several events, and with a yes/no Target; and pure noise on 1,200 rows |

### The joins

*Own*: the Target's dataset alone, all explore can read today. *Last*: the last value before the
outcome. *Summaries*: last, mean, lowest and highest of each number, last and number of different values
of each category, count, and days since the last. For the two faults, *respelled* matches the key after
repair, and *split* gives each process its own columns.

### The arms

Each adds one change to the one before.

1. **As built.**
2. **No rule**: any pair may be a candidate.
3. **Lean fit**: FAST reads an additive fit of the supported Predictors alone.
4. **Scan**: 02's all-pairs scan takes every second one of the 10 places.
5. **Entry**: a pair made of two categories, or one with a filled value, may join the search. The code
   drops both today (`model_cards.with_interaction_columns`), whatever Validation showed.
6. **Lower loss**: a Predictor list or a runner-up is taken at a lower Validation loss, with no interval.
7. **Loose pairs**: a candidate goes to the search on any gain on Validation, not a proven one.

Beside them: **lower loss alone** on the search as built; and **told the pair**, where the planted pair is
the one candidate and is not tested, which shows what finding it could be worth.

**Read again from the same fits**, at no new fit. The Target gate: as built; *overruled* where a plain fit beats
the baseline (01's proposal, and the reading every step above uses); overruled also where a pair is
kept on Validation. Round 3, which drops a model not shown to beat the baseline by its median miss: as
built; *dropped*, so the lowest loss wins; and *steadier*, judged on the mean absolute miss or log loss.
The last two also set the gate aside.

### The measures

- **Main: excess loss.** The final pick's loss on the fresh rows, in percent above the loss of the true
  mean (or true chance). The loss is the Toolbox's own leading one: the median absolute miss, or 1 less the
  AUC. Always paired: two arms on the same Study. Beside it, the mean absolute miss or log loss.
- **Found:** the planted pair (any summary of the two planted columns) is in the top 10; kept by Validation;
  entered the search; is named in the pick.
- **Carried:** how much of the planted interaction the pick's predictions hold, 1 all and 0 none, by
  regression on it. It counts a tree that learned the pair unnamed.
- **False keeps**, where nothing interacts. **Cost:** fits the arm asks for, and seconds on one thread.

Rates get Wilson 95% intervals. Mean differences get a 95% interval from resampling Studies inside each kind.

### The decision rule

Pooled over the planted kinds on the plain join, each change against the arm before it:

- **Helps**: the interval of its change in excess loss lies below 0, and over the kinds with no interaction
  the interval's upper end is under +0.5 points.
- **Harms**: either interval lies wholly above 0.
- **Not shown**: anything else. It may still be worth having for what it finds; I say so apart.

Summaries against last are judged on the kinds with several events. The gate and round 3 are judged on
every kind by the same rule. Results by
kind are for reading, not for deciding.

## Results

Judged once, after all 184 Studies had finished. Every table is in `06/out_summary.md`.

### Each change, by the rule

Change in excess loss, points. "Better" and "worse" count Studies that moved by more than 0.05.

| Change, over the arm before it | Planted (144) | better, worse | No interaction (40) | Verdict |
|---|---|---|---|---|
| Last value joined, over own dataset | -14.36 (-14.92 to -13.80) | 121, 1 of 136 | -26.49 (-27.06 to -25.95), 32 | **Helps** |
| No rule | -0.63 (-0.90 to -0.40) | 24, 1 | -0.01 (-0.03 to 0.00) | **Helps** |
| Lean fit | -0.05 (-0.14 to 0.00) | 2, 0 | -0.02 (-0.07 to 0.00) | Not shown |
| Scan | -0.01 (-0.16 to +0.13) | 1, 2 | +0.02 (0.00 to +0.07) | Not shown |
| Entry | -0.01 (-0.14 to +0.11) | 3, 1 | 0.00 | Not shown |
| Lower loss | -0.26 (-0.55 to -0.01) | 51, 24 | -0.20 (-0.48 to +0.09) | **Helps**, narrowly |
| Lower loss alone, over as built | -0.18 (-0.38 to +0.02) | 43, 19 | -0.21 (-0.49 to +0.09) | Not shown |
| Loose pairs | -0.54 (-0.89 to -0.19) | 64, 46 | +1.15 (+0.56 to +1.60) | **Harms** |
| Gate overruled by a plain fit | 0.00 | 0, 0 | 0.00 | Not shown |
| Gate overruled by a kept pair too | -0.16 (-0.31 to 0.00) | 3, 0 | 0.00 | Not shown |
| Round 3 and gate dropped | -0.63 (-0.95 to -0.35) | 12, 1 | +0.22 (+0.14 to +0.30) | **Harms** |
| Round 3 steadier, gate dropped | -0.70 (-1.00 to -0.41) | 13, 0 | 0.00 | **Helps** |
| Summaries, over last | -2.55 (-3.97 to -1.12), 24 | 14, 9 | +0.98 (-0.05 to +2.41), 8 | Not shown |

The last five are read on the "entry" arm. The mean absolute miss and log loss gave the same verdicts. By
them the gain from summaries on planted Studies is smaller and unclear (-0.81, -1.80 to +0.32).

### Found is not helped

On each kind's plain join. The top 10 counts a RuleFit rule on the pair too.

| Arm | In the top 10 | Kept by Validation | Named in the pick | Half carried | Mean carried |
|---|---|---|---|---|---|
| As built | 113/144 (0.71 to 0.84) | 46/144 (0.25 to 0.40) | 41/144 (0.22 to 0.36) | 38/144 (0.20 to 0.34) | 0.32 |
| No rule | 144/144 (0.97 to 1.00) | 79/144 (0.47 to 0.63) | 66/144 (0.38 to 0.54) | 64/144 (0.37 to 0.53) | 0.45 |
| + scan | 144/144 (0.97 to 1.00) | 79/144 (0.47 to 0.63) | 66/144 (0.38 to 0.54) | 62/144 (0.35 to 0.51) | 0.45 |
| + entry | 144/144 (0.97 to 1.00) | 79/144 (0.47 to 0.63) | 69/144 (0.40 to 0.56) | 63/144 (0.36 to 0.52) | 0.46 |
| + lower loss | 144/144 (0.97 to 1.00) | 79/144 (0.47 to 0.63) | 73/144 (0.43 to 0.59) | 67/144 (0.39 to 0.55) | 0.47 |
| + loose pairs | 144/144 (0.97 to 1.00) | 143/144 (0.96 to 1.00) | 114/144 (0.72 to 0.85) | 93/144 (0.56 to 0.72) | 0.62 |
| Told the pair | given | given | 107/144 (0.67 to 0.81) | 86/144 (0.52 to 0.67) | 0.58 |

- **With the rule gone, Validation's test is the narrow place**, as 02 said: 144 offered, 79 kept.
- **A kept pair can still be left out.** `with_interaction_columns` drops a pair of two categories, and any pair with
  a missing value on a row the models read, even a filled one. That lost 6 of the 79. It didn't show in the loss,
  partly because Validation seldom keeps these pairs: 1 of 16 with two categories, 2 of 8 where keys partly match.
- **Told the pair isn't a ceiling.** It enters one form of the pair; loose pairs may enter several, and did better.
  Telling still beat finding by 0.48 points (0.27 to 0.70).

### By kind

Mean excess loss, percent, 8 Studies a kind, the gate overruled. The last two columns are the pair kept.

| Kind (last value) | Baseline | Own dataset | As built | No rule | + entry | Kept, as built | Kept, + entry |
|---|---|---|---|---|---|---|---|
| nn0 | 16.1 | 12.8 | 5.6 | 3.6 | 3.6 | 0/8 | 6/8 |
| nn0 weak | 13.5 | 9.4 | 3.9 | 3.9 | 3.9 | 1/8 | 1/8 |
| nn0 strong | 23.6 | 19.3 | 8.6 | 3.9 | 3.9 | 3/8 | 8/8 |
| nn1 | 20.6 | 18.3 | 4.8 | 4.8 | 4.9 | 2/8 | 2/8 |
| nn2 | 20.9 | 18.6 | 3.4 | 3.4 | 3.4 | 7/8 | 7/8 |
| ny0 | 16.4 | 13.5 | 3.8 | 3.8 | 3.8 | 7/8 | 7/8 |
| cc0 | 16.1 | 13.9 | 7.9 | 7.9 | 7.1 | 0/8 | 1/8 |
| cc2 | 21.5 | 18.8 | 7.0 | 7.0 | 7.0 | 0/8 | 0/8 |
| nn0 yes/no | 114.9 | 47.4 | 8.5 | 8.5 | 8.5 | 7/8 | 7/8 |
| ny1 yes/no | 135.4 | 61.7 | 7.9 | 7.9 | 7.9 | 8/8 | 8/8 |
| several, last | 16.2 | 12.4 | 5.6 | 3.0 | 3.0 | 3/8 | 7/8 |
| several, highest | 16.6 | 13.6 | 6.8 | 6.8 | 6.8 | 0/8 | 0/8 |
| several, mean, yes/no | 135.5 | 61.7 | 18.1 | 18.1 | 18.1 | 6/8 | 6/8 |
| partly matched | 16.3 | 13.7 | 9.4 | 9.4 | 9.2 | 0/8 | 2/8 |
| two spellings | 16.1 | 13.9 | 8.5 | 9.5 | 9.3 | 0/8 | 3/8 |
| mixed processes | 16.3 | 13.3 | 8.6 | 8.6 | 8.6 | 0/8 | 0/8 |
| small, pair alone | 9.6 | 9.6 | 9.6 | 8.5 | 8.5 | 2/8 | 8/8 |
| one dataset, nn0 | 16.0 | | 5.3 | 3.2 | 3.2 | 0/8 | 6/8 |

An excess of 1 less the AUC is on a larger scale, so the yes/no kinds aren't comparable with the rest.

- **Dropping the rule helps exactly where it bites**: two numbers, no main effect, a number Target. It does
  nothing for a yes/no Target or a yes/no Predictor, because 02's fault already lets those through.
- **The simple case isn't harmed.** One dataset with a planted pair gained 2.05 points (1.06 to 3.11). One dataset
  with none didn't move.
- **"Two spellings" got worse without the rule** in one Study of 8. There the pick fell to the baseline by round 3.

### Joins, on the "+ entry" arm

| Kind | Join, over last value | Change, points | better, worse of 8 | Kept: last, this join |
|---|---|---|---|---|
| Several, the highest matters | summaries | -2.51 (-3.44 to -1.49) | 7, 0 | 0/8, 5/8 |
| Several, the mean matters, yes/no | summaries | -8.39 (-11.70 to -4.96) | 7, 1 | 6/8, 7/8 |
| Several, the last matters | summaries | +3.25 (+0.95 to +5.86) | 0, 8 | 7/8, 7/8 |
| Several, no interaction | summaries | +0.98 (-0.05 to +2.41) | 2, 6 | |
| Two spellings | respelled | -5.65 (-8.22 to -3.33) | 8, 0 | 3/8, 4/8 |
| Mixed processes | summaries | -2.50 (-5.32 to -0.55) | 6, 2 | 0/8, 5/8 |
| Mixed processes | each process its own columns | -3.33 (-6.22 to -1.32) | 8, 0 | 0/8, 4/8 |

On the last value of mixed processes the pair was never kept by any arm but the loose one.

### The gate and round 3

- The gate refused 7 of 8 small Studies with a real 20% pair (0.53 to 0.98), one of 8 with several events and
  summaries, and all 8 of pure noise. In none did a plain fit pass round 3.
- Round 3 asks the *median* miss to improve, with its interval above 0. The median is noisy, so with 1,000 Validation
  rows it dropped every model in 10 of 144 planted Studies on the "entry" arm; with the mean, in 0.
- The gain is split between the two: -6.63 points in the 7 planted Studies the gate refused, and -0.39 in the 137
  it passed.
- **On pure noise** the steadier round 3 kept the baseline in 60 of 60 further Studies (false finds 0.00 to 0.06).
  Dropping round 3 altogether picked a model in 53 of 60. This follow-up was run after the results were read.

### Cost

One thread, means over Studies. The later arms' screens leave out RuleFit's lasso, which this study fits once.

| | Predictors | Fits | Fit seconds |
|---|---|---|---|
| Own dataset, as built | 8 | 18.2 | 5.9 |
| Last, as built | 24 | 21.0 | 10.7 |
| Last, no rule | 24 | 21.8 | 11.3 |
| Last, + scan | 24 | 21.8 | 11.3, and 0.3 to scan |
| Last, + loose pairs | 24 | 24.1 | 14.4 |
| Summaries, as built | 46 | 21.7 | 19.7 |
| Summaries, + entry | 46 | 22.8 | 22.1 |

## Checks on my own conclusions

- **The mirror against a real run.** One real explore run, unpatched, on "nn0 strong". OLS, the shallow tree,
  the median regression and the baseline had the same Validation loss to 9 digits, and the pairs of columns that both runs
  tested had the same gains. Boosting differed (0.607 plain, against 0.590), because the real run has rote features
  on by default, so its trees also offered some other pairs and rules. It also dropped OLS, the shallow tree
  and the median regression in round 3, kept no pair, and missed a pair worth 15% of the variance.
- **"The pick is the baseline though the pair was given."** This looked like a bug. It wasn't: the joined product
  matched the planted one exactly, and OLS with it was better by 0.039 with an interval of -0.019 to 0.115. Round 3
  dropped it.
- **"Loose pairs harm most on a yes/no Target."** 5 of 8 picks named two to five false pairs, and 7 of 8 scored
  worse. The rest came from other lists being chosen. It is overfitting, not a script fault.

## What it means for the open tickets

**08, joins.** Build the join first; it is worth more than every search change together. Test the key and show it before
joining: a respelled key cost more than any search rule. Splitting a mixed dataset helped in 8 of 8, so the
question to the user is worth asking. Offer summaries as a *competing list*, not as a replacement for the last value,
because taking them all cost 3.25 points where the last value was what mattered.

**09, interactions.** Drop the main-effect rule. The scan and the lean fit aren't justified by the final model at
these sizes; the case for them is 02's, at 200 Predictors. The scan's p-value is still useful as a statement:
it was at most 0.05 in 191 of 192 joined tables with a pair and 3 of 48 without (0.02 to 0.17). Let pairs of categories
and filled values join the search, or the Report will name a kept pair that no model could use.

**10, proof.** Two different answers. For a *pair*, keep the proof: asking less harmed. For a *list*, the lower loss is
slightly better, or no worse. For *a model against the baseline*, keep the proof but change its measure to the mean miss
or log loss.

## Departures from the plan

- The noise follow-up and the split of round 3's gain by the gate were asked after reading the results.
- The verdict words follow the rule as written. "Summaries: not shown" hides a real split by kind, given above.
- The plan compared one real run with the mirror. It ran before the judged runs, on the tuning seed.

## What I could not determine

- **Whether competing lists of summaries work.** I compared all or none.
- **Skewed or heavy-tailed misses.** Every number Target had normal noise. There the mean miss is steadier than the
  median. With rare huge misses it may not be, so test that before changing round 3.
- **The gate and round 3 apart.** Both steadier readings also set the gate aside.
- **More than 46 Predictors, rows that share an upstream batch, and Targets of several classes.**
- **Small effects by kind.** 8 Studies a kind can't settle them. Only the pooled rows are judged.
- **Detecting the faults.** I repaired the key and split the processes knowing the truth. Whether 03's checks find
  them wasn't tested.
- **How real process data is shaped.** The size of every gain here follows from what I planted.

## To run it again

From `research/06/`, with the repo's folder on `PYTHONPATH`: `python run.py 2062 <records> 0 8`, then
`python summarize.py <records>`. The records (2.5 MB) aren't in git; `out_summary.md`, `out_followup.txt` and
`out_noise.jsonl` are. Python 3.13, numpy 2.1.3, scikit-learn 1.5.2, one thread, the Toolbox at `8ca6638`.

## The maintainer's checks

Run 2026-12-24, after the report, so exploratory.

- **The tables rebuild** from the 2,872 raw records, identical to `out_summary.md`. Two judged Studies run again
  gave the same 26 records exactly.
- **24 Studies on new seeds** (base 9091, 6 each of four kinds), last-value join. Mean excess loss, percent:

  | Kind | As built | No rule | + entry | + lower loss |
  |---|---|---|---|---|
  | nn0 | 5.37 | 4.10 | 3.98 | 4.33 |
  | nn0 strong | 7.57 | 2.67 | 2.67 | 3.09 |
  | small, pair alone | 7.19 | 3.68 | 3.68 | 3.61 |
  | pure noise | 0.16 | 0.16 | 0.16 | 0.16 |

  Dropping the rule repeats, with no false keep in the 6 noise Studies. The lower loss for lists doesn't: it is
  worse on two kinds and better on one.
- **Misses that aren't normal** (`06/tails.py`, records in `06/out_tails.jsonl`): t with 2.5 degrees of freedom, and
  a skewed lognormal, 20 Studies of each on three kinds, "+ entry" arm. The steadier round 3 with the gate set
  aside, against round 3 and the gate as built:

  | Kind, noise | Change, points | better, worse of 20 |
  |---|---|---|
  | nn0, heavy; nn0, skewed | 0.00; 0.00 | 0, 0; 0, 0 |
  | small, pair alone, heavy | -15.88 (-19.19 to -12.10) | 17, 0 |
  | small, pair alone, skewed | -17.50 (-22.23 to -12.13) | 15, 0 |
  | pure noise, heavy; skewed | 0.00; 0.00 | 0, 0; 0, 0 |

  It picked the baseline in all 40 noise Studies. So the open limit on heavy tails is answered for these two shapes.
- **Nearly all of that gain is the gate's.** The gate refused 32 of the 40 small planted Studies. With the gate alone
  set aside, round 3 as built left the baseline in 1 of 40; the mean miss left none.
- **01's overrule by a plain fit isn't enough.** It fired in 12 of those 32, and in 0 of the 184 judged Studies. In
  the other 20 no plain fit is shown to beat the baseline, but the search finds a model that is. 0.5's ticket 82
  builds this rule.

## The user's relay: a Node's prediction as the next Node's Predictor

Asked by the user on 2026-12-24. The plan is in `06/chain.py`, committed at `3e6ccf50` before the run; the records are
in `06/out_chain.jsonl`. 56 Studies on new seeds, 8 of each kind, one event a Unit, the pair between Receiving and
Baking. Every score is made on folds that left the row out. Mean excess loss, percent, and the share of the planted
pair that the pick's predictions carry:

| Kind | Own dataset | Relay | Raw columns | Raw and scores | Pair carried: relay | raw | both |
|---|---|---|---|---|---|---|---|
| nn0 | 10.55 | 7.27 | 4.71 | 5.04 | 0.00 | 0.39 | 0.32 |
| nn0 strong | 16.82 | 12.09 | 3.21 | 3.27 | 0.00 | 0.95 | 0.92 |
| nn1 | 15.21 | 6.76 | 4.82 | 4.66 | 0.19 | 0.44 | 0.37 |
| nn2 | 14.41 | 6.59 | 3.53 | 3.55 | 0.08 | 0.68 | 0.58 |
| ny0 | 11.42 | 6.64 | 2.93 | 3.21 | 0.00 | 0.84 | 0.73 |
| nn0 yes/no | 46.91 | 29.58 | 7.36 | 8.49 | 0.00 | 0.99 | 0.96 |
| none, strong mains | 26.31 | 8.82 | 7.99 | 7.61 | | | |

| Change | Number Target, planted (40) | Yes/no Target (8) | No interaction (8) |
|---|---|---|---|
| Relay over own dataset | -5.81 (-6.39 to -5.22) | -17.33 (-18.23 to -16.40) | -17.49 (-18.19 to -16.56) |
| Raw columns over relay | -4.03 (-4.61 to -3.45) | -22.21 (-23.45 to -21.17) | -0.82 (-2.58 to +1.34) |
| Scores added to raw columns | +0.11 (-0.29 to +0.51) | +1.12 (+0.42 to +2.13) | -0.38 (-1.63 to +0.77) |

- The relay carries main effects well, and nothing of a pair whose Predictors don't matter by themselves: the first
  Node's score can't hold what only a later Node gives meaning to.
- Raw columns beat it in 46 of 48 planted Studies and lost in none. The scores beside them add nothing shown, and
  cost a yes/no Target a little.
- Time: 40 seconds a table for raw columns against 23 for the relay, on a busy machine and without the relay's scores.
- Not tested: many more columns than 24, or datasets with different rows for one Unit, where a score's
  smallness could be worth more.

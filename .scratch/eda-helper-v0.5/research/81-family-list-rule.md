# 81: Which rule picks a Family's Predictor list

Research for [81](../issues/81-measuring-the-family-list-rule.md), on
`research/81-family-list-rule` from dev `8b59d26`. Nothing under `eda_helper/` changed. The code
and the trials (`trials.jsonl`, and `trials.csv` with what the judge reads) are in `research/81/`
on that branch. Judging seeds 1000 to 1019
were run once: 240 samples, and none failed.

## Decision

**Keep `paired`, 56's rule as merged.** By the ticket's rule, another rule replaces it only if its
mean is shown better, and none is. Over all 240 samples, each rule's pick loss less `paired`'s, in
units of a sample's standard error (below 0 is better than `paired`):

- `stand-in`: -0.002 (95% interval -0.006 to +0.000).
- `lowest`: -0.001 (-0.039 to +0.036).
- `both`: +0.005 (-0.035 to +0.046).

No rule loses more planted Leads than `paired`, so that condition decided nothing. `paired` isn't
shown worse than `stand-in`, so the ticket's fallback to `both` doesn't apply.

**Was the byte check's drop chance, or a cost?** No average cost to the pick was found. `paired`
and `stand-in` gave the same pick in 238 of 240 samples, one of the other two was better under each
rule, and the example Study's 80 picks were all the same.

The byte check's case is the same kind of event: on `order_value` the pick itself moved, from
`gradient_boosting (searched 2)` to `gradient_boosting (pruned)`, and its median miss on
Confirmation rose from 46.21 to 48.71. That is a real loss on that Study, about 1 of its standard
errors (read roughly from the reported interval, 41.64 to 50.29). Here such a change of pick was
rare, and the two seen were 0.45 and 0.02 of a standard error, one each way. So the case is best
read as a rare one, not as a sign of an average cost. Two changes are too few to say what a change
costs when it happens. That run also differed: its leaderboard had kNN and forests, it had a 4
minute budget and declared hypotheses, and it drew fewer resamples. Its Predictors were the same.

**This is not proof that the rules are equal.** `lowest` may be a little better on some data and a
little worse on other data:

- On `p_num`, the mean of `lowest` less `paired` is -0.079 (-0.174 to -0.0004, 40 samples). That
  interval only just clears 0: over 200 other resampling seeds its upper end ran from -0.003 to
  +0.002, and was below 0 in 69%. It is one of six sources, with no allowance for reading six.
- On `p_dup` and the example Study its mean is on the worse side, with intervals that include 0.

What `paired` does buy is steadier lists. Two halves of the seeds pick the same list in 50.0% of
120 pairs of samples (43.3 to 56.7), against 36.2% (30.8 to 41.7) under `lowest` and `both`. The
cost is a longer list: 15.6 Predictors on average against 14.1.

## Loss by source and rule

The number is the first rule's pick loss less the second's, so below 0 the first rule is better.
The loss is the median miss of a number Target, or the negative of a yes/no Target's AUC. It is
taken on 20,000 fresh rows for a planted source and on Confirmation for the example Study, then
divided by the standard error of `paired`'s pick's Confirmation loss. Each source has 20 seeds at
2,000 rows and 20 at 5,000. The example's sample is the mean of its two Targets. Every interval
resamples samples within each source, 10,000 times.

"Better by over 1" is the count of samples better by more than one standard error, then its share.

| Source | Rules | Samples | Mean difference (95%) | Better / same / worse | Better by over 1 | Worse by over 1 |
|---|---|---|---|---|---|---|
| all six | stand-in less paired | 240 | -0.002 (-0.006 to +0.000) | 1 / 238 / 1 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| all six | lowest less paired | 240 | -0.001 (-0.039 to +0.036) | 38 / 162 / 40 | 2: 0.8% (0.0 to 2.1) | 4: 1.7% (0.4 to 3.3) |
| all six | both less paired | 240 | +0.005 (-0.035 to +0.046) | 38 / 159 / 43 | 2: 0.8% (0.0 to 2.1) | 5: 2.1% (0.4 to 4.2) |
| p_num | stand-in less paired | 40 | +0.000 (+0.000 to +0.000) | 0 / 40 / 0 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| p_num | lowest less paired | 40 | -0.079 (-0.174 to -0.000) | 10 / 25 / 5 | 1: 2.5% (0.0 to 7.5) | 0: 0.0% (0.0 to 0.0) |
| p_num | both less paired | 40 | -0.078 (-0.172 to +0.001) | 9 / 26 / 5 | 1: 2.5% (0.0 to 7.5) | 0: 0.0% (0.0 to 0.0) |
| p_cls | stand-in less paired | 40 | -0.011 (-0.034 to +0.000) | 1 / 39 / 0 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| p_cls | lowest less paired | 40 | -0.022 (-0.087 to +0.040) | 9 / 24 / 7 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| p_cls | both less paired | 40 | +0.010 (-0.075 to +0.104) | 9 / 23 / 8 | 0: 0.0% (0.0 to 0.0) | 1: 2.5% (0.0 to 7.5) |
| p_dup | stand-in less paired | 40 | +0.001 (+0.000 to +0.002) | 0 / 39 / 1 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| p_dup | lowest less paired | 40 | +0.041 (-0.012 to +0.098) | 3 / 25 / 12 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| p_dup | both less paired | 40 | +0.061 (-0.012 to +0.140) | 3 / 23 / 14 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| s20 | stand-in less paired | 40 | +0.000 (+0.000 to +0.000) | 0 / 40 / 0 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| s20 | lowest less paired | 40 | +0.000 (+0.000 to +0.000) | 0 / 40 / 0 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| s20 | both less paired | 40 | +0.000 (+0.000 to +0.000) | 0 / 40 / 0 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| s35 | stand-in less paired | 40 | +0.000 (+0.000 to +0.000) | 0 / 40 / 0 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| s35 | lowest less paired | 40 | -0.019 (-0.057 to +0.000) | 2 / 38 / 0 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| s35 | both less paired | 40 | -0.019 (-0.057 to +0.000) | 2 / 38 / 0 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| example | stand-in less paired | 40 | +0.000 (+0.000 to +0.000) | 0 / 40 / 0 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| example | lowest less paired | 40 | +0.073 (-0.119 to +0.257) | 14 / 10 / 16 | 1: 2.5% (0.0 to 7.5) | 4: 10.0% (2.5 to 20.0) |
| example | both less paired | 40 | +0.053 (-0.142 to +0.241) | 15 / 9 / 16 | 1: 2.5% (0.0 to 7.5) | 4: 10.0% (2.5 to 20.0) |

The one comparison without `paired` that the decision could have needed:

| Source | Rules | Samples | Mean difference (95%) | Better / same / worse | Better by over 1 | Worse by over 1 |
|---|---|---|---|---|---|---|
| all six | both less stand-in | 240 | +0.006 (-0.034 to +0.048) | 38 / 159 / 43 | 2: 0.8% (0.0 to 2.1) | 5: 2.1% (0.4 to 4.2) |

An interval of 0 to 0 only says that no sample differed. With 0 of 40, a true share of up to about
9% could still give none (Wilson 95%).

The judge also printed two other readings of the loss. Neither changes the answer over all sources:

| Rules | Samples | Main | Confirmation only | In the difference's own error |
|---|---|---|---|---|
| stand-in less paired | 240 | -0.002 (-0.006 to +0.000) | -0.005 (-0.013 to +0.000) | -0.011 (-0.033 to +0.000) |
| lowest less paired | 240 | -0.001 (-0.039 to +0.036) | -0.009 (-0.061 to +0.042) | -0.031 (-0.103 to +0.039) |
| both less paired | 240 | +0.005 (-0.035 to +0.046) | +0.008 (-0.048 to +0.065) | -0.004 (-0.084 to +0.077) |

On `p_num` alone, `lowest` and `both` are better than `paired` on both of those readings, with
intervals clear of 0 (Confirmation only: `lowest` -0.195, -0.386 to -0.031; `both` -0.186, -0.380
to -0.023; 40 samples each).

## Beside the loss

A Lead is lost when the pick reads none of the Predictors that carry it. "Halves pick one list"
sets seed k of the first ten beside seed k of the last ten. "Fits made" are the search's, beyond the
plain fits.

| Source | Rule | Samples | Another model than paired | Another list than paired | Predictors read | Leads lost | Samples with every Lead kept | Halves pick one list, pairs: share | Fits made a Target |
|---|---|---|---|---|---|---|---|---|---|
| all six | stand-in | 240 | 0.4% (0.0 to 1.2) | 0.8% (0.0 to 2.1) | 15.4 (14.8 to 16.0) | 451 of 1240 | 62.5% (60.0 to 65.5) | 120: 50.0% (43.3 to 56.7) | 25.5 (24.4 to 26.6) |
| all six | paired | 240 | - | - | 15.6 (15.0 to 16.2) | 451 of 1240 | 62.5% (60.0 to 65.5) | 120: 50.0% (43.3 to 56.7) | 22.8 (21.9 to 23.8) |
| all six | lowest | 240 | 1.9% (0.6 to 3.5) | 26.2% (21.5 to 31.0) | 14.1 (13.4 to 14.9) | 445 of 1240 | 63.0% (60.5 to 66.0) | 120: 36.2% (30.8 to 41.7) | 22.2 (21.3 to 23.1) |
| all six | both | 240 | 1.9% (0.6 to 3.5) | 27.3% (22.5 to 31.9) | 14.2 (13.4 to 14.9) | 445 of 1240 | 63.0% (60.5 to 66.0) | 120: 36.2% (30.8 to 41.7) | 25.1 (24.0 to 26.2) |
| p_num | stand-in | 40 | 0.0% (0.0 to 0.0) | 0.0% (0.0 to 0.0) | 23.7 (22.1 to 24.8) | 6 of 240 | 97.5% (92.5 to 100.0) | 20: 15.0% (0.0 to 30.0) | 38.4 (37.4 to 39.4) |
| p_num | paired | 40 | - | - | 23.7 (22.1 to 24.8) | 6 of 240 | 97.5% (92.5 to 100.0) | 20: 15.0% (0.0 to 30.0) | 34.6 (33.5 to 35.7) |
| p_num | lowest | 40 | 0.0% (0.0 to 0.0) | 35.0% (20.0 to 50.0) | 21.9 (19.9 to 23.6) | 6 of 240 | 97.5% (92.5 to 100.0) | 20: 5.0% (0.0 to 15.0) | 33.4 (32.4 to 34.4) |
| p_num | both | 40 | 0.0% (0.0 to 0.0) | 32.5% (17.5 to 47.5) | 22.4 (20.5 to 23.9) | 6 of 240 | 97.5% (92.5 to 100.0) | 20: 5.0% (0.0 to 15.0) | 38.4 (36.9 to 39.8) |
| p_cls | stand-in | 40 | 0.0% (0.0 to 0.0) | 2.5% (0.0 to 7.5) | 23.7 (22.6 to 24.6) | 0 of 240 | 100.0% (100.0 to 100.0) | 20: 35.0% (15.0 to 55.0) | 35.9 (34.9 to 36.8) |
| p_cls | paired | 40 | - | - | 24.2 (23.7 to 24.7) | 0 of 240 | 100.0% (100.0 to 100.0) | 20: 35.0% (15.0 to 55.0) | 32.3 (31.2 to 33.3) |
| p_cls | lowest | 40 | 0.0% (0.0 to 0.0) | 40.0% (25.0 to 55.0) | 21.6 (19.4 to 23.4) | 0 of 240 | 100.0% (100.0 to 100.0) | 20: 10.0% (0.0 to 25.0) | 31.3 (30.3 to 32.2) |
| p_cls | both | 40 | 0.0% (0.0 to 0.0) | 42.5% (27.5 to 57.5) | 21.5 (19.4 to 23.4) | 0 of 240 | 100.0% (100.0 to 100.0) | 20: 10.0% (0.0 to 25.0) | 34.8 (33.2 to 36.2) |
| p_dup | stand-in | 40 | 2.5% (0.0 to 7.5) | 2.5% (0.0 to 7.5) | 25.4 (23.5 to 26.8) | 7 of 280 | 97.5% (92.5 to 100.0) | 20: 15.0% (0.0 to 30.0) | 37.5 (35.0 to 39.1) |
| p_dup | paired | 40 | - | - | 25.9 (24.2 to 27.1) | 7 of 280 | 97.5% (92.5 to 100.0) | 20: 15.0% (0.0 to 30.0) | 33.7 (31.4 to 35.4) |
| p_dup | lowest | 40 | 5.0% (0.0 to 12.5) | 37.5% (22.5 to 52.5) | 23.7 (21.8 to 25.3) | 7 of 280 | 97.5% (92.5 to 100.0) | 20: 10.0% (0.0 to 25.0) | 32.5 (30.3 to 34.0) |
| p_dup | both | 40 | 5.0% (0.0 to 12.5) | 42.5% (27.5 to 57.5) | 23.5 (21.6 to 25.1) | 7 of 280 | 97.5% (92.5 to 100.0) | 20: 10.0% (0.0 to 25.0) | 37.5 (34.7 to 39.6) |
| s20 | stand-in | 40 | 0.0% (0.0 to 0.0) | 0.0% (0.0 to 0.0) | 0.6 (0.0 to 1.7) | 234 of 240 | 2.5% (0.0 to 7.5) | 20: 95.0% (85.0 to 100.0) | 1.7 (0.0 to 4.3) |
| s20 | paired | 40 | - | - | 0.6 (0.0 to 1.7) | 234 of 240 | 2.5% (0.0 to 7.5) | 20: 95.0% (85.0 to 100.0) | 1.4 (0.0 to 3.6) |
| s20 | lowest | 40 | 0.0% (0.0 to 0.0) | 0.0% (0.0 to 0.0) | 0.6 (0.0 to 1.7) | 234 of 240 | 2.5% (0.0 to 7.5) | 20: 95.0% (85.0 to 100.0) | 1.4 (0.0 to 3.6) |
| s20 | both | 40 | 0.0% (0.0 to 0.0) | 0.0% (0.0 to 0.0) | 0.6 (0.0 to 1.7) | 234 of 240 | 2.5% (0.0 to 7.5) | 20: 95.0% (85.0 to 100.0) | 1.6 (0.0 to 4.2) |
| s35 | stand-in | 40 | 0.0% (0.0 to 0.0) | 0.0% (0.0 to 0.0) | 3.4 (1.1 to 6.2) | 204 of 240 | 15.0% (5.0 to 27.5) | 20: 70.0% (50.0 to 90.0) | 10.0 (5.3 to 15.3) |
| s35 | paired | 40 | - | - | 3.4 (1.1 to 6.2) | 204 of 240 | 15.0% (5.0 to 27.5) | 20: 70.0% (50.0 to 90.0) | 8.8 (4.6 to 13.4) |
| s35 | lowest | 40 | 2.5% (0.0 to 7.5) | 5.0% (0.0 to 12.5) | 3.9 (1.6 to 6.7) | 198 of 240 | 17.5% (7.5 to 30.0) | 20: 65.0% (45.0 to 85.0) | 8.6 (4.6 to 13.2) |
| s35 | both | 40 | 2.5% (0.0 to 7.5) | 5.0% (0.0 to 12.5) | 3.9 (1.6 to 6.7) | 198 of 240 | 17.5% (7.5 to 30.0) | 20: 65.0% (45.0 to 85.0) | 10.2 (5.4 to 15.7) |
| example | stand-in | 40 | 0.0% (0.0 to 0.0) | 0.0% (0.0 to 0.0) | 15.8 (15.1 to 16.4) | none planted | - | 20: 70.0% (55.0 to 85.0) | 29.4 (27.5 to 31.1) |
| example | paired | 40 | - | - | 15.8 (15.1 to 16.4) | none planted | - | 20: 70.0% (55.0 to 85.0) | 26.2 (24.4 to 27.8) |
| example | lowest | 40 | 3.8% (0.0 to 8.8) | 40.0% (30.0 to 50.0) | 13.2 (12.0 to 14.3) | none planted | - | 20: 32.5% (20.0 to 45.0) | 26.1 (24.2 to 27.7) |
| example | both | 40 | 3.8% (0.0 to 8.8) | 41.2% (31.2 to 51.2) | 13.0 (11.7 to 14.2) | none planted | - | 20: 32.5% (20.0 to 45.0) | 28.1 (26.1 to 30.0) |

- `lowest` and `both` lose 6 fewer Leads, all in one sample (`s35`, 5,000 rows, seed 1005). There
  `paired` picked the baseline, which reads nothing, and they picked a boosted model.
- Most lost Leads are on `s20` and `s35`, where most picks are the baseline under every rule.

How often a Family left the full list, over every Family that chose, which is why `paired` is so
close to `stand-in`:

| Rule | Families | On another list than the full | Share |
|---|---|---|---|
| paired | 740 | 16 | 2.2% |
| lowest | 740 | 395 | 53.4% |

These two shares are plain counts with no interval.

## Cuts made after judging

These were chosen after the results were read. They describe the run and decide nothing.

| Source | Rules | Samples | Mean difference (95%) | Better / same / worse | Better by over 1 | Worse by over 1 |
|---|---|---|---|---|---|---|
| search ran | stand-in less paired | 172 | -0.002 (-0.008 to +0.000) | 1 / 170 / 1 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| search ran | lowest less paired | 172 | -0.001 (-0.055 to +0.050) | 38 / 94 / 40 | 2: 1.2% (0.0 to 2.9) | 4: 2.3% (0.6 to 4.7) |
| search ran | both less paired | 172 | +0.006 (-0.051 to +0.062) | 38 / 91 / 43 | 2: 1.2% (0.0 to 2.9) | 5: 2.9% (0.6 to 5.8) |
| 2,000 rows | stand-in less paired | 120 | +0.000 (+0.000 to +0.001) | 0 / 119 / 1 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| 2,000 rows | lowest less paired | 120 | +0.002 (-0.066 to +0.066) | 16 / 84 / 20 | 2: 1.7% (0.0 to 4.2) | 3: 2.5% (0.0 to 5.0) |
| 2,000 rows | both less paired | 120 | +0.001 (-0.070 to +0.068) | 18 / 81 / 21 | 2: 1.7% (0.0 to 4.2) | 3: 2.5% (0.0 to 5.0) |
| 5,000 rows | stand-in less paired | 120 | -0.004 (-0.011 to +0.000) | 1 / 119 / 0 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| 5,000 rows | lowest less paired | 120 | -0.004 (-0.039 to +0.032) | 22 / 78 / 20 | 0: 0.0% (0.0 to 0.0) | 1: 0.8% (0.0 to 2.5) |
| 5,000 rows | both less paired | 120 | +0.009 (-0.031 to +0.051) | 20 / 78 / 22 | 0: 0.0% (0.0 to 0.0) | 2: 1.7% (0.0 to 4.2) |
| example, order_value | stand-in less paired | 40 | +0.000 (+0.000 to +0.000) | 0 / 40 / 0 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| example, order_value | lowest less paired | 40 | +0.235 (-0.018 to +0.515) | 10 / 15 / 15 | 2: 5.0% (0.0 to 12.5) | 4: 10.0% (2.5 to 20.0) |
| example, order_value | both less paired | 40 | +0.196 (-0.072 to +0.488) | 11 / 14 / 15 | 3: 7.5% (0.0 to 17.5) | 4: 10.0% (2.5 to 20.0) |
| example, late | stand-in less paired | 40 | +0.000 (+0.000 to +0.000) | 0 / 40 / 0 | 0: 0.0% (0.0 to 0.0) | 0: 0.0% (0.0 to 0.0) |
| example, late | lowest less paired | 40 | -0.090 (-0.295 to +0.081) | 6 / 30 / 4 | 2: 5.0% (0.0 to 12.5) | 1: 2.5% (0.0 to 7.5) |
| example, late | both less paired | 40 | -0.090 (-0.295 to +0.081) | 6 / 30 / 4 | 2: 5.0% (0.0 to 12.5) | 1: 2.5% (0.0 to 7.5) |

## What limits it

- **Only five models were searched:** boosted trees, a shallow tree, quantile regression, and
  `ols` or `logit`, the defaults. No kNN, forest or SVM ran, so nothing here speaks to their lists.
  A checker added kNN and forests on tuning seeds, where 5 Targets finished: `stand-in` and `paired`
  picked the same in all 5, and `lowest` was worse in 3 (by 0.06 to 0.21 of a standard error on
  Confirmation) and equal in 2. That is too few to show anything, and its output isn't on the
  branch.
- **Plain fits mute the rules.** A model's plain fits on the full and pruned lists are ranked under
  every rule. Of `paired`'s 195 picks other than the baseline on the 204 searched Targets, 32 are
  plain fits, and 15 of those read the pruned list although their Family kept the full one. The
  Toolbox works this way, so the effect on the pick is the right one to judge, but it is smaller
  than the effect on the searched fits alone.
- **`both` is a weak test of tuning two lists.** Its tuned candidates all read the lowest-loss
  list, and the other list gets one fit a model, at the defaults. Its pick's loss differs from
  `lowest`'s in 9 of 240 samples (mean +0.006, -0.009 to +0.022). Tuning on both lists wasn't
  measured.
- **Three sources share their random draws.** At one seed and row count, `p_num`, `s20` and `s35`
  have the same Predictors, parts and noise, and differ only in how strong the signal is. The
  intervals over all sources treat them as independent. Resampling the three together gives nearly
  the same: `stand-in` -0.006 to +0.000, `lowest` -0.040 to +0.036, `both` -0.037 to +0.044.
- **68 of the 240 samples could not tell the rules apart.** The Target gate refused the search
  there, so every rule gave the same plain fit: the baseline in 66, `quantile_median` in one on
  `s20` and `shallow_tree` in one on `s35`. They are 38 of 40 on `s20`, 29 of 40 on `s35` and 1 on
  `p_dup`. The gate also refused `late` in 8 of the example's 40 samples, whose `order_value` was
  searched. The 68 pull the means over all sources toward 0. On the 172 samples whose search ran, the means are
  nearly the same and the intervals wider (above), so the decision doesn't rest on them.
- **`paired` against `stand-in` rests on two samples.** Its narrow interval comes from 238 ties. It
  says the two rarely differ, not what happens when they do.
- **The example Study is noisy.** It has no fresh rows, so its loss is on its own small
  Confirmation part. Its intervals reach about 0.25 of a standard error, so a cost or a gain of
  that size there isn't ruled out.
- **Only the pick is judged.** A rule that ranks worse models second or third isn't caught.
- **The data are narrow.** Five sources share one planted design, no sample has more than about
  5,000 rows, and the example's sizes are near 2,000 and 5,000, not exact. With more rows the paired
  interval narrows, so `paired` may leave the full list more often than here.
- **"The same fits" is not exact.** `both` needs a second list fitted, at most one more fit a model.
  `stand-in` checks its runner-up lists as `d920f2a` did. The fits each made are in the table.
- **Choices the ticket left open** were fixed in the code before judging: the unit, one number for
  the example's two Targets, `lowest` and `both` also replacing kNN's own comparison of lists (which
  never came up, as no kNN was searched), and
  rejecting the Proposals that leave a Predictor out as a possible leak.

## What was changed after the judging run

- **One fix to `judge.py`.** It first stopped with a division by zero. On the example at 2,000
  rows, seed 1014, all four rules picked the same baseline for `late`, whose AUC never varies, so its
  standard error is 0. Equal losses now count as a difference of 0. A real difference over a
  standard error of 0 would still stop it. No other number depends on the fix.
- **`compact.py` and `tables.py` were added,** and `judge.py` reads the CSV. It gives the same
  results from the CSV as from the run's own file. `tables.py` adds intervals for the rates the
  judge printed without one. Its halves count an example pair once, so its share over all sources is
  50.0% of 120, where the judge prints 52.9% of 140 picks.
- **Two agents then checked the findings,** and both upheld the decision. They found two wrong
  statements, now corrected: that the byte check's case wasn't about a pick, and that all 68 samples
  without a search picked the baseline. The first four limits above were missing. `settle.py` prints
  their numbers, but for the checker's 5 Targets. The harness wasn't at fault, so no sample was run
  again, and the judge's output on the saved trials is the same as before.
- No rule, sample, seed, measure or decision was changed.

## To check it

From the branch, with the repo's interpreter:

    .venv/Scripts/python research/81/judge.py research/81/trials.csv
    .venv/Scripts/python research/81/tables.py research/81/trials.csv
    .venv/Scripts/python research/81/settle.py research/81/trials.jsonl

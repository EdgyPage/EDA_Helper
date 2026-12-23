# 53: Explore's rounds, their Run file rule, and the record of every Predictor removed

Type: task
Status: open
Blocked by: 27, 51, 52, 73, 76

## What to build

[D25](../decisions.md#d25---a-funnel-that-only-removes-and-a-shuffle-test-for-noise) and
[D27](../decisions.md#d27---removals-shorten-prediction-lists-the-record-keeps-every-predictor),
as [27](27-verifying-the-noise-funnel.md) verified them
([findings](../research/27-noise-funnel.md), part 3). A **result change**
([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): models that don't beat the
baseline get no importance intervals, prediction lists can shorten, and picks can move. It
is stated where the result is read and in `CHANGES.md`, and it opens the version item for
0.5.0 (D01).

Explore's search on each Target, after the gate (51), in rounds that only remove:

- **Round 1, the lists:** "full", "pruned", "elastic_net" and 52's screen options,
  deduplicated.
- **Round 2, the fits:** every model on every list, scored on Validation (the search as
  today, with 60's rule at the predictors stage).
- **Round 3, the models:** a model whose paired Validation interval against the baseline
  (baseline loss less the model's, on its best list) doesn't lie wholly above 0 is dropped:
  it is still shown on the leaderboard, with the reason, but gets no importance intervals
  and no Segment tables.
- **Round 4, the prediction lists (D27):** a Predictor whose importance interval holds 0 (low
  end <= 0) in every surviving model's best fit, **and that no screen kept**, leaves the
  prediction lists; back to round 2 on the shorter lists. The rounds stop when one removes
  nothing, or after 3 cycles. Without the "no screen kept" protection, 27 measured round 4
  losing planted Leads (every Lead kept in 0.72 of samples, below D25's 90%).
- **The record (D27):** a removed Predictor never leaves the record. Each Predictor that a
  round leaves out of the pick's list gets one class and its evidence, in the Report:
  - **noise:** no association with the Target on its own (the grid's test and mutual
    information's shuffle test both above their BH line) and no model relies on it;
  - **redundant, with which:** associated on its own, and a Predictor the pick reads
    correlates with it at |r| >= 0.8 (its near-copy is named, with r);
  - **interaction-only, with which:** no association on its own, and 50's shuffle test on
    its largest interaction information I(y; X, Y) - I(y; X) - I(y; Y) over every partner
    Y (quartile bins of the Training rows; at least 99 shuffles of X alone, the Target and every
    partner kept) gives p <= 0.05, BH over the Target's family; its partner is the Y that
    gives the largest value (named, with the value and p). Not the models' importance: that
    rule found the planted pair in 6 of 20. The raw test found it in 240 of 240 before BH.
    Use 50's `copies_for_family` for the Target's family of tests, so even a single
    discovery can reach the smallest BH cutoff. Check this on more than five Predictors;
  - **uncertain:** associated on its own, no near-copy kept, and not needed by the pick.
- **The Run file rule `rounds`:** `off` (today's single pass, no gate), `gate` (round 0
  only), `one` (rounds 0 to 3, one cycle: no round 4), `shrink` (rounds 0 to 4, at most
  `cap` cycles, 3 by default). A run repeats exactly from its seed at every level.
- **The Report section "What explore ruled out":** per Target, the gate's p; the models
  round 3 dropped and their intervals; each round's lists and sizes; every Predictor left
  out of the pick's list with its class and evidence.
- **D36:** One table per Target in Model selection, including kept Predictors. Distinguish
  association, contribution beyond other Predictors and model reliance. Link each to the
  supporting evidence. Never assign a list's gain to all its members. When evidence is
  missing, state what was unavailable. Do not infer noise from a missing measurement.

What 27 measured on a faithful, simplified mirror (planted scenarios, a near-copy pair, an
interaction-only pair, pure-noise Targets, and the orders data; 232 samples at 2k, 5k and
20k rows), against today's single pass:

| Level | Pick no worse on Confirmation (paired) | Every planted Lead kept in the pick's list | Importance intervals saved | Fits |
|---|---|---|---|---|
| `one` | 229/232 = 0.99 (0.96 to 1.00) | 121/126 = 0.96 (0.91 to 0.98) | 81% | 2,892 against 1,768 |
| `shrink` (round 4 protected) | 226/232 = 0.97 (0.94 to 0.99) | 116/126 = 0.92 (0.86 to 0.96) | 70% | 3,812 |
| round 4 unprotected (D25 as written) | 222/232 = 0.96 (0.92 to 0.98) | **91/126 = 0.72 (0.64 to 0.79)** | 71% | 4,202 |

`shrink`'s lists are shorter: the mixed design's pick reads a median 6 Predictors against
today's 21. On the three pure-noise Targets the funnel refuses at the gate or round 3 in 57 of
60 samples (`one`: 60 of 60), where today picks a non-baseline model in 48; spurious Leads (noise Predictors with
importance above 0 in the pick) fell from 14 to 2.

The record, on 160 samples of the protected rounds (findings, "The AutoML measurements"):

- Every planted Predictor was in the record, removed or not, in 160 of 160.
- A planted near-copy (a Celsius and Fahrenheit pair, or a 0.97 duplicate) was left out of
  the prediction list in 43 of 80 pairs, and classed redundant with its partner named in 43
  of 43.
- Noise Predictors left out were classed noise in 947 of 967 (with the interaction test,
  interaction-only in 0.044 of them, its stated rate).
- The interaction-only pair, with the test above, was classed interaction-only with the
  right partner in 19 of the 20 times it was left out.
- Relevant Predictors the pick does without, with no near-copy in it, are *uncertain*: 60 of
  156.

Whether each model keeps its own list is 56's.

**D33:** Default to `one`, including for a Run file without the setting. State the level in
the Run plan. Keep `shrink` available when shorter lists matter more to the analyst.

## Files

- `eda_helper/steps_explore.py` and `eda_helper/steps_explore_models.py`: the rounds, the
  rule, round 3's drop and round 4's shortening.
- `eda_helper/predictor_record.py` is 76's: call `predictor_record_of` with the grid's and mutual
  information's screens (52), the pick's list, the paired list comparisons and each model's
  importance. What is left here is handing it those and showing its record. Hand it only the models
  whose importance this ticket means to judge by: one that read a Predictor with no measured
  importance makes that Predictor uncertain, never noise. Round 3's dropped models get no
  importance intervals, so leave them out.
- The Run file's `rounds` rule and its check, Run plan, Dashboard and generated settings,
  the Model selection section, its table and links, and their tests. Coordinate the rule
  with 51 so a single setting controls the gate.
- `tests/toolbox/test_steps_explore_search.py`: every Predictor of the design is in the record at
  every level; `off` is byte-equal to today. The classes' own tests are 76's, in
  `tests/toolbox/test_predictor_record.py`.
- `CHANGES.md` (the line below) and this ticket. The Statistics guide entries "interaction
  information" and "redundant Predictor" are 76's.

## Done when

- The tests pass. The byte check runs against this ticket's base at `rounds: off` and shows
  every Workflow byte-equal; at the default level each difference is listed here.
- `CHANGES.md` carries the line below; the version item for 0.5.0 is opened for the user.
- The beginner reader has read the Report section, and its report is linked here.

`CHANGES.md` line:

- **Explore rules things out, and says why.** Explore now works in rounds that only remove:
  a Target with no relation, models no better than the median, and (at `rounds: shrink`)
  Predictors no model needs. Nothing leaves the Report: each Predictor left out of the
  chosen model is marked noise, redundant (with its near-copy), interaction-only (with its
  partner) or uncertain, with the evidence. Importance intervals are computed only for
  models that beat the median, which saves most of their time.

## Comments

- 2026-12-23, maintainer. 51's reader took the Run file's `rounds` for successive halving's rounds.
  When this ticket gives the rule its four values, say in the Dashboard, the Run plan and the
  guide that it is the search's rounds, and name halving's "halving rounds" beside it.

- 2026-12-23, maintainer: [76](76-the-predictor-record-module.md) builds `predictor_record.py`, its
  tests and its guide entries. This ticket keeps the rounds, the Run file's rule and the Report's
  section and table.
- 2026-12-23, maintainer: the default byte check's searched run is at `one` once this lands. Also run
  it at `rounds: off` and `gate` against the base, as Done when asks. `gate` keeps kNN's check (54);
  `off` skips it.
- 2026-12-23, from 76: the interaction test's cost is bounded in 76's module, so nothing is left to
  bound here. It reads at most 20,000 Training rows (a stated sample, whole Units kept together),
  and one matrix product counts a block of copies against every partner. With 40 of 50 number
  Predictors left out (799 copies each) it took 118 to 129 s on one core at the sample's size,
  measured once at 20,000 and once at 1,000,000 Training rows. The record's `most_information` is
  the scale to show beside each interaction information.
- 2026-12-23, maintainer. Built beside 78, which owns `run.py`, `workflows.py` and `checkpoints.py`:
  leave them alone unless a round needs its own saved piece, and say so here if it does. A row-loop
  test (`tests/repo/test_row_loops.py`) refuses a Python loop over rows.
- The record goes in the Report as one table a Target, collapsed past the length every long table
  collapses at, with its classes counted in a sentence above it.

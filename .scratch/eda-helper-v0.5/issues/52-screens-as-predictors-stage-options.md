# 52: Four Predictor screens, each an option of the predictors stage

Type: task
Status: open
Blocked by: 27, 50, 60, 69

## What to build

[D26](../decisions.md#d26---no-screen-is-assumed-every-one-is-measured-and-models-are-read-by-their-size),
as [27](27-verifying-the-noise-funnel.md) verified it
([findings](../research/27-noise-funnel.md), part 2). A **result change**
([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): the predictors stage has
more options, so its choice, and the searched models' Predictors, scores and picks, can move.
It is stated where the result is read and in `CHANGES.md`, and it opens the version item for
0.5.0 (D01).

Four screens, each found sound by 27 (false keeps on noise bounded), each run once per
Target on the Training rows, its survivors VIF-pruned at 10 (`collinearity`'s pruning, as
the "pruned" option is) and offered as one more option of the predictors stage beside
"full", "pruned" and "elastic_net". Identical lists are fitted once and carry every name
that made them. The stage's rule is 60's: "full" unless another list is shown better by
the paired Validation interval. Every list stays measured and reported.

| Option | What it keeps | Its test | Its cost a Target |
|---|---|---|---|
| `grid` | the test grid's one-Predictor tests, BH-adjusted p <= 0.05 | the grid's own | nothing new: the grid has run |
| `mutual_information` | mutual information of 10 equal-count bins against the Target | 50's shuffle test, one pooled null of 1,999 copies per bin shape (with a Unit key, one per Predictor), then BH | 1,999 re-scorings per shape, or per Predictor with a Unit key |
| `relief` | RReliefF: 500 query rows, 10 neighbours, Manhattan distance on scaled differences | 50's shuffle test, 999 copies of the fixed neighbour table, then BH | one neighbour search, 999 re-scorings |
| `stability` | stability selection: an L1 path (lasso, or L1 logistic for yes/no) over 12 penalties on 25 complementary half-sample pairs, kept where chosen in 75% | Meinshausen and Buhlmann's bound, q = floor(sqrt(0.5 p)), so the expected false keeps <= 1 | 50 L1 paths |

What 27 measured (planted sources and the orders data, 2k, 5k and 20k rows, 232 samples
past the screens):

- **False keeps.** On pure-noise Targets, any Predictor kept: grid 2/80, mutual information
  3/80, ReliefF 5/80 = 0.06 (0.03 to 0.14), stability 0/80. Beside real Predictors, the
  share of each noise Predictor kept: 0.019, 0.020, 0.004, 0.
- **Misses, the interaction pair named.** The grid and stability miss the interaction-only
  scenario `e_clear` in every sample; mutual information and ReliefF find it in every
  sample. Every screen misses the planted interaction-only pair (`i1`, `i2`, a product of
  signs) beside other real Predictors. ReliefF misses scenario `b`'s weak Leads, and
  stability most Leads of the mixed designs: they keep short lists.
- **Alone, no screen is safe as the only list:** the best full-list model refitted on a
  screen's survivors was no worse on Confirmation in 0.77 (grid), 0.87 (mutual
  information), 0.55 (ReliefF) and 0.49 (stability) of samples. As options beside "full",
  that is no harm: 60's rule keeps "full" unless a screen's list is shown better.
- **Searching over the screens** (D26's gain): a search restricted to one screen's option
  beside "full" and "pruned" was worse on Confirmation (paired) than the search over every
  option in 19 samples for the grid and stability alone, 5 for mutual information, 0 for
  ReliefF, and better in at most 1. The search's pick used each option: full 58, pruned 63,
  mutual information 53, grid 32, ReliefF 23, stability 12 (an option may carry several
  names).

**Not this ticket: shadow Predictors (Boruta's idea).** 27 found them unsound as written:
any Predictor kept on 11/80 noise Targets, 0.23 at 2k rows. A noise Predictor that happens
to relate to this sample's Target beats fresh shadows in every fit. Made sound by a Target
shuffle as its null, it may return as an option; that is new research.

## Files

- `eda_helper/steps_explore_models.py`: the options, their deduplication, and their place in
  the predictors stage's table.
- The Statistics guide: the entries for mutual information, ReliefF and stability selection
  each say "No Workflow runs it yet", which this ticket makes untrue.
- `CHANGES.md` (the line below), and this ticket.

## Done when

- The tests pass. The byte check runs against this ticket's base; each difference is in the
  predictors stage's table or a pick it moved, and the ticket lists them.
- `CHANGES.md` carries the line below; the version item for 0.5.0 is opened for the user.
- The beginner reader has read the new options' wording, and its report is linked here.

`CHANGES.md` line:

- **Four more Predictor lists are tried.** Explore's search now also tries the Predictors
  kept by four screens (one-Predictor tests, mutual information, ReliefF and stability
  selection), each with a stated chance of keeping noise. A list is used only where it is
  shown better on rows the models haven't seen.

## Comments

- 2026-12-22, maintainer: [69](69-the-screens-module.md) builds `screens.py`, its tests and its guide entries. This ticket keeps the rest: `screens.grid(rows, ranking)`, `mutual_information(rows)`, `relief(rows)` and `stability(rows)` each give a `Screen`, whose `kept` and `pruned` lists it offers.

- 2026-12-22, maintainer, from 69 ([its reader](../reports/69-beginner-reader.md)). Settled:
  stability selection reads a stated sample of at most 50,000 Training rows, as the elastic net
  does, and says so where the list is shown. A Target of three or more classes is read one class
  against the rest, and a half chooses a Predictor when any class's fit does. Still to write in
  the guide entries, now that a user meets them: how to read a ReliefF score for a number, and a
  negative one (stop 2); how few Predictors and how many rows make ReliefF miss one (3); what
  fits that didn't settle mean (9); that a screen's list is shown before and after VIF pruning
  with nothing to decide (14); and that the search tries every list and chooses by Validation (20).
- The byte check now includes an explore run with the guided search on.

- 2026-12-23, maintainer. Built beside 72, which owns `target_gate.py`, `shuffle_test.py` and the
  gate's functions in `steps_explore_models.py`. Leave those alone. State
  `Screen.unconverged_fits` where it isn't 0.

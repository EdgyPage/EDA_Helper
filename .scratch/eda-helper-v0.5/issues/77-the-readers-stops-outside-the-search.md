# 77: The beginner readers' stops outside the search

Type: task
Status: open
Blocked by: 74, 75

## What to build

The half of [66](66-the-beginner-readers-stops.md) that no open search ticket touches, split out by
the maintainer on 2026-12-23. 66's text and Comments say what each stop asks and link its report.
This ticket does these, and 66 keeps the rest:

1. **First, as its own behaviour-preserving commit:** one home beside `lineage.decision_in` for
   whether a Proposal is open (a missing or stale Decision leaves it open), used by both Run paths
   and the Report (66's Comment from 12's review).
2. **Effects**, from [74's reader](../reports/74-beginner-reader.md): stops 1, 2, 3, 5, 9 and 14, as
   66's Comment settles them. 3 is a new check on the Dashboard's graph page, with its test.
3. **Confirmation's caption**, from [75's reader](../reports/75-beginner-reader.md): stops 7 to 10.
4. **The Experiment Report's index** lists its checks before its effects. The stops of
   [09](../reports/09-beginner-reader.md), [10](../reports/10-beginner-reader.md) and
   [11](../reports/11-beginner-reader.md) in files this ticket owns.
5. **The shuffle test:** 50's stops 10 to 12 and its five over-claims, the source check 66's Comment
   gives in full, the shuffle inside Units (72's stop 9), and `ShuffleTest.sentence`: delete it if
   nothing calls it, or keep only the wording its callers use. The explanation of ties and rounding
   lives in the guide entry.
6. **Guide entries:** `leaderboard.md`, `random-forest.md`, `confidence-level.md` (61's exception),
   `leads.md`, `segment-error-measures.md`, `tree-on-errors-and-scan.md`, `segment-clusters.md`
   (63), `approximate-kernel-svm.md` (35 and 36), `robust-regression.md`, `ordered-logit.md`,
   `quantile-regression.md` and `elastic-net.md` (65's stops 2 and 4), `intrinsic-dimension.md` and
   `k-nearest-neighbours.md` (30's stops 8 and 10). Rebuild the guide.

A changed sentence never claims more than its evidence, and says less where a shorter one will do.

## Files

- `eda_helper/lineage.py`, `run.py`'s Proposal paths, the Report modules that ask whether a Proposal
  is open, the effects writers, `steps_explore_confirmation.py`'s caption, the Experiment Report's
  index, `shuffle_test.py`, the Dashboard's graph page, and the guide entries above, with their
  tests and generated files.
- Not `steps_explore_models.py`, `search.py`, `report_explore_leaderboards.py`,
  `report_explore_cards.py`, `run_plan.py`, `run_summary.py`, `target_gate.py`, `rules.json` or the
  guide's search and screen entries: other tickets own them. A stop that needs one stays with 66;
  say so in the table.
- `CHANGES.md` where a sentence a user sees changes meaning, and this ticket.

## Done when

- Each stop above is applied or answered here, in one table of every changed sentence, before and
  after, with the stop it answers, for the user's review.
- The byte check of the first commit is the same. After the last, each difference is wording, the
  index's order or the Dashboard's new check.
- The beginner reader has read the result, and its report is linked here.

## Comments

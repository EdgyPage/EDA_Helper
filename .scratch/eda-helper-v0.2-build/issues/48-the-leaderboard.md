# The leaderboard for every model choice

Type: task
Status: resolved
Blocked by: 11, 26, 28, G12, G13

## What to build

Round 9's Q8 (the user: "I don't want a scenario where I lose visibility on a whole family of
models that win slots 2-10 but slot 1 is a random overtuned different family of model by
coincidence"), which D10's Comments apply wherever a run chooses a model: in 0.2, explore's
chosen models per Target (here) and `suite.only: "best"` (ticket 30).

- **The leaderboard:** the Report shows the top `suite.leaderboard` candidates (10 by default,
  5 to 50; ticket 11's key) per Target, each with its Validation score and interval and its
  family (G12); every candidate in a Data packet table.
- **Each family's best:** beside it, the best candidate of each model family, so no family
  disappears behind one winner.
- **Ties:** every candidate whose interval overlaps the winner's is marked "tied with the
  winner", and the Report says so: "the top 6 are within each other's intervals; the
  Validation part can't rank them".
- **A lone winner:** where the winner's family holds no other slot in the top 10 and another
  family holds most of them, the Report says it plainly: "gradient boosting holds slots 2 to 9;
  the winner, a kNN, is the only one of its family in the top 10, and may be tuned to these
  rows."
- **Confirmation:** scored once for the winner and the best of each other family in the top 10
  (and the plain fit as G13 settles), all "Checked on Confirmation", on the same resamples. The
  winner stays the one chosen on Validation.

## Files

- `eda_helper/steps_explore.py` (the leaderboard Artifact, the Confirmation step's candidates),
  `eda_helper/report_explore.py`, `eda_helper/segments.py` (`best_models_of`, if the choice
  lives there)
- `docs/guide/leaderboard.md` (new)
- `tests/toolbox/test_steps_explore.py`, `test_report_explore.py`, `test_segments.py`

## Implements

Round 9's Q8 (`.scratch/eda-helper-v0.2/round-9.md`, "The user's answers so far") and its
amendment in D10's Comments.

## Done when

- On the example and on a planted case where one family holds slots 2 to 9, the leaderboard,
  each family's best, the tie marks and the lone-winner sentence show; the Report passes
  `report_checks`.
- Confirmation scores exactly the winner and each other family's best in the top 10, on one set
  of resamples (a test counts the resampling calls).
- Scaling: Confirmation's scoring doubling the candidates at most 2.5 times as long, its memory
  flat as candidates double.
- The sentences and the guide entry: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: `test_segments.py` pins the seam `segments.leaderboard_of(scores, *, size, yes_no)` (one view's Validation scores with `model` and `family` columns in; every candidate out, best first by `best_models_of`'s rule, with `slot`, `tied_with_winner` (interval overlaps the winner's), `family_best`, `checked_on_confirmation` (winner and each other family's best in the top `size`)), on the planted lone winner (`LONE_WINNER`: a kNN, boosted trees in slots 2 to 9) and a yes/no case; `test_steps_explore.py` pins the Artifact `table:leaderboard-<target>[-<class>]` per view on the example (every compared model, its family from `model_row`, the winner), and that the confirmation step calls `confirmation_scores_of` once per Target with exactly the checked candidates plus the best-models tables' Segment bests (the `explored` fixture now records the calls), plus two slow scaling tests on `confirmation_scores_of` as candidates double (4 to 8); `test_report_explore.py` pins the models part (leaderboard cited, "each family's best", `#guide-leaderboard`) and, through a planted leaderboard Artifact rendered alone (the Report must not look its models up elsewhere), the tie marks and sentence, the lone-winner sentence, and showing only the Run file's `suite.leaderboard` slots.
- Implement phase: `segments.leaderboard_of` ranks a view's candidates by `_ranking_key_of` (the one rule `best_models_of` uses; a tie goes to the first in the scores), marks `tied_with_winner` (the leading measure's interval overlaps the winner's; the winner's own row is never marked), `family_best` (wherever it ranks) and `checked_on_confirmation` (each family's best within the top `size`, so the winner and each other family's best). explore's models step writes `table:leaderboard-<target>[-<class>]` per view (every compared model, family from `model_row`, the leading and tie-breaking measures with their intervals, n the Validation rows), since a change to `suite.leaderboard` reruns from that step; the confirmation step scores each view's checked candidates plus the best-models tables' Segment bests in its one `confirmation_scores_of` call, its caption saying so. The Report's models part shows, per view after the scores table, the top `suite.leaderboard` slots and each family's best as tables (marks "winner", "tied with the winner", "Checked on Confirmation"), the ties sentence (non-contiguous ties get "The winner and the N models marked tied with the winner are within its interval; ..."), and the lone-winner sentence where the winner's family holds no other top slot and one family holds more than half of them (its slots as "slots a to b", or listed when not contiguous); `docs/guide/leaderboard.md` is new, `Source checked: no` (sources not read first-hand). Left open: the Report links `#guide-leaderboard`, which `report_checks` refuses until `eda_helper/guide.html` is rebuilt (not this ticket's job), so 4 tests of `test_report_explore.py` (the example's honesty check, the hostile level, the planted lone winner, the five slots) fail until then; with the page rebuilt locally (then restored) all of `test_report_explore.py` passes. The Confirmation part still draws histograms and confusion matrices only for the Segment bests (`_chosen_models_of`); the other checked candidates' details are in the Data packet. For CHANGES.md: explore's Report shows each Target's leaderboard (top 10 by default, `suite.leaderboard`), each family's best, the ties and a lone winner; the Confirmation part also checks each other family's best in the top slots.
- Fix phase: blocked. The 6 failing `test_report_explore.py` tests all fail only on `#guide-leaderboard`, which the Report's Methods appendix reads from the generated `eda_helper/guide.html`; rebuilding it (`tools/build_guide.py`) is outside Files, and the map's Notes give that job to 49, 26, 33 and 47 only.
- Review fixes: the leading and tie-breaking measures have one function, `segments.ranking_measures_of(yes_no)`, and their rule in words one, `segments.ranking_rule_of(yes_no)`, beside `_ranking_key_of`, which reads them. `leaderboard_of`, the models step and the Report all use them, and `LEADERBOARD_MEASURES` and `LEADERBOARD_RULES` (dicts keyed by a bool) are gone. The slot count is read once, by `steps_explore.leaderboard_slots_of(run_file)`. The models step builds its view labels with an `if`, not `or`, so no comprehension shadows the loop variable. `_confirmation_of` reads each label's leaderboard and best-models table in one loop. The Report's names are clearer: `cited`, `after_citation`, `family_bests`, `marks` and `leading`.
- Review, declined (Standards 5, memory and loops over a count): the new loops step over models (a summary table whose rows are a count, which the standard allows) and over a Target's classes, the views the models part already draws its figures and tables for. Each leaderboard part holds at most `suite.leaderboard` (at most 50) slots plus one row per family, so its size doesn't grow with the rows. The doubling test on the Confirmation's candidates is the tests phase's two slow scaling tests.
- Review, declined (Data Clumps: target, view, label, yes_no, size): the Report already bundles a view's label, `yes_no` and wording in `_View`. In the models step, `size` is now one argument and `yes_no` is derived from `rows`. A new record type for what's left would be shallower than the code it replaces.
- Review, answered (Spec, the plain fit): G13 recommends that in 0.2 every candidate is already a plain fit (no search or augmentation), so Confirmation scores the winner and the best of each other family in the top slots; the plain fit joins with 0.3's search.
- Review, answered (Spec, the tie-breaker's interval not on the page): the page shows the leading measure's interval, which decides the ties. The tie-breaker and its interval are in the Data packet table, as the spec's "every candidate in a Data packet table" asks.
- Review, open (Spec, done-when): `report_checks` still refuses `#guide-leaderboard` in 6 `test_report_explore.py` tests until `eda_helper/guide.html` is rebuilt, which is outside Files. The Implement phase's "4" was written before the Fix phase counted 6. The beginner reader's read and Status are the maintainer's steps.
- **Beginner reader** (opus): [report](../reports/48-beginner-reader.md), saved verbatim but for its local path, written as `<scratchpad>`. Fixed, wording only: the Report's leaderboard no longer says "table" twice before its chip, says what a family is ("the kind of model it is"), and says the checked models are scored on the Confirmation part and marked "Checked on Confirmation" rather than capitalising the mark mid-sentence (stops 1, 4, 7); the calibration in the ranking rule is "nearest 0 (the share of yes less the mean chance)", in `segments.ranking_rule_of` and the guide (stop 11); the Data packet caption counts the top slots that exist (stop 5); the Confirmation caption and explore's module docstring call its models "checked", not "chosen" (stop 4); the guide says 5 to 50 runs with no warning and outside that the Run file warns (stop 12); `leaderboard_of`'s docstring says "Added to `scores`' columns" (stop 16). Left for the user, since each changes what a line claims or what the Toolbox does: "within each other's intervals" and "can't rank them" (stops 3 and the claims list), "may be tuned to these rows" (stop 10), both the ticket's own wording; full and pruned fits each taking a slot, so the lone-winner sentence rarely fires (stop 2); the baseline as a family, and identical tables where every model is its own family (stop 6); each Confirmation name's role (stop 4); column headers, units and digits (stops 8, 9); the guide's effect size with no gap between winner and runner-up, what to do when Confirmation disagrees, "fair", and the by-chance claim (stops 13, 14 and the claims list); `CONTEXT.md` defining family and "a chosen model" (stops 4, 7, outside Files); the dead `#guide-leaderboard` link until `guide.html` is rebuilt (stop 15).
- Finish phase: not committed. With `--full`, both Confirmation scaling tests pass and `test_segments.py` passes; the same 6 `test_report_explore.py` tests still fail, each only on `report_checks` refusing `#guide-leaderboard` until `eda_helper/guide.html` is rebuilt (outside Files).
- Maintainer: the guide page was rebuilt at the merge of dev (ac42a00), which clears the 6 `report_checks` failures. `leaderboard_slots_of` moved to `segments` beside `leaderboard_of`, since a public function of a steps file counts as a step; the leaderboard opening joins its sentences with `" ".join` (the one way). Six new scaling tests marked `scaling`. The plain suite passes; with `--full`, `test_segments`, `test_steps_explore`, `test_report_explore` and `test_end_to_end` pass.

### Rows for the one-function table

| A view's leaderboard: every candidate best first, its ties with the winner, each family's best, and the ones the Confirmation part checks | `segments.leaderboard_of` (48) |
| The measures a model is ranked by when choosing the best (the leading one, then its tie-breaker), and that rule in words | `segments.ranking_measures_of`, `segments.ranking_rule_of` (48) |
| How many leaderboard slots the Run file's `suite.leaderboard` names | `segments.leaderboard_slots_of` (48) |

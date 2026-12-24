# 56: Each Family keeps one Predictor list where Validation shows it

Type: task
Status: resolved
Blocked by: 27, 53, 60

## What to build

[D27](../decisions.md#d27---removals-shorten-prediction-lists-the-record-keeps-every-predictor)
left the choice of Predictor lists open until [27](27-verifying-the-noise-funnel.md)
compared shared and individual lists
([findings](../research/27-noise-funnel.md), "The AutoML measurements", 1). A **result
change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): a model's
Predictors, scores and the pick can move. It is stated where the result is read and in
`CHANGES.md`, and it opens the version item for 0.5.0 (D01).

The search currently takes its choices from two stand-ins, one for tree Families and one for
the others. D31 and D35 settle the change. In round 2 of 53, use the actual Family in the
Model library. Compare its best fit on each list by Validation loss, including its best on
the full list. Change lists only when 60's paired interval of full less best lies wholly
above zero. Use 60's fallback and warning for missing evidence. All unpinned Family members
share the choice. Honour pinned choices and keep the evidence for unscorable fits. Use
the winning list consistently for ranking, subsequent rounds, Model cards and predictions.
The leaderboard names the Family's list and the fits that decided it.

What 27 measured was a proxy, one list per named model against a single shared list, on
160 samples. It used raw Validation loss. It did not test D35 or 60's paired rule.

- The same pick as one shared list in 143; worse on Confirmation (paired) in 0/160 (0.00 to
  0.02); better in 7/160 = 0.04 (0.02 to 0.09), 6 of them on the orders' late flag.
- Each model keeps what suits it: boosting the long list, kNN and the linear models 2 to 6
  Predictors.
- Fits: none more in the rounds. Against today's stand-in design it would double them
  (2,588 against 1,287), so it is not worth building without 53.

The user chose separate lists per family in D31. Use the fits already made in the rounds.

## Files

- `eda_helper/steps_explore_models.py`, `eda_helper/search.py` and the writers of the
  leaderboard and its Report text. Reuse the fits and paired comparison in 53 and 60.
- `tests/toolbox/test_steps_explore_search.py` and `test_search.py`: a short linear relation
  among noise, two Families that prefer different lists, two models in one Family that
  disagree, a tie, a pin, and a failed fit. Check that the Family choice costs no new fit.
- `CHANGES.md` (the line below), and this ticket.

## Done when

- The tests pass; the byte check's differences are each in a model's list or a pick it
  moved, listed here.
- `CHANGES.md` carries the line below; the version item for 0.5.0 is opened for the user.
- The beginner reader has read the leaderboard's wording, and its report is linked here.

`CHANGES.md` line:

- **Models in a Family share a Predictor list.** A Family switches lists when its best fit
  on another list clearly beats its best fit on the full list on Validation rows.

## Comments

- 2026-12-23, maintainer. Built beside 62 and 79. 62 owns importance, `understanding.py`,
  `model_cards.py`'s importances and `report_explore_cards.py`'s importance table; 79 owns
  `intervals.py`. kNN already compares its own lists (30): say how a Family of its own reads there,
  and keep one path, not two.
- Tests phase. The seams: `search.run_search` with two new optional arguments (`test_search.py`,
  the section "Each Family's one Predictor list", from
  `test_a_family_s_best_fits_choose_one_list_for_all_its_models`) and `steps_explore_models.models`
  (`test_steps_explore_search.py`, the section of the same name, from
  `test_each_family_reads_the_one_list_its_own_fits_show_better`). Every one fails for the missing
  behaviour. Pinned:
  - `family_fits(family, choices)` gives the scored fits already made of the Family's unpinned
    models (`choices` by model), each a `StageTrial` with the model in `stand_in`.
    `compare_family(family, full, alternative)` gives the paired gain of two of them, as
    `compare_lists` does. Both run after the stages and before the halving, which gets the
    Family's list for each of its unpinned models.
  - The stage `family_predictors` holds the trials by model, and the choices and comparisons by
    Family. Its reason names the Family and both models. It is read back on resume until a trial
    changes.
  - A Family fitted on no other list keeps the full one, whatever the tree stand-in chose: that
    fit isn't its own, and fitting more would break "no new fit".
  - Given `family_fits`, no runner-up check changes a model's list, since the Family shares it.
    The interactions' check stays.
  - kNN's own comparison (30) is the neighbours Family's, so `family_fits` isn't asked for it.
  - The leaderboard gains `family_list` and `family_list_decided_by` (each deciding model with its
    list). The Report shows the second and the reason; a searched card gives the Family's reason.
- Tests phase, for the builder: only `ols` and `gradient_boosting` stage fits (the Target type's
  stand-ins) reach elastic net's and the screens' lists, so a Family without a stand-in chooses
  between "full" and "pruned". The runner-up docstring, 60's and 53's tests of a stand-in's own
  comparison and the kNN card's "later check of runner-up choices" sentence need reading again.
  Not tested: stage fits past 50,000 Training rows read a sample, so they and the plain fits
  aren't fitted on the same rows; and the Families' lists at `shrink`'s later cycles.
- Implement phase. `search.run_search` ends its stages with `family_predictors` (`_family_stages`),
  and the models step gives it the plain fits and the stand-ins' predictors-stage fits. Choices the
  ticket left open:
  - `run_search` also takes `keep_stages`, which hands the stand-ins' stages to `family_fits`, so a
    resumed search reads their losses back in place of fitting again.
  - The Family's comparison isn't made where the full list's best loss is as small. A card then says
    its Family kept the full list, where the search compared any lists at all.
  - The Families' comparisons aren't in the record of every Predictor, since two models can have
    made the two fits, and have no rows in the stages table.
  - Past 50,000 Training rows a stand-in's stage fits read a sample and the plain fits every row.
    They are compared as they are, which favours the full list. In a later `shrink` cycle only
    the stand-ins have fits on the shorter lists, so a Family without one searched keeps the full.
  - The runner-up check of a list no longer runs (removed in the review fixes below).
- Implement phase, tests changed: `test_a_pinned_model_keeps_its_list_where_its_family_changes_to_another`
  (the tests phase's) now sets `rounds: off`. Its assertions are as written, but round 3 dropped the
  pinned model on those 60 rows, and a dropped fit isn't saved for them to read.
  `test_a_list_clearly_better_on_paired_validation_rows_is_chosen` reads the first two comparisons,
  as the Families' reasons follow them.
- Implement phase, outside Files: `eda_helper/records.py`'s `StageComparison` docstring names a Family.
- Fix phase. `test_the_path_holds_each_stage_s_trials_with_intervals_and_each_stand_in_s_choice`
  (older than this ticket) now expects the stages table to hold every stage but
  `family_predictors`, which makes no fit and whose deciding fits the leaderboard names.
  `test_retained_evidence_growth[proposals]` failed on a wall-clock ratio (2.62 against 2.5) beside
  parallel workers. It passes when run without them, and the ticket doesn't touch
  `checkpoints.py`: nothing changed for it.
- Review fixes, made:
  - The runner-up check covers only interactions: the Predictor list's, and kNN's own branch of it,
    are gone. In `test_search.py`, five older tests count one check a model in place of two, and
    `test_the_runner_up_check_can_still_take_the_list_the_stage_left` is removed with its behaviour.
  - `_family_gain` reads one scan of the plain fits and a plain lookup of the earlier stages'
    choices. `_family_choices` is `_family_stage_result`. The comparison's helpers name
    `chosen_for` and `decider`, and the callback types are aliases (`PairedGain`, `FamilyFits`,
    `FamilyComparison`). `StageTrial`'s and `StageComparison`'s docstrings (`records.py`, outside
    Files) say what `stand_in` holds.
  - A card tells a Family that had no other list to compare from one whose other lists did no
    better. The leaderboard's sentence says what happens with one scored fit. It, and a card past
    50,000 Training rows, say the sampled stage fits favour the full list.
  - Growth: `test_each_family_s_list_costs_at_most_one_comparison` counts the comparisons, and
    `test_the_families_lists_scale_with_families_and_keep_the_peak_nearly_flat` doubles the
    Families from 8 to 16 on 250,000 rows: 1.69 times as long (bound 2.5), its peak within the
    flat bound. Scans of the plain fits step over a few fits a model, never rows.
- Review fixes, declined:
  - Renaming the `stand_in` fields: they are saved in Checkpoints and read by the tests phase's tests.
  - Dropping the unused `family` argument, or joining `family_fits` and `compare_family` in one
    object: the tests phase pinned both signatures.
  - A Family without a stand-in can't take elastic net's or a screen's list: the ticket asks for no
    new fit, and none was made there. More fits are the user's to decide.
  - Keeping kNN's runner-up list check: the ticket asks for one path, and kNN's own comparison is it.
  - Plain fits keep their own lists and stay ranked: they are the baseline the search is judged
    against, made before it, and the leaderboard says so.
  - The byte check, the beginner reader and the ticket's status are the finish phase's.
- Wording phase. The beginner reader's report is
  [reports/56-beginner-reader.md](../reports/56-beginner-reader.md), saved verbatim but for its
  local paths, written `<user folder>` and `<scratchpad>`. By its stop numbers:
  - Fixed: 1 and 2 (the predictors table's caption says a frozen list serves only the stand-in's
    later stages, the Family's list comes after, and the plain fit can score differently); 3 (the
    column is named only on a board that has it); 6 and 7 (the paragraph gives the rule and where
    the comparison is); 8 ("one of each" spelled out); 9 (a blank cell explained); 11 (the rule no
    longer names the stage); 15.
  - Left for the user, as the fix changes a claim: 4 and 5, 14 (the ticket's own line), and the
    sentences the report says claim more than their numbers.
  - Left: 8's note on small runs and 13's missing losses need data the text isn't given; 12's
    version notes state the result change, as D07 asks; 16's field name was declined above; 10 is
    in `docs/guide/guided-search.md` and `leaderboard.md`, outside Files.
  - Test added: `test_the_leaderboard_names_the_family_s_list_column_only_where_it_has_one`.
- Fix phase, after the wording. The leaderboards' module had grown past `report_history.py`, so the
  size bar let it in. The sentence on the Families' lists moved to `steps_explore_models.py`, as
  `family_lists_sentence`, beside the writer of the columns it reads. Its text is unchanged, and
  its test calls it there.
- Finish phase. The version item for 0.5.0 needs no opening: `eda_helper/version.txt` already
  reads 0.5.0. The byte check compares commits, so its result follows this ticket's commit.
- Finish phase, the byte check:
  [d920f2a against 3d44ce6](../../byte-check/d920f2a-3d44ce6.md), 292 of 3,009 files differ, all in
  the searched explore run. The other six Workflows and the explore run without a search are
  byte-equal. Both commits were built again to compare the leaderboards, Confirmation scores and
  winner checks in full, and samples of the cards, curves and Segments. Every model on both
  boards keeps its scores. The differences follow from the lists:
  - `order_value`, boosted trees and forests: the tree stand-in's `mutual_information` list is no
    longer used (boosted trees keep `full`, forests take `pruned`). `gradient_boosting
    (searched 2)` and `random_forest (searched 2)` go, so the board has 24 models, not 26.
    **The pick moves** from `gradient_boosting (searched 2)` to `gradient_boosting (pruned)`:
    median miss 44.65 to 45.33 on Validation, 46.21 to 48.71 on Confirmation.
  - `late`, boosted trees: the `grid` list is no longer used (the Family keeps `full`), so
    `gradient_boosting (searched 1)` goes and the board has 4 models, not 5. The pick, `logit
    (full)`, stays. The Family's best AUC goes from 0.627 to 0.604 on Validation, and from 0.616
    to 0.589 on Confirmation.
  - `knn (searched 3)` is now `knn (searched 2)`: the same list and scores, renumbered.
  - `priority`'s own files are equal.
  - What reads the board follows: the winner's curves, checks and intervals, the Segments of the
    models now compared, the record of every Predictor, the ruled-out and search profiles, and
    201 claims, not 228. The other cards lose the dropped lists, and searched cards give the
    Family's reason (new text). The leaderboards gain the two `family_list` columns.
  - For the user: on this one small example, both dropped boosting lists scored better on
    Validation and on Confirmation than the fit that replaced them. Neither Validation gain was
    shown by the paired interval, so the rule works as written; the case shows its cost.

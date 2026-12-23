# 62: Permutation importance for the Leaderboard's models and D27's classes

Type: task
Status: resolved
Blocked by: 61, 27, 53

## What to build

[D29](../decisions.md#d29---06s-choices-importance-segment-tables-the-budget-convergence).
Permutation importance is measured for the Leaderboard's models and for any other fit D27's
classes need (27's task tickets say which); every other Model card says importance wasn't
measured for it and why. 05: the Leaderboard's 10 slots hold about half of importance's time.
A result change (D07).

## Files

- `eda_helper/understanding.py`, `eda_helper/steps_explore_models.py`, 53's Predictor record,
  `eda_helper/model_cards.py`, the importance table and Model card Report writers.
- `tests/toolbox/test_understanding.py`, `test_steps_explore_search.py`, the Model card and
  Report tests, `CHANGES.md` and this ticket.

## Done when

- No fit outside the Leaderboard and D27's needs is measured; each such card says so.
- Use the union of eligible displayed slots over the Target's views and surviving fits
  needed for 53's record and shortening. A model dropped in round 3 stays visible but gets
  no interval. Measure each required fit once. Check the Model card cannot silently compute
  importance again when deliberately omitted, and that D36 distinguishes missing evidence.
- The byte check lists every difference; the scaling test for the models step runs.

## Comments

- Maintainer. When you add the "not measured, and why" state, save the reason in one place
  for refused and unmeasured fits alike. `model_cards._importances_json` now copies a
  refusal into `importances.sentences`, which the Report never reads, since it returns on
  the card's `refusal` first. Drop that copy and the test that pins it.
- Maintainer. In `report_explore_cards.py`, read `importances["measure"]` and
  `importances["resamples"]` directly. Delete the branches for a card without them, the
  test lines in `test_report_explore.py` that remove a key, and the fallback to
  `entry["predictor"]` in `_importance_table`. They serve cards from an earlier Toolbox
  version, and those never reach the Report: a Checkpoint's fingerprint includes the
  version. 61's Comments asked for them, so say why they went in 61 too.

- 2026-12-23, maintainer. Built beside 56 and 79. In `steps_explore_models.py` change only what
  measures importance and what decides which fits it is measured for. 56 owns the search's choice of
  lists, `search.py` and the leaderboard's writer.
- Tests phase. The seams are `steps_explore_models.models` (`test_steps_explore_search.py`, the
  section "Which fits' permutation importance is measured"), `model_cards.model_card_of`
  (`test_a_card_told_why_importance_was_not_measured_never_measures_it`),
  `report_explore_cards.card_html` (`test_a_card_whose_importance_was_left_out_says_why_...`) and
  `predictor_record_of` (`test_an_omitted_measurement_is_told_from_one_with_no_interval`). Pinned:
  `model_card_of` takes `not_measured="why"` beside `refusal`, and the card saves either reason once,
  in `importances["not_measured"]`, a key a measured card lacks. So the card's top-level `refusal`
  goes, and it needs another way to say a refused fit wasn't saved, which the Report still says for
  that fit alone. `test_the_shorter_lists_measure_no_fit_twice` passes already: it guards `shrink`.
- Tests phase, edits to older tests: the pin on the refusal's copy in `sentences` went, three
  assertions read the reason from its one place, and the lines that deleted `resamples` went.
- Tests phase, not settled: at `shrink` a fit can be measured in one cycle, then lose its rank to a
  shorter list's fit or be dropped in the next. Its card then gets a `refusal` and hides the
  measurement, so "not measured" would be untrue of it. No test holds what the card says.
- Implement phase. Built: `_model_evidence_of` measures the models in the slots the Report shows on
  any of the Target's leaderboards, beside the fits the rounds measured (round 4's and the record's);
  every other card gets `not_measured`. A refused or ruled-out fit's card has `not_saved` in place of
  `refusal`. Left open by the tests: a fit measured in one cycle at `shrink` and ruled out later keeps
  its measurement on its card, its reason first in `sentences`, and a dropped model's reason then
  doesn't say it has no importance intervals. A family's best below the slots isn't measured.
- Implement phase, a tests-phase helper corrected: `assert_importance_only_for` compared a card's
  `model` (the row, "ols") with fit names ("ols (full)"), so no measured card could match. It now
  finds each card by its id. That mismatch had also made its "a fit outside the slots" check pass
  where the study has none (the record's test, where each model has one fit), so that check went;
  the other two tests that use the helper each read a left-out card by name.
- Implement phase, why the older-card branches in `report_explore_cards.py` went (61 asked for them):
  a Checkpoint's fingerprint includes the Toolbox version, so a card from an earlier version never
  reaches the Report.
- Implement phase, older expectations: two Report tests on the small example no longer expect a
  table on every card. Outside Files: `test_steps_explore_features.py`'s scaling test calls
  `_model_evidence_of` with its new arguments, and with `refusals`, which it already lacked.
- Implement phase, seen but not changed: the Confirmation map's winner on a Target of several classes
  is picked by whole-Target log loss, so it could be a plain fit outside every class's slots. It then
  reads its first Predictors in fitted order, as it did for a card with no table.
- Fix phase. `test_later_steps_read_twice_the_fits_...` failed once beside 6 parallel workers (2.63x) and
  passes alone (1.76x, bound 2.5x). The ticket changes nothing it times, so nothing was changed for it.
- Review fixes. A model dropped at `shrink` after an earlier cycle measured it now shows no importance
  table: `_rounds_of` leaves its measurement out, and its reason says so. This makes the Run plan's
  and the guide's `shrink` text true as written, and replaces what "Left open by the tests" says above. A fit
  ruled out only because it reads a removed Predictor keeps its table. `_model_evidence_of` is now
  `_measure_model_evidence`, since it fills `importances`; `test_steps_explore_features.py` follows.
  `CHANGES.md` now states the change to a several-class Target's Confirmation groups.
- Review, declined: one function for "the slots the Report shows" belongs in `segments.py`, with the
  leaderboard's writer as its other caller; neither is in Files, and 56 owns the writer.
- Review, declined: folding `model_card_of`'s two reasons into one; the tests phase pinned both
  arguments, a fit has only one of them, and the only caller passes one.
- Review, declined: restoring `assert left_out`; the record's study has no left-out fit, and the
  helper's other two callers each read a left-out card by name, which fails if there is none.
- Review, left for others, outside Files: `copilot/19-a-model-card.md` R3 still names `refusal`, the
  guide's Permutation importance entry still says every scored fit is measured, and 61's Comments
  don't yet say why the older-card branches went. The byte check compares commits, so it runs once
  this is committed, and its result goes in the Answer.
- Review fixes, scaling. `test_the_models_step_evidence_scales_as_the_model_list_doubles` (4 to 8 fits,
  every one shown and measured) took 2.00x, bound 2.5x; its peak memory stayed flat (8.5 to 9.2 MB).
- 2026-12-23, wording phase. The beginner reader's report is
  [reports/62-beginner-reader.md](../reports/62-beginner-reader.md), saved verbatim but for its
  worktree path, written `<user folder>`. Fixed: stops 6 and 8 (`CHANGES.md`), 11's pronouns and 13,
  and in part 1 ("its Model card leaves that measurement out") and 10 ("This fit reads").
  - 11's "was measured, but without an interval" isn't used: the same sentence covers a Predictor
    measured only with its cluster.
  - Left for the user, since each changes a claim: the rest of 1 and 10, and 2, 7, 9, 12 and 14.
    Outside Files: 3, 4 and 5.

- 2026-12-23, maintainer, the byte check, `d920f2a` against `0960725`
  ([result](../../byte-check/d920f2a-0960725.md)): 40 of 2,966 files differ, 19 Model cards, each in
  the run's packet and its Report's, and the two Library pages that show them. No score, rank, Lead or
  Confirmation file differs. The card's sentence now gives the slot limit and how to have the model
  measured; the Copilot file on Model cards and the guide entry are corrected.

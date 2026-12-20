# 28: A search candidate whose chances are missing is skipped, not a stop

Type: task
Status: open
Blocked by: -

## What to build

Seen in passing by [16](16-verifying-one-rung-when-the-rungs-coincide.md) (its
[findings](../research/16-one-rung.md)), not yet checked in a whole run: on scikit-learn's
wine data, multinomial logit fits but predicts missing chances for some Validation rows, and
the search's loss raises a refusal instead of returning None, so it may stop the models step
instead of skipping that one candidate. First reproduce it with a failing test (a small
class Target where one candidate predicts a missing chance). If it reproduces, the search
skips that candidate, scored as not fitted, and the search's path says why; any other
candidate and every pick stay as they are. If it does not reproduce through explore, close
this ticket with the test and the reason.

## Files

- `eda_helper/search.py` and `eda_helper/halving.py`, where the loss is asked; `eda_helper/steps_explore_models.py`, `eda_helper/suite_models.py` and `eda_helper/segments.py` as the maintainer's answer says.
- `tests/toolbox/test_steps_explore_search.py` (or the halving's test file).
- This ticket.

## Done when

- The failing test reproduces it, then passes; or the ticket says why it can't happen.
- The byte check against the base shows every Workflow the same (the example Study has no
  such candidate).

## Comments

- Tests phase: `test_a_search_fit_that_predicts_missing_chances_is_skipped_not_a_stop` in
  `tests/toolbox/test_steps_explore_search.py`, through the models step (`searched`) on a
  three-class Target, with every multinomial Logit fit the search makes (list "search")
  predicting missing chances. It reproduces the stop: the stage stand-in's loss
  (`steps_explore_models._loss_of`, by `_stage_loss` from `search.run_search`) refuses
  ("A Segment's error measures are measured on complete rows..."). It pins: the step finishes,
  the plain fit stays ranked, the stand-in's missing trial is dropped from the stages table,
  the tree stand-in's trials and the baseline's row match an unpatched run, and the path's
  Artifacts say "multinomial" and "missing". Note for the builder: the loss is asked in
  `eda_helper/steps_explore_models.py` (`_loss_of`), not in this ticket's Files.
- Seen while reproducing, outside this ticket: on a three-class Target `staff` sorts exactly,
  the real multinomial Logit predicts missing chances for every row, and the plain fit's own
  scoring (`suite_models.validation_scores_of`, then `segments._check_rows`) stops the models
  step with the same refusal, search off or on. That's the maintainer's to ticket.
- Implement phase: `search._StageFits.trial_fields` and `halving._RungFits.score_of`, where the
  loss is asked, now catch a `Refused` from the scoring and skip that one fit as not scored, its
  Checkpoint keeping the refusal, and the skip's warning ends "Its scoring said: <refusal>". The
  stop is gone (with warnings allowed, every other assertion of the test passes), but the test
  still fails twice over: the skip warns (the suite fails on a warning) and the path Artifacts
  don't carry the reason. Both need `eda_helper/steps_explore_models.py`, outside Files: route
  the skip warnings `_searched_with_budget` catches into the path (as it does `past_budget`)
  rather than re-emitting them, and show them in `_search_path_artifacts`; or `_loss_of` returns
  None on missing predictions and the path records the skip there. Left for the maintainer.
- Fix phase: blocked. The test is right (a skip nobody reads must reach the path, not a stray warning), and both what's left (stop `_searched_with_budget` re-emitting the skip's warning, and carry its reason into `_search_path_artifacts`) need `eda_helper/steps_explore_models.py`, outside Files; Files cannot reach the path's Artifacts, whose text that module alone writes.
- Review fixes phase: Standards 1, 2 and the `said` name: the skip warning's ending is one
  function, `halving.scoring_note`, which `search` imports (same layer, no cycle), written as
  an `if`. Standards 3: `score_of` is `score_and_refusal_of`. Standards 4: the Checkpoint's
  `refusal` key is added by a plain `if`. Standards 5 needs nothing. Declined: a record for
  `(score, refusal)` and the `"refusal"` key, since the trial dict and the Checkpoint payload
  are saved JSON shapes, which the standards let stay dicts.
- Rows for the one-function table: "End a skipped fit's warning with what its refused scoring
  said" - `halving.scoring_note`.
- Spec (a) and (c), the path's reason, the stray warning and the red test: not fixed, still
  blocked; both need `eda_helper/steps_explore_models.py` (`_searched_with_budget`,
  `_search_path_artifacts`), outside Files, for the maintainer to add to scope. The byte check
  waits on that. Spec (b): the stored refusal and the warning's ending serve the path's reason,
  and old Checkpoints read as "" (kept); the beginner reader runs on the wording at finish.
- Wording phase: the beginner reader's report is
  [reports/28-beginner-reader.md](../reports/28-beginner-reader.md) (its header's worktree path
  written with `<user folder>`, since git holds no local path). Fixed: stop 4, the search
  warning now reads "with option off at the rote features stage"; stop 5, the ending is "The
  Validation scoring was refused: <refusal>", naming no ambiguous "it". Left for the user: stops
  1 to 3 (the refusal's own text, in `eda_helper/segments.py`, outside Files), stop 6 (score vs
  usable loss across the two warnings), stop 7 (the path's reason, still blocked on
  `eda_helper/steps_explore_models.py`) and stop 8 ("stated operations", not new).
- Finish phase: not committed. The suite still fails on
  `test_a_search_fit_that_predicts_missing_chances_is_skipped_not_a_stop` (the skip's stray
  warning, and the path's Artifacts lacking the reason); the ticket stays open until the
  maintainer adds `eda_helper/steps_explore_models.py` to Files. The byte check is not yet run.
- 2026-12-20, maintainer, answering the build's questions:
  - **Files add** `eda_helper/steps_explore_models.py` (`_searched_with_budget` sends the
    skip's warning into the search's path as it does `past_budget`; `_search_path_artifacts`
    shows its reason) and `eda_helper/suite_models.py` with `eda_helper/segments.py` for the
    second case below.
  - **The second case is this ticket's too**: a plain multinomial Logit on a three-class
    Target that the Predictors sort exactly predicts missing chances for every row, and its
    own scoring (`validation_scores_of`, then `segments._check_rows`) stops the models step,
    search on or off. Such a fit is recorded as refused, with its reason on its leaderboard
    row and Model card, and every other model goes on. One way for both cases: one
    function says whether a fit's predicted chances are usable, and the search and the
    leaderboard both ask it.
  - **Wording**: the refusal names what happened in plain words ("this model predicted no
    chance for some rows, so it can't be scored; it is left out"), and both warnings use one
    word, "score". "Stated operations" stays as it is (not this ticket's).

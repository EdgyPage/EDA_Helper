# 28: A search candidate whose chances are missing is skipped, not a stop

Type: task
Status: resolved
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
- `eda_helper/model_cards.py`, `eda_helper/report_explore_leaderboards.py` and
  `eda_helper/steps_explore_interactions.py` for refusal evidence and interaction ranking.
- `eda_helper/report_explore_cards.py` and `report_explore_models.py` where their text
  describes a fit whose Validation scoring was refused.
- `eda_helper/steps_explore_model_rows.py` for replay of kept fits, and the generated
  `eda_helper/guide.html` fingerprint of its sources.
- `tests/toolbox/test_steps_explore_search.py`, `test_halving.py` and `test_report_explore.py`
  for the refusal, the pick and the Report's counts.
- `tests/toolbox/end_to_end.py` for the elapsed time of earlier sittings shown on
  Explore's Report. Use the timing comparison shared with 21.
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
  function, now `suite_models.scoring_note`, shared by search and halving, written as
  an `if`. Standards 3: `score_of` is `score_and_refusal_of`. Standards 4: the Checkpoint's
  `refusal` key is added by a plain `if`. Standards 5 needs nothing. Declined: a record for
  `(score, refusal)` and the `"refusal"` key, since the trial dict and the Checkpoint payload
  are saved JSON shapes, which the standards let stay dicts.
- Rows for the one-function table

  | Task | Function |
  | --- | --- |
  | End a skipped fit's warning with the reason for the refusal | `suite_models.scoring_note` (0.5's 28) |
  | Check predicted chances for missing values | `suite_models.chance_refusal_of` (0.5's 28) |
  | Keep only fits usable on Validation | `steps_explore_models._without_refusals` (0.5's 28) |
  | Read only ranked rows from a Leaderboard | `report_explore_leaderboards._ranked_rows_of` (0.5's 28) |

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
- Tests phase, widened scope. `test_a_plain_fit_with_missing_chances_is_refused_while_other_models_score` runs the models step on three classes sorted exactly by `staff`. Search off stops in `validation_scores_of`, search on in `_seed_plain_losses`. It checks the reason on each class's leaderboard and the Model card, exclusion from Confirmation, and scores for the baseline and shallow tree. `test_a_search_fit_that_predicts_missing_chances_is_skipped_not_a_stop` also checks that the path explains the missing chances.
- Implement phase, widened scope. In `eda_helper/`, `suite_models.py`'s `chance_refusal_of`
  checks every class for nonfinite chances and supplies the one reason. `search.py` and
  `halving.py` preserve that reason in Checkpoints and leave unrelated refusals alone.
  `steps_explore_models.py` carries skipped fits into the search path, keeps refused plain
  fits below the ranked rows without a slot and excludes them from saved models and replay
  for Segments and Confirmation. `report_explore_leaderboards.py` and `model_cards.py` show
  the reason. `steps_explore_interactions.py` skips such fits when ranking for interactions.
- `tests/toolbox/test_steps_explore_search.py` adds
  `test_a_missing_chance_excludes_a_fit_from_interactions_segments_and_confirmation`. A
  single missing chance stopped the ranking for a saved interaction before the fix. The
  three targeted tests now pass in all four cases.
- Suite fix 1. Moved `SkippedFitWarning` and `scoring_note` beside `ScoreRefusal` in
  `suite_models.py` so search and halving can share them without search importing halving.
  Both failing checks and the four missing-chance cases passed.
- Regenerated `eda_helper/guide.html` with `tools/build_guide.py`. Only the sources fingerprint changed because it includes `suite_models.py`.
- Review fixes, widened scope. The maintainer added `steps_explore_model_rows.py`,
  `test_halving.py` and `test_report_explore.py` to Files. Regenerated the guide fingerprint
  again for the change to `suite_models.py`.
- **Spec (c)**. A round-two refusal used to leave the round-one winner eligible ahead of
  the other setting. Halving now removes the refused setting from the scores it returns.
  The two-setting test also checks Checkpoint replay and the existing fallback to an earlier
  score when the later score is unavailable without a refusal. Spec (a), (b) and (d) found
  no other gaps, extra changes or loosened tests.
- **Standards 1**. Count candidates as they enter each round, independently of the scores
  kept for ranking. The path now counts a first-round refusal and the last round of a
  later refusal. It keeps the reasons. When a fit was skipped the Report distinguishes
  attempts from scores and the stage captions describe the options shown. The wording
  stays the same for searches without skips.
- **Standards 2**. Measured peak bytes with `tracemalloc` after making the inputs.
  With one NaN at the end of a float64 chance matrix, `chance_refusal_of("categorical", ...)`
  peaked at 25,490 bytes for 4,096 rows × 4 classes and 41,874 for either 8,192 × 4 or
  4,096 × 8. The check scans each chance once and adds one temporary boolean per chance.
  The new scaling test uses 422 Validation rows, three classes and a baseline. After a
  warm-up, `validation_scores_of` peaked at 326,347 bytes for two refused fits and 325,608
  for 16. Work repeats per model. Only the reasons accumulate, with predictions kept just
  for the baseline. Run `-m pytest --full -n 0 -p no:cacheprovider` on
  `tests/toolbox/test_steps_explore_search.py::test_validation_keeps_reasons_without_each_refused_models_predictions`.
- **Standards 3**. Segments and Confirmation used to fit a refused plain tree once each.
  The replay plan now skips the exact model and Predictor list before fitting. The fit
  counter saw zero repeats. General reuse remains with ticket 24.
- **Standards 4 and 5**. Corrected the one-function rows above and renamed the test's
  `said` to `search_path_text`. The Model card's empty and measured importance records
  now both come from `model_cards._importances_json`.
- Maintainer. Correct the messages about refused fits where the new cases arise.
  Keep the existing wording on ordinary runs and leave the older "stated operations"
  phrase alone as previously agreed. Take the new reader's guide and `run.model()`
  corrections to 66's before-and-after table for the user.
- Review verification. Nine focused cases passed, including the rendered Report,
  plus the separate peak-memory test. Ruff passed on the edited Python files and
  `git diff --check 91da10e` found no whitespace errors.
- Wording phase, widened scope. The [second beginner reader's report](../reports/28-beginner-reader.md#beginner-reader-report-for-ticket-28)
  follows the first report in the same file.
  - Stop 1. The warning now says that a later refusal rules out that candidate and
    discards its earlier score. A missing score without a refusal keeps the earlier score.
  - Stop 2. The stage warning limits the skip to one stand-in. The shared reason names
    the fit with a missing predicted chance, so it also fits a runner-up comparison.
    The search path explains that the plain fit can still rank on its own score.
  - Stop 3 and the claim about every model being scored. The comparison now explains
    which fits it leaves out. A refused plain fit has no rank. Its Model card says
    permutation importance was never measured and the run did not save it for prediction.
  - Stop 4. When the search skips a fit, the path names the measure. For a Target of
    classes the search uses log loss across all classes and each leaderboard uses the
    AUC for its class. The wording on ordinary runs stays the same.
  - Stop 5. The maintainer left "stated operations" as it was.
- For [66](66-the-beginner-readers-stops.md)'s before-and-after table, qualify the
  earlier-score rule in `docs/guide/successive-halving.md` for a refusal and the
  one-candidate claim in `docs/guide/guided-search.md` for a model with no eligible
  candidate. Explain in `docs/guide/permutation-importance.md` that a refused fit
  has a card without measured importance and in `eda_helper/run.py` that
  `run.model()` cannot load a refused fit.
- Regenerated `eda_helper/guide.html` after the refusal wording in `suite_models.py`
  changed its source fingerprint.
- Wording verification. The three-class Report test first failed on the missing
  search measure, and the replay test on the warning omitting the earlier score.
  Both now pass. Fourteen focused cases passed with `-n 0 -p no:cacheprovider`,
  including the ordinary Report, the guide fingerprint and a runner-up check.
- Suite fix 2. The row-loop check flagged `itertuples()` in the leaderboard.
  Pandas now combines the model and refusal columns for the unranked fits.
  The Report still escapes each sentence in leaderboard order. The row-loop
  test and Ruff passed.
- Suite fix 3. The resumed and uninterrupted Explore Reports showed 33 and 31
  seconds for earlier sittings. In `tests/toolbox/end_to_end.py`, separate runs
  now compare that preview sentence with only its duration set aside. Rebuilding
  the same run still compares its step times and checks each publication's
  metrics separately with the fix from 21. Both failing Explore cases passed
  with `--full -n 0 -p no:cacheprovider -v -rfE` in 28 minutes 56 seconds.
  Ruff passed on the helper.

## Answer

Both stops reproduced on three classes. A missing predicted chance in a search
trial now rules out that fit and the path explains why. A refusal in a later
round also removes the candidate's earlier score. A plain fit can still rank
on its own score. When its own chances are missing, its Leaderboard row and
Model card give the reason. The other models continue. The refused fit has
no rank, importance measurement or saved model for prediction.

- The nearby checks passed after focused reruns. The standard run had 10,136
  passes and seven skips. Its one failure, the row-loop check, passed after
  the fix. The slow tests near the change and the full Explore checks had
  22 passes and one skip. Both failures passed on rerun after the separate
  earlier-sittings comparison fix in `281ae5e`. The scaling check passed at
  two and 16 refused fits on 422 Validation rows, as measured above.
- The [first reader pass](../reports/28-beginner-reader.md) and
  [second reader pass](../reports/28-beginner-reader.md#beginner-reader-report-for-ticket-28)
  informed the wording changes above. The guide and `run.model()` wording goes
  to [66](66-the-beginner-readers-stops.md) for review.
- The [D08 byte check](../../byte-check/91da10e-38d109c.md) compared `91da10e`
  with `38d109c`. Across the seven Workflows, all 1,964 files matched after
  removing per-run noise. The example Study had no such refusal.

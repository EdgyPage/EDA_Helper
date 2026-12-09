# The guided search in explore's models step

Type: task
Status: resolved
Blocked by: 10, 11, 12, 16, 17, 23, 24, 29, 36, G4, G5 (37 dropped by the user, 2026-12-09: after explore's split it shared only the models step's module; built beside 35 and 37, merged by hand)

Blocked by 37 for `steps_explore.py` and `report_explore.py`.

## What to build

D25, D23, D22 and D24 wired: `suite.search` runs 17's engine over every variant 0.3 built.

- **The setting** (D25 Q1, G4): "off" is the plain fit only; "default" the guided search at the
  default budget; "overnight" at the overnight budget, with G4's additions. `suite.pin` fixes a
  model's choices and that model skips every stage.
- **The stages' options**, handed to 17's engine (D25 Q2):
  1. fills (29);
  2. rote features, on or off as a block per column type (07 to 09, as G5 settles);
  3. interactions: none, the top 10 or the top 25 (28's kept ones, as G5 settles);
  4. Predictor lists: full, pruned, elastic net's or the Markov blanket (12), each with or
     without its reduction (24), and target encoding at 50 levels or at 10 (08);
  5. class balance, for a class Target whose smallest class is under 20% (11): none, balanced
     weights with the prior shift, or the rare-class sample; SMOTE only when named;
  6. every model the run may fit, over its settings' ranges, by 23's halving.
- **The plain fit** is always fitted beside; the coefficients the Report reads come from it
  (D23 Q22, D01 Q30). Chances are repaired after reweighting and checked, the calibration
  chart showing both curves (10). `suite.fit_weights` and row selection when named (11, with
  34's unusual rows).
- **The leaderboard** (D25 Q8, v02b-48) over the search's candidates: the top
  `suite.leaderboard`, each with its Validation score and interval, family and stage choices;
  each family's best; candidates tied with the winner and "the top 6 are within each other's
  intervals; the Validation part can't rank them"; the lone-winner sentence; every candidate in
  a Data packet table.
- **Confirmation** (D25 Q8, reading R7): scored once for the winner, the best of each other
  family in the top 10 and the plain fit, all "Checked on Confirmation", on the same Unit
  resamples, so differences have paired intervals; where the winner's gain over the plain fit
  has an interval that includes 0, "the search's gain wasn't confirmed: the plain fit does
  about as well on the Confirmation part". The winner stays the one chosen on Validation.
- **Real rows only** (D23 Q22): every n, test and interval counts real rows.

## Files

- `eda_helper/steps_explore.py`, `eda_helper/report_explore.py`, `eda_helper/suite_models.py`,
  `eda_helper/segments.py` (`best_models_of`, if the choice lives there)
- `tests/toolbox/test_steps_explore.py`, `test_report_explore.py`, `test_suite_models.py`,
  `test_segments.py`
- `docs/guide/leaderboard.md` (the plain fit and the stage choices)

## Implements

D25 Q1, Q2, Q8; D23 Q20, Q21, Q22; D22; D24; D10's Comments (the leaderboard rule); D01 Q27,
Q30; G4, G5.

## Done when

- On the example at "off" and at "default", the Report passes `report_checks`.
- A planted variant that helps wins and is confirmed; a planted lone winner gets its sentence.
- A planted SMOTE run counts real rows only in every n.
- Confirmation scores exactly the winner, each other family's best in the top 10 and the plain
  fit, on one set of resamples (a test counts the resampling calls).
- Scaling along candidates; memory flat as candidates double.
- `--full` (run time, memory and Report size). The sentences and the guide entry: the beginner
  reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **Cluster mean candidates (handoff from 24).** The fit averages Training groups with at
  least two number Predictors. Mixed, categorical and singleton groups keep their columns.
  A cluster-mean fit with empty `components` is the original Predictor list and adds no
  distinct search candidate.

- **Named oversampling decisions (2026-12-07).** Let Validation choose the
  oversampling ratio and the SMOTE same-class neighbor count within the search's
  stated-cost budget. Restrict neighbor counts to the support available in the
  real Training rows. The Validation choice supersedes the earlier selection of
  up to five neighbors. For a categorical SMOTE-NC vote tied for first, keep the
  source row's category if it is among the tied categories. Otherwise break the
  tie using the seed. Ticket 11's helpers take these choices explicitly. Ticket
  38 owns the candidate settings and selection.

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).

- 2026-12-08, maintainer: 36 built the Search plan in `run_plan.py`, but explore's Run plan step
  doesn't read `suite.search` or `suite.budget` (workflows.py), so a real run never shows it.
  Adding them there means editing the budget reopens the Run plan Decision, which
  `test_each_new_key_restarts_at_the_first_step_that_needs_it` pins to the models step today.
  Decide which when wiring the search: let the plan read them and update that test, or pass
  the plan the settings another way.

- 2026-12-09, maintainer: the explore split (0.4's 01) moved these files' code to
  `steps_explore_<step>.py` and `report_explore_<group>.py`; the search lives in the models
  step's modules. The Run plan's reads of `suite.search` and `suite.budget` (the note above) go to
  0.4's 03, which owns `workflows.py` and runs beside this ticket: don't edit `workflows.py`.

- 2026-12-09, tests phase: `test_steps_explore.py`'s "The guided search" section pins the models
  step (`steps_explore_models.models`, chained through Segments and `confirmation` on
  `interaction_study` and a rare-class study): the leaderboard gains `plain_fit` and a column
  per `search.stage_options_of` stage, "off" ranks plain fits only, a planted interaction wins
  and is confirmed (`table:search-gain-<target>`: `winner`, `plain_fit`, `gain`, `gain_low`,
  `gain_high`, larger better), Confirmation checks the best plain fit in its one call, a pin
  skips the stages, a SMOTE pin counts real rows only, and two slow candidate-doubling scaling
  and memory tests (budget read as fits); `test_segments.py` pins `leaderboard_of` checking the
  best plain fit wherever it ranks; `test_suite_models.py` pins `suite_models.search_gain_of(
  scores, winner, plain, target_type)`, paired on the Confirmation ranking draws;
  `test_report_explore.py` pins the "wasn't confirmed" sentence in the Confirmation part, the
  leaderboard's stage-choice columns and plain-fit mark, and (slow) the example at "off". "The
  plain fit" in Confirmation is read as the best plain-fit row on Validation (what "off" would
  choose). `_rote_feature_inputs` gained a `kinds` override for the boolean Target.

- 2026-12-09, implement phase: built the search in `steps_explore_models.py` (`_with_search`):
  each plain-fit model, and each pinned model even if `suite.only` leaves it out, goes through
  `search.run_search`: stand-in stages, then `halving` within `suite.budget` read as fits of each
  model at its defaults (no seconds per operation is read yet), then runner-up checks. Each
  model's best candidate joins the board as "<model> (searched N)", with `plain_fit` and one
  column per stage. `setup["search"]` saves what the later steps replay. Added
  `suite_models.fitting_rows_of`, `search_gain_of` and `ModelScores.level`. The best plain fit
  is checked in `segments.leaderboard_of`. Confirmation writes `table:search-gain-<target>`
  (number and yes/no Targets only), which the Report's sentence reads. Choices this phase made
  (the ticket left them open, review them): interactions are the screen's Proposals not
  rejected, numeric outputs only; rote features "on"/"off" is the plain fit's made columns with
  or without them (proposed features aren't made); elastic net's list is the plain elastic net's
  nonzero terms; the blanket list, the fills stage, reduction and encoding aren't searched (an
  unfittable pin warns); class balance offers only `suite.add`'s oversampling (fits read no
  weights, so balanced weights and the rare-class sample aren't offered), with SMOTE run as
  SMOTE-NC on lists holding a category, 5 neighbours at most, ratio 1; there is no chance repair
  after oversampling; no Checkpoints; coefficient, tree and learning-curve tables come from the
  plain fits only; `profile:models` n is now the real Training rows. Repeated fits are cached
  within a search: halving's rounds on the same rows, the plain fits, and each model's best
  fit. Open for the next phase: every explore run now does the default search (60 fits per
  Target on a first run), and again at each models-step rerun after an interaction Decision.
  On this heavily loaded machine that was about 8 minutes a round, and the example fixture
  didn't finish within 45 minutes. So `test_report_explore.py` (3 new tests) and most of
  `test_steps_explore.py` haven't been run. The 6 new search step tests, `test_segments.py`,
  `test_suite_models.py` and `tests/repo/test_standard.py` pass. Other tests' expectations,
  such as fit counts and model names, may need updating. The fixtures may need a small
  `suite.budget` or "off" where the search isn't under test: that is the maintainer's call.

- 2026-12-09, fix phase: code fixes: rote features "off" is offered only where a Predictor is
  left without them, and a list that held only rote features (elastic net's can) reads every
  Predictor offered but them under "off", so no stand-in is fitted on none (that raised "has
  no Validation score ... elastic_net"). A searched quantile model saves its terms and
  coefficients in `setup["search"]`, and the later steps rebuild it from them, not fit it
  again (`suite_models._quantile_model_of` is now public, `quantile_model_of`). Test fixes:
  `with_search_gain` gave `ArtifactData` no `caption`, which it requires (the tests phase's
  helper was wrong); the permutation-sharing test counts each ols fit's shuffles, as the
  search adds an ols fit; the model-curves test and the quantile-count models step run at
  "off" (a search drops the unused Predictor; the later steps still replay the searched
  quantile models with no fit); the Confirmation-checks test adds the best plain fit and the
  kept interaction models (dev's form). Outside Files: three old rote tests pass the replay's
  `level` (caller of a changed signature, the same as dev's f7898c7).
- 2026-12-09, fix phase, left: inherited from the base 76abdcc and already fixed on dev
  (631aec9), so they clear when dev is merged in: the sections-order test, the period-levels
  IndexError (08992d9), the fills Report's Segment-table citation (9435c80), the "best" run
  (7985089), the Fisher z math domain error (510ee3f), and the extra 5th stop (accepted
  features made new interaction Proposals; d9891cf). `test_every_fitted_model_is_saved...`
  needs `run.py` (outside Files): `_write_step_models` drops a replaced Target's index entries
  but not its old `.pkl` files, and a rerun's "searched N" names differ, so stale files stay.
  The example Report is 6.87 MB against 5 MB (5.70 MB before this ticket, see 0.4's 36): each
  searched model adds a card and Segment evidence; which parts to thin, or the bound, is the
  user's call. The planted-fill setup warning ("ols ... off in rote features") didn't
  reproduce on a rerun of the planted models step from the example's saved Checkpoints; the
  example-backed tests weren't rerun here (the fixture took about 55 minutes on this machine).
- 2026-12-09, wording phase: the [beginner reader report](../reports/38-beginner-reader.md)
  (saved as given, its worktree path written as `<user folder>`). Fixed: the guide's plain
  fit is per model, names each board column, calls a candidate a Variant, says "interaction
  screen", explains "(searched N)", the settings halving tunes within `suite.budget` that the
  board doesn't show, SMOTE-NC, the pins that fall back, and no gain for several classes; the
  Report's "Beside each model's plain fit"; the gain sentence states a negative gain by its
  size and direction ("higher in median error"), not "-0.4 lower"; the gain caption says
  "how far its median error is below the plain fit's"; the pin warning names the board's
  column (class balance, rote features) for a known stage; `fitting_rows_of`'s docstring is
  split into plainer sentences. Left for the user: the not-confirmed sentence's "does about as
  well" and the guide's "just as good a choice" (an interval holding 0 doesn't show
  equivalence); a sentence where the plain fit is clearly better on Confirmation; "so the
  search's gain over it is measured there" when no candidate wins; units on the median-error
  gain; where to read a searched winner's own terms; showing the searched settings on the
  board; `>>>` examples on the new public functions.
- 2026-12-09, fix phase 2 (after merging dev): outside Files, as the maintainer authorized:
  `run.py`'s `_write_step_models` and `_keep_models_of_targets` now delete the files of the
  index entries they drop (`_remove_unlisted_model_files`, inside the models folder only), so
  a rerun's renamed "<model> (searched N)" models leave no stale `.pkl` (new test
  `test_a_rerun_s_models_replace_the_target_s_old_files_in_the_models_folder`). The test
  walks run with the search off (the user's call): `new_explore_run` (so `example_explore_run`
  and every fixture building its own explore run) and `_rote_feature_inputs`, and the
  unit-encoding fixture, write `suite.search` "off"; the search's tests turn it on within
  `SMALL_BUDGET` ("2 minutes", 6 fits a model) in `searched` and `through_confirmation`; the
  scaling pair keeps reading the budget as fits. No assertion changed. The gain-not-confirmed
  Report test plants its gain in a copy of the example's Data packet
  (`written_with_search_gain`), as the walk's Confirmation writes none at "off"; the
  search-off honesty test reads `example_full`, which is now that run, instead of walking it
  again (it also called a `prepared_study` the merge had removed). `_rote_feature_rows`
  wraps its dates every `DATE_DAYS` (40,000) rows: the search's scaling pair, at 250,000 rows
  a part, overflowed pandas' dates (2262); smaller tables are unchanged. Results:
  `--full -n 8` over test_steps_explore, test_report_explore, test_search, test_suite_models,
  test_segments, test_run, test_run_plan, test_workflows and tests/repo: every test passes
  but `test_the_example_report_is_under_5_mb` (5.70 MB at "off", 0.4's 36, known on dev),
  the scaling pair included; ruff clean.
- 2026-12-09, fix phase 2, the Report's size: after merging dev (f4b4150, one bound,
  `report_checks.MOST_REPORT_BYTES` = 8 MiB, raised by the user), the full example's Report
  with the search at "default" (no `suite.budget`), measured once: 6.84 MB (about 6.5 MiB),
  under the bound; 5.70 MB at "off". Its largest sections: the test ledger 1.62 MB,
  order_value's models 0.89, its cards 0.66, priority's Segments 0.54, order_value's
  Confirmation 0.53 and Segments 0.37, late's models 0.22, priority's Confirmation 0.22,
  the lineage 0.20. Nothing was thinned.

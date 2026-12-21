# 04: A fingerprint for each fit in explore's models step

Type: task
Status: resolved
Blocked by: 01, 02, 03

## What to build

[D13](../decisions.md#d13---each-fit-is-kept-under-its-own-fingerprint). Folds in
`.scratch/explore-performance/issues/02-models-refit-after-its-decision.md` and the restart
half of `03-a-silent-models-step.md`.

- **Why it refits today.** `run.step_fingerprints_of` makes the models step's fingerprint
  from the Run file sections it reads, its Decisions among them, so an accepted feature
  changes it; the step's piece Checkpoint and its search's (`SearchCheckpoints`, kept under
  that fingerprint) are not read again. `reuse_on_rejection` keeps the fingerprint only when
  the optional model Proposals are rejected.
- **The change.** Keep each fit (the plain fits and the search's) under a fingerprint of its
  own design: the Target, the list of Predictors with each column's data version, the model,
  its settings, the Split's rows and the seed. The pass after the Decision reads back every fit
  whose design is unchanged and fits only the new ones. A run stopped mid-step reads back each
  fit it finished, which makes `CONTEXT.md`'s Checkpoint entry true ("a long step resumes
  after its last saved Target or model").
- **What it must not change.** Every fit read back is the one a fresh fit would make: the
  byte check holds it. What the first pass proposes from is unchanged.
- **Memory.** Fits kept for reading back live on disk, as the search's do, not in memory.
- The step stays one piece; 03's lines say what was read back and what was fitted.

## Files

- `eda_helper/run.py` (`step_fingerprints_of`, the models step's piece and its search's
  Checkpoints), `eda_helper/checkpoints.py`, `eda_helper/steps_explore_models.py`
  (`SearchCheckpoints`, `_model_results_of`), `eda_helper/steps_explore_model_rows.py`,
  `eda_helper/suite_models.py` (`fitted_models_of`, where a fit is read back) and
  `eda_helper/halving.py` (the search's fits).
- `tests/toolbox/test_run.py`, `test_checkpoints.py`, `test_steps_explore.py`,
  `test_steps_explore_search.py`, `test_halving.py`, `test_suite_models.py`, and
  `tests/toolbox/explore_walks.py` only for a walk stopped mid-step.
- `runtime-history/`: the profile measured again on this ticket's commit, with its report.
- `CONTEXT.md` (Checkpoint) only if a definition needs one word changed.
- This ticket.

## Done when

- A small explore walk that accepts its models Decision fits, in its second pass, only the
  lists of Predictors the Decision changed: a test counts the fits.
- A walk stopped mid-step and carried on fits nothing it had finished.
- The byte check passes against this ticket's base.
- The Runtime profile (02's mode) is measured again and committed; the Answer gives explore's
  time against 02's baseline.

## Comments

- Maintainer: the Runtime profile in Done when is measured by the maintainer after this
  stage merges, on an idle machine (it runs about three and a half hours, and the stage's
  other builds would distort it). The builder leaves that one item and `runtime-history/` to
  the maintainer; everything else in Done when is the builder's.
- Tests phase: `test_steps_explore.py`'s `test_the_pass_after_the_models_decision_fits_only_the_lists_it_changed`
  and `test_a_models_step_stopped_mid_step_fits_nothing_it_had_finished` walk a 600-row
  synthetic Study (`design_study`) and count the models step's plain fits at
  `suite_models.fit_or_rebuild`, each by its design (`design_of`), inside
  `steps_explore_models._models_of`; `test_steps_explore_search.py`'s
  `test_a_changed_input_no_stage_fit_reads_makes_none_again` and
  `test_an_input_changed_back_reads_back_every_stage_fit_made_before_its_change` (which
  replaces `test_a_changed_input_reuses_no_stage_fit_even_once_changed_back`, whose "never read
  again once changed back" D13 reverses) count the search's stage fits at `search.run_search`.
- Implement phase: each plain fit is read back in `suite_models.fitted_models_of` through a
  `KeptFits` it is handed (`steps_explore_model_rows.kept_fits_of`, set for one Target by
  `fits_kept_by` around `_with_interaction_fits`, so `steps_explore_interactions.py` is
  untouched); a fit's design is `FitDesigns.of` (Target, values, parts, Units, samples, seed,
  level, the list's Predictors with their levels and values, model and settings, Toolbox
  version), its record (file hash and warnings, a failed fit's too) a Models Checkpoint under
  `("fits", target)`. Choice left open: pickle is not an allowed site outside
  `predictions.py`, so the runner (`run._FitFiles`) writes each plain fit's file, as it is
  made, to its own place under `models/` with `write_model_file` and reads it back with
  `load_model_file`; the step's end writes no fit twice, and one Models Checkpoint per model
  and list means a plain fit changed and changed back is fitted again. The search's input
  fingerprint is `_search_design_of` (its budget left out) in place of the step's, and
  `checkpoints.keep_models_saved_under` is gone; halving still saves nothing in the step, as
  before. `SearchCheckpoints` became `steps_explore_model_rows.FitCheckpoints`
  (`test_run.py`'s one type hint updated).
- Fix phase: `run._FitFiles` made `frozen=True` (the one record spelling, `tests/repo/test_one_way.py`); `eda_helper/guide.html` regenerated with `tools/build_guide.py` for the changed sources.
- Review fixes: Standards 1-2: a file a plain fit is in is a `run._FileOfFit` record (weak fit, hash, `holds`), `_FitFiles.written` is `on_disk`, and `_hold` writes the one line `save` and `load` shared. 3 declined: other Workflows' models step (`_take_piece_result`) calls `_write_step_models` with no files, so the parameter stays optional. 4 declined: `_FitFiles` is the runner's side of the pickle seam (pickle is allowed only in `predictions.py`'s readers and writers, which the step's modules can't import), so it hands `save` and `load` over as callbacks by design. 5 declined: threading `KeptFits` as a parameter would change `steps_explore_interactions._with_interaction_fits`'s signature, a file outside Files; for the maintainer to weigh. 6: `kept_fits_of` keeps nothing unless the run folder, `save` and `load` are all given. 7: `FitDesigns` is `DesignFingerprints`, `_sample` and `_hash` have docstrings. 8: `_search_design_of` is `_SearchRows.design`, beside the fields it reads. 9: `fitted_models_of` names the read result `read_back`, the fit is made in its own branch.
- Review fixes, Spec: unit tests added in `test_suite_models.py`: a kept fit, and a failed fit's record with its warning, read back as made with nothing fitted again; a design's fingerprint changes with the Target's values, a Predictor's values, the parts, the seed, the list, the model and its settings, and not with fresh copies of the same inputs. `quantile_coefficients` is left out of the design on purpose: within the models step (`fits_kept_by`) it is always None (`_with_interaction_fits` passes None); only the later steps' `_fitted_again` passes tables, outside `fits_kept_by`, where nothing is kept. The byte check compares the ticket's commit with its base, so it runs once this ticket is committed; no phase of this workflow runs it, so it is left to the maintainer, as 03's was.
- Fix phase 2: the two scaling failures (`test_features.py`'s quantile bins, `test_search.py`'s runner-up selection) time code this ticket doesn't touch; run alone (`--full -m scaling -n0`) they pass twice, so they were timing noise from parallel runs; nothing changed.

## Answer

Committed as `0306785`, merged into dev. Byte check: against its base `c4b3c71`, 1,870 files
the same; then, after the byte check was fixed to compare the run folders' own files
(`eb03abc`, `9a871a9`), dev with 04 and 10 merged against `9a871a9` differs only in 10's
`overview.html` and `publication.json`, so 04 moved no output. The Runtime profile on 04's
code, against 02's baseline, follows below once measured.
- 2026-12-20, maintainer: the Runtime profile on 04's code (`research/profile-04-under-load`, kept out of `runtime-history/` as no baseline)
  was measured under heavy load (up to about 14 research and build processes beside it; 6 h 29
  min against the baseline's 3 h 29 min), so its seconds don't compare with the baseline's. A
  step 04 doesn't touch, `predictors_against_targets`, took about 2 times its baseline seconds,
  which is the load. Explore's growth between sizes, each step's own lines summed (its report first counted 03's
  lines inside a piece twice; fixed in `runtime_growth`): models 2.3× and 2.74× (baseline 1.44×
  and 2.5×), segments_and_leads 1.81× and 0.84× (1.79× and 0.95×). The models step grew faster
  between the two smaller sizes than in the baseline; the load changed over the hours, so this
  can't tell the code from the load. The version's closing profile is measured
  on an idle machine, as `docs/runtime-growth.md` says, and is the one later work compares with.

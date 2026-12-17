# Scope decided once

Type: task
Status: resolved
Blocked by: 03

## What to build

Which rows a step reads (Report build tickets 03 and 09) is decided in about ten places.

- `clean_dataset.rows_in_parts(split, parts)` beside `eligible_part_rows`
  (`clean_dataset.py:44`) replaces `np.logical_or.reduce([eligible_part_rows(...) ...])` at
  `steps_describe.py:572`, `steps_explore_dataset.py:267`, `report.py:955` and the count at
  `run_summary.py:370`.
- `run_file.whole_population(content)` beside `eda_only` (`run_file.py:321`) replaces the four
  derivations (`steps_describe.py:549`, `run_summary.py:365-368`, `report.py:889-891`, the
  capability request's `request["population"]`). The free-text `population` string
  (`"whole eligible population"`, `"eligible Training rows"`, also in
  `steps_explore.add_unusual_row_findings`) becomes a bool, its wording made in one place.
- EDA-only handled in one place: `workflows.workflow_of`, `steps_explore_pruning.py:50`,
  `run_plan.py:303`, `run.py:723`, `run.py:744` (`_write_proposals` overwrites what
  `retained_proposals` kept), `run.py:1264` (reads `["analysis"]["explore"] == "full"` instead
  of `eda_only`), `report_explore.py:68`.
- One way to read the Run file's `analysis`: direct indexing, as `content["suite"]` is, since
  `_with_later_keys` always fills it (`report_describe.py:105,147`, `report_explore.py:119,194`,
  `report.py:889`, `steps_describe.py:549`).
- Part names from the split's constants, not `"training"` (`run_summary.py:367`,
  `run_plan.py:164`, `report_exposure.py:50-51`).
- One `clean_dataset.read_profile(folder)` for `profile.json` (`predictions.py:846`,
  `steps_explore_features.py:477`, `report_prepare.py:184`, `clean_dataset.py:156`).
- `run.py:540` uses `FEATURE_PROPOSAL_PREFIX`, not `"feature:"`.

## Files

- `eda_helper/clean_dataset.py`, `run_file.py`, `steps_describe.py`, `steps_explore_dataset.py`,
  `steps_explore.py`, `steps_explore_pruning.py`, `report.py`, `report_describe.py`,
  `report_explore.py`, `run_summary.py`, `run_plan.py`, `run.py`, `workflows.py`,
  `report_exposure.py`, `predictions.py`, `steps_explore_features.py`, `report_prepare.py`
- their tests

## Done when

- `grep` finds one place for each: the rows in parts, whole population, EDA only, the profile read.
- The Describe and Explore walks pass, full and narrowed.

## Answer

## Comments
- Tests phase: `test_clean_dataset.py` pins `clean_dataset.rows_in_parts` and `read_profile` and that no other Toolbox file joins parts' rows or names `profile.json`; `test_run_file.py` pins `run_file.whole_population` (Describe only) and, by AST over the Toolbox, that the scope is decided in one place (no `.get("analysis")`, no `explore`/`describe` choice compared, `whole_population`/population wording/`"feature:"` outside their homes, no part names in `run_plan.py`/`report_exposure.py`) and that at most one file outside `run_file.py` calls `eda_only`.
- Implement phase: `clean_dataset.rows_in_parts`, `read_profile` and `PROFILE_FILE` (`read_preparation_evidence` now answers None for a folder with no profile, so `report_prepare` drops its own file check); `run_file` reads each Workflow's `analysis` choice in one private `_analysis_choice` (a step's view without `workflow` reads its own Workflow's choice) behind `eda_only` (now called by `workflows.workflow_of` alone), `fits_models` (full Explore: `run.py`, `run_plan.py`, `report_explore.py`, `steps_explore_pruning.py`), `whole_population`, `training_only` (`report.py`'s graph refusal) and `population_text`, the wording's one home; Describe's `_CleanDataset` holds `whole_population: bool`, `add_unusual_row_findings` takes `whole_population`, and the capability request saves `parts` in place of `population`; part names come from `clean_dataset.PARTS`; `run.py` uses `FEATURE_PROPOSAL_PREFIX`. Left undone, outside Files: `steps_prepare.py:246`'s Report caption names `profile.json`, so `test_only_clean_dataset_reads_rows_in_parts_and_the_profile` still fails on it (rewording a user-facing caption is the maintainer's call).
- Fix phase: `run_file.fits_models` read a missing `analysis` as no model fits, so a step's view without it (the plan step as `WORKFLOWS` holds it) got the EDA-only plan; it now answers "an Explore run that is not EDA-only", as `eda_only` read before. Still failing, outside Files: `test_only_clean_dataset_reads_rows_in_parts_and_the_profile` on `steps_prepare.py:246`'s caption naming `profile.json` (the fix is that caption reading `clean_dataset.PROFILE_FILE` or rewording, the maintainer's call).
- Review fixes: `clean_dataset` now holds `TRAINING`, `VALIDATION`, `CONFIRMATION` (with `PARTS` built from them) and `population_parts(whole_population)`. That one helper gives the parts a run reads, and replaces steps_describe's `_parts_read` and run_summary's `PARTS[:1]`. `run_plan`, `report_exposure` and run_summary's `PART_SIZES` use the named parts in place of `PARTS[i]` or literals, and `steps_explore` takes its part names from `PARTS`. `run.py`'s `_retire_model_proposals` and `_write_proposals` say "an Explore run that fits no models" explicitly (`workflow == "explore"`), so a non-Explore run reads as before. `_analysis_choice` is reworded and its test made plain.
- Answered (Standards 2): `fits_models(run_file)` on a full Run file is exactly `workflow == "explore" and explore == "full"`. `SUITE_WORKFLOWS` is still `run_plan`'s for its other uses, and nothing else read the old condition.
- Declined (Standards 6, Primitive Obsession): the ticket asks for the population to "become a bool, its wording made in one place". `population_text` is that one place, and `add_unusual_row_findings` takes the bool.
- Declined (Standards smell, Spec a, `"analysis" in ...` at `report.py:991`, `run_summary.dataset_sizes_of`, `_analysis_choice`): only Describe's and Explore's steps read `analysis`, so another step's view has no such key. Testing for the key tells those views apart; it is not a default read. Direct indexing is used wherever the key is always there.
- Declined (Spec a, `_write_proposals` overwrite): in an EDA-only run the pruning step shows no Proposals, while the Run file keeps the decided full-Explore ones as history. The overwrite is that behaviour, and the ticket only asked for the EDA-only test in one place. Dropping the overwrite would change what the step returns, and no test pins that change.
- Declined (Spec b/c, capability request saves `parts`): the `"whole_population"` literal is pinned to `run_file.py` by the tests phase. `parts` has the same shape as the Report's graph requests (`request["parts"]`) and the drift read (`data["parts"]`), and `report_describe` is its one consumer, which passes it straight back to `_capability_reading_of`. `fits_models`, `training_only` and `population_text` are the single homes the ticket's "one place" asks for. `read_preparation_evidence` returning None moves `report_prepare`'s own file check into the reader.
- Outside Files, made by an earlier phase and kept: `steps_prepare.py:246`'s caption reads `clean_dataset.PROFILE_FILE` in place of the literal `profile.json` (the words a person reads are unchanged), so `test_only_clean_dataset_reads_rows_in_parts_and_the_profile` passes. The notes above that call this test failing are stale. The maintainer may confirm it.
- Left for its owner: `steps_effects.py:155-157` and `report_explore_shared.py:23` still define their own part-name strings. They could import them from `clean_dataset`.
- Second review fixes: `steps_explore` no longer unpacks `TRAINING, VALIDATION, CONFIRMATION = PARTS`; it imports `TRAINING` from `clean_dataset`. The steps that imported the three names from `steps_explore` now import them from `clean_dataset` (caller update to the names' move): `steps_explore_confirmation`, `_control_charts`, `_drift`, `_interactions`, `_model_rows`, `_models`, `_segments` (outside Files), and `_dataset` and `_features`.
- Declined (Standards 4, Spec a, the EDA-only test written at `run.py`'s `_retire_model_proposals` and `_write_proposals` and `run_plan.py:305`): on a Run file each of these is exactly `eda_only(content)`, and the tests phase's `test_eda_only_is_read_in_one_place_beside_the_run_file` caps `eda_only`'s callers at one file (`workflows.workflow_of`). A second predicate under another name would make two functions for one task. Putting it in one place means steps take the choice from `workflow_of`, not the Run file. That is a design change for the maintainer.
- Declined (Standards 5, names): `whole_population` is the name the ticket gives, and the tests phase pins it. `fits_models` and `training_only` follow `eda_only`'s form beside it. Renaming all four to `is_` names is a refactor across their callers for the maintainer. `steps_describe` binds the answer as `whole`, so nothing is shadowed.
- Declined (Standards 2, `suite_models.VALIDATION`): it is the Split's part code (an int), not its name. `run.py` imports only that one, and `suite_models.py` is outside Files. `steps_effects.py`, `report_explore_shared.py` and `report_explore_drift.py:40` are left for their owners (above).
- Left outside Files (Standards 1): moving `PROFILE_FILE` into `paths.py` beside `LINEAGE_FILE`, and `column_types.py:154`'s docstring naming `profile.json`. `clean_dataset`'s own module docstring describes the folder it owns, so it keeps the name.
- Rows for the one-function table:
  | Marking a Clean dataset's eligible rows in some Split parts | `clean_dataset.rows_in_parts` |
  | The Split parts a run reads | `clean_dataset.population_parts` |
  | Reading a Clean dataset's profile | `clean_dataset.read_profile` |
  | Whether a run fits models (full Explore) | `run_file.fits_models` |
  | Whether a Describe run reads the whole eligible population | `run_file.whole_population` |
  | Whether a run reads eligible Training rows alone | `run_file.training_only` |
  | The rows a run reads, in words | `run_file.population_text` |

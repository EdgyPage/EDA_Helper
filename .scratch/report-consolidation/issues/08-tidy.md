# Dead code and small tidying

Type: task
Status: resolved
Blocked by: 05, 07

## What to build

- Remove `run_file.analytical_inputs` (`run_file.py:645`), used only by tests.
- `runtime_growth.py:17`'s re-export of `compare_components`: tests import it from
  `run_summary`. `compare_components`' `proposed_workload` is always `workload` in production:
  drop it and the branch.
- `run_summary`'s `Interval = tuple[float, float]` alias (standards' "Type hints" bans aliases).
- `run_summary.py:366`'s always-true `workflow in ("describe","explore")` clause.
- `steps_describe`'s `top_terms_of` call passes an empty Confirmation and drops the column it
  computed: remove the Confirmation arm. `add_unusual_row_findings` gets a real mask, not
  `np.ones`.
- `dataset_sizes_of(..., dimensions_only)`: split out `dataset_dimensions_of`.
- `run_plan.py:1070` hides a sentence in `table.attrs["comparison"]`, read at `:866`: return it.
- `run_file.RUN_PLAN_ID` imported as `PROPOSAL_ID` in `run_plan.py:125`: one name.
- `report_library.library_fragments`' literal keys (`"tests-"`, `"lineage"`, `"methods"`) shared
  with `library_pages` as named constants.
- `report_topics.topic_registry`, called once at import for its checks: a test, or inline.
- Tests: `tests/repo/test_review_output.py:17,66` import `tools.review_output` at the top;
  `test_public_names.py:106,111` named after what they hold, not a count. Check the two renamed
  principles, `test_a_step_with_no_earlier_rate_prevents_a_total` and
  `..._in_its_target_s_features`, still hold what their old names held; say so in the Answer.

## Files

- `eda_helper/run_file.py`, `runtime_growth.py`, `run_summary.py`, `steps_describe.py`,
  `steps_explore.py`, `run_plan.py`, `report_library.py`, `report_topics.py`
- their tests; `tests/repo/test_review_output.py`, `tests/toolbox/test_public_names.py`

## Done when

- Each item done or answered in the Answer; `standard` passes.

## Answer

- Done: `analytical_inputs`, `runtime_growth`'s re-export, `proposed_workload`, the `Interval`
  alias, `dataset_dimensions_of`, `_estimate_artifact` returning its comparison, `RUN_PLAN_ID`
  as the one name, `report_library`'s key constants, `TOPICS` inline with `topic_registry` a
  test, `test_review_output`'s imports and `test_public_names`' names.
- Kept, answered: `run_summary`'s `workflow in ("describe","explore")` clause is not always true
  (forecast, effects, experiment and periods runs, and a piece's Run file with no `analysis`,
  skip `n_selected`). `steps_describe`'s all-true mask is real: `rows` holds only the selected
  population, so the unusual-row scorer fits on every one; it is now named `fit_rows`.
- The two renamed principles hold what their names say. `test_run_plan.py::
  test_a_step_with_no_earlier_rate_prevents_a_total` was `..._takes_the_median_over_the_workflow_s_steps`;
  report ticket 25 replaced that behaviour on purpose (a step with no earlier rate now shows no
  seconds and the estimate gives no total, while the run is still named and its components
  compared), and the test asserts exactly that. `test_report_explore_fills.py::
  test_a_fill_proposal_shows_in_its_target_s_features` was `..._models_part`; report ticket 18
  moved the fill Proposal from the models part to the features part, and the test makes the
  same assertions (`fill:late`, `distance_km_log`, `median`) on the new part.
- Outside Files, for the maintainer: the Confirmation arm in `text_features.top_terms_of`; the
  Comments' items from 02, 03, 04, 05, 06 and 07 (all in files outside this ticket's Files);
  the wording decisions other than the Confirmation question; `docs/adr/0002-report-topics.md`'s
  old Confirmation question; `report_share.py` using `report_library`'s key constants.

## Comments

- From 02's build (maintainer, 2026-12-16): `clean_folder_of` is written twice, in `steps_forecast`
  and `steps_experiment`. Make it one helper, which `report.folder_lineage` then uses too.
- From 03's build (maintainer, 2026-12-16): drop the `RUN_FOLDER_PATTERN` re-exports in
  `workflows.py` and `run.py` (`predictions.py` imports it from `run_file`); `predictions.py:212`'s
  `file_digest` calls `run_file.hash_of_file`; the links still built by hand in
  `report_describe`, `report_effects`, `report_experiment`, `report_explore_cards` and `page`'s
  table of contents go through `page.link_html`.
- From 04's build (maintainer, 2026-12-16): `report_effects.py:177` raises a `ValueError` a person
  can fix ("call run.go() again"): refuse it from `rules.json`, and update
  `test_report_effects.py::test_requested_scenarios_need_saved_evidence`; `report.py:935`'s
  refusal takes its sentence from `rules.json`.
- From 06's build (maintainer, 2026-12-16): `steps_effects.py:155-157`,
  `report_explore_shared.py:23` and `report_explore_drift.py:40` take their part names from
  `clean_dataset`; `PROFILE_FILE` moves to `paths.py` beside `LINEAGE_FILE`; `column_types.py:154`'s
  docstring names it. Kept as built: `eda_only`'s single caller, `_write_proposals` showing no
  Proposals for an EDA-only run, and the predicate names, which match `eda_only`'s.
- From 07's build (maintainer, 2026-12-16): one level counter. Move
  `charts_distributions.rows_per_level` into `cache` beside `count_levels`, so one function
  serves both, and add its row to `standards.md`'s one-place table. `gaussian_graphical_model_of`'s
  training positions are now always `arange`: drop the parameter if nothing else passes one.
- From 05's build (maintainer, 2026-12-16): the generation metrics stay in `report_history` with
  the publication record they are written into; no module of their own.
- From 05's build (maintainer, 2026-12-16): `standards.md`'s one-place table gains the rows 05's
  Comments list: `publication_of`, `published_folder`, `report_metrics`, `write_publication`,
  `TopicRecord`'s reader and writer, `saved_topics` and `saved_evidence`.
- Tests phase (2026-12-16): through each module's public names. `test_run_file` `test_run_file_keeps_no_copy_of_the_analytical_inputs_reader`, its two analytical-inputs tests now held by `what_the_run_reads` (`workflows.run_file_sections` over each step's and the Report's reads; `test_dashboard.py::test_describe_reopens_the_dashboard_edit_even_with_no_topics` uses it, a caller update); `test_report_estimates` `test_components_are_compared_from_run_summary_alone` and its estimate tests calling `run_summary.compare_components` with no `proposed_workload` (the different-workload case gone, a missing baseline name in its place); `test_run_summary` `test_a_pending_plan_reads_only_the_clean_dataset_s_dimensions` (`dataset_dimensions_of` returns `{"n", "c"}`) and `test_run_summary_names_its_intervals_as_written_with_no_alias`; `test_run_plan` `test_the_estimate_s_comparison_is_said_in_the_proposal_not_kept_on_its_table` and `test_the_plan_s_proposal_has_one_name_for_its_id` (`run_file.RUN_PLAN_ID`); `test_report_topics` `test_each_topic_has_one_identity_and_distinct_sections` (`topic_registry` becomes this test) and `test_the_confirmation_topic_asks_about_rows_set_aside_for_checking`; `test_review_output`'s imports moved to the top and `test_public_names`' two count-named tests renamed. No test for the always-true clause, `report_library`'s constants or `add_unusual_row_findings`' mask (no behaviour changes). Outside Files: the Confirmation arm lives in `text_features.top_terms_of` (also passed an empty one by `steps_explore_features._add_top_terms`), and the wording decisions other than the Confirmation question need `report_shared_topics.py`, `report_share.py`, `rules.json` and their tests; left untested here for the maintainer.
- Implement phase (2026-12-16): removed `run_file.analytical_inputs`, `runtime_growth`'s re-export, `proposed_workload` (reason now "Missing baseline or workload.") and the `Interval` alias; `run_summary.dataset_dimensions_of` split out over a shared `_written_datasets` reader; `run_plan._estimate_artifact` returns `(artifact, comparison)` and `_counted_plan` takes the sentence; `RUN_PLAN_ID` is the one name (callers updated in `run.py`, `dashboard.py`, `report_periods.py` and `test_run_plan`, `test_dashboard_graph_and_plan`, `test_steps_periods`, `test_costs`, `test_run_summary`); `report_library` gains `LEDGER_KEY_PREFIX`, `LINEAGE_KEY`, `METHODS_KEY`; `TOPICS` is a plain dict; the Confirmation question is the user's; wrapped one over-long line in the tests phase's `test_report_estimates` test. Answered, not changed: `run_summary`'s `workflow in ("describe","explore")` clause is not always true (forecast, effects, experiment and periods runs, and a piece's Run file with no `analysis`, skip `n_selected`; `test_the_sizes_are_read_...` holds it), so kept; `steps_describe`'s mask is real (`rows` already holds only the selected population, so every row is fit), renamed `selected` with a comment. Left for the maintainer (outside Files): the Confirmation arm is in `text_features.top_terms_of` (both callers pass an empty one); `report_share.py:104-139` could use `report_library`'s new key constants; `docs/adr/0002-report-topics.md` still quotes the old Confirmation question; the other wording decisions (and `run_file.py`'s `[]` comment, which waits on `export_topics([])` refusing in `report_share`).
- Review fixes (2026-12-16): wrote the Answer (with the two renamed principles checked); rewrapped `_counted_plan`'s docstring; `_estimate_artifact`'s docstring says what it returns second; `steps_describe`'s mask named `fit_rows`. Declined: restoring `Interval` (the ticket and standards' "Type hints" ban the alias); a named result for `_estimate_artifact`'s pair (two values, one caller, unpacked at once); `add_unusual_row_findings` taking an optional mask (it would only move `np.ones` into the shared function, and drift's caller passes a real Training mask); constants for `report_library`'s `"inputs"`/`"library"` (each used once, not shared with `library_fragments`); `_add_dimensions` filling its dict (private, two callers, one shape); moving `what_the_run_reads` out of `test_run_file` and dropping the `hasattr` guard (tests-phase tests). Not run here: the beginner reader on the Confirmation question (Definition of done step 4), the maintainer's step; the Comments' items from 02-07 and the other wording decisions sit outside Files.
- Wording phase (2026-12-16): the beginner reader's report is
  [reports/08-beginner-reader.md](../reports/08-beginner-reader.md). Fixed: stop 5,
  `compare_components`' reason now "No earlier run or dataset size to compare with."; stop 6,
  `report_library`'s key-constants comment reworded. For the user: stops 1-4 and the claim
  note (the Confirmation question is the user's wording; `docs/main-readme.md:733` and
  `workflows.py:346` sit outside Files).

## The user's wording decisions (2026-12-16, "All as you said")

From the beginner reader's stops in 01 and 04. A person reads each, so the beginner reader runs
on this ticket.

- The finding labels: "Exploratory finding" becomes "Exploratory" and "Primary finding for a
  declared hypothesis" becomes "Declared hypothesis", each explained in one line where it first
  appears.
- The Confirmation Topic's question (`report_topics.TOPICS`): "Which findings held up on rows set
  aside for checking?"
- `export_topics([])` refuses, saying to name at least one Topic (and `run_file.py`'s comment
  that `[]` selects none says so too).
- The cannot-verify refusal keeps the fault it names, after a plain sentence that the Report
  could not be verified.
- No completed Topic: its own sentence, "No Topic in this Report completed, so there is nothing
  to export.", never "Choose from: ."
- A run with only `report.html`: the export refuses, saying to rebuild it first; the rebuild
  works from its Checkpoints (Report build ticket 24).
- The refusal naming "sharing records": says the run predates selective sharing, so it lacks
  the evidence index an export needs, and a new run makes it.

# Dead code and small tidying

Type: task
Status: open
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

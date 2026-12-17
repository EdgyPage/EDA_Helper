# 08's remainder: the follow-ups and wording changes outside its Files

Type: task
Status: resolved
Blocked by: 08

## What to build

08 resolved what its `## Files` reached. The follow-ups and wording decisions appended to it name
files it didn't list, so they come here, each with its file below. Read 08's ticket (its
"From NN's build" lines, its wording decisions and its Answer) and the beginner reader's report
for 08 (`../reports/08-beginner-reader.md`) first.

**The user's wording decisions (2026-12-16, "All as you said"), not yet made:**
- The finding labels: "Exploratory finding" becomes "Exploratory" and "Primary finding for a
  declared hypothesis" becomes "Declared hypothesis", each explained in one line where it first
  appears (`report_shared_topics.py` and wherever else they are written).
- `export_topics([])` refuses, saying to name at least one Topic; `run_file.py`'s comment that
  `[]` selects none says so.
- The cannot-verify refusal keeps the fault it names, after a plain sentence that the Report
  could not be verified.
- No completed Topic: its own sentence, "No Topic in this Report completed, so there is nothing
  to export.", never "Choose from: .".
- A run with only `report.html`: the export refuses, saying to rebuild it first.
- The "sharing records" refusal says the run predates selective sharing, so it lacks the
  evidence index an export needs, and a new run makes it.
- The Confirmation question 08 changed is written the same in every place it appears:
  `workflows.py:346` (Effects), `docs/main-readme.md:733`, `docs/adr/0002-report-topics.md:97`
  and `:134`, and any Copilot file that quotes it.

**Follow-ups from the builds:**
- One `clean_folder_of` (`steps_forecast`, `steps_experiment`), which `report.folder_lineage` uses.
- Drop the `RUN_FOLDER_PATTERN` re-exports in `workflows.py` and `run.py`; `predictions.py`
  imports it from `run_file`, and its `file_digest` (`:212`) calls `run_file.hash_of_file`.
- Links built by hand in `report_describe`, `report_effects`, `report_experiment`,
  `report_explore_cards` and `page`'s table of contents go through `page.link_html`.
- `report_effects.py:177`'s person-fixable `ValueError` refuses from `rules.json`
  (`test_report_effects.py::test_requested_scenarios_need_saved_evidence` follows);
  `report.py:935`'s refusal reads its sentence from `rules.json`.
- Part names from `clean_dataset` in `steps_effects.py:155-157`, `report_explore_shared.py:23`,
  `report_explore_drift.py:40`.
- `PROFILE_FILE` moves to `paths.py` beside `LINEAGE_FILE`; `column_types.py:154`'s docstring
  names it.
- One level counter: `charts_distributions.rows_per_level` moves into `cache` beside
  `count_levels`. `gaussian_graphical_model_of` drops its training positions if only `arange`
  is passed.
- `text_features.top_terms_of`'s Confirmation arm (both callers pass an empty one).
- `report_share.py:104-139` uses `report_library`'s key constants.
- `run_summary.py:688`'s "Missing baseline or workload." is unreachable or says what to do
  (beginner reader, 08 stop 5).
- `standards.md`'s one-place table: rows for `count_levels`, `publication_of`,
  `published_folder`, `report_metrics`, `write_publication`, `TopicRecord`'s reader and writer,
  `saved_topics`, `saved_evidence`, `link_html`, `rows_in_parts`, `read_profile`.

## Files

- `eda_helper/report_shared_topics.py`, `report_share.py`, `report_library.py`, `report.py`,
  `report_effects.py`, `report_describe.py`, `report_experiment.py`, `report_explore_cards.py`,
  `report_explore_shared.py`, `report_explore_drift.py`, `page.py`, `paths.py`,
  `clean_dataset.py`, `column_types.py`, `cache.py`, `charts_distributions.py`,
  `charts_quality.py`, `graph_data.py` or wherever `gaussian_graphical_model_of` lives,
  `steps_explore_dataset.py`, `text_features.py`, `steps_explore_features.py`,
  `steps_describe.py`, `steps_effects.py`, `steps_forecast.py`, `steps_experiment.py`,
  `predictions.py`, `run_file.py`, `run.py`, `workflows.py`, `run_summary.py`, `rules.json`,
  and the regenerated `dashboard.html` and `guide.html`
- `docs/main-readme.md`, `docs/adr/0002-report-topics.md`, `docs/agents/standards.md`,
  `copilot/*.md` and `tools/copilot_tasks/*.toml` only where they quote a changed sentence
- the tests of each

## Done when

- Every item above made, or answered in the Answer with a reason.
- Each changed refusal's wording comes from `rules.json`; the beginner reader has read the
  changed sentences; report linked here.
- Copilot files stay at most 9,000 characters.

## Answer

- `run_summary.py:688`: already says what it means ("No earlier run or dataset size to compare with."), reworded by 08's wording phase; nothing more to make.
- `clean_folder_of`: `report.folder_lineage` takes any folders (Clean datasets and Derived sets), so it stays general; the Reports that read one Clean dataset (`report_experiment`, `report_forecast`) pass it `report.clean_folder_of`.
- Copilot files: none quotes a changed sentence (no Confirmation question, no changed refusal), so none changed and their sizes stand.
- Confirmation question: Effects' and Forecast's own questions are dropped, so each shows the Topic's ("Which findings held up on rows set aside for checking?"); Forecast's "How accurately did the selected method predict unseen weeks?" goes too. The user should confirm this.
- Beginner reader: run on the changed sentences; report at [`../reports/10-beginner-reader.md`](../reports/10-beginner-reader.md).

## Comments

- Tests phase (2026-12-17): through each module's public names, with source checks where only the code's shape changes. `test_report_share`: an export of `[]` says to name at least one Topic (already true, pinned), no completed Topic gets its own sentence, a pre-selective-sharing record names selective sharing, the evidence index and a new run, the cannot-verify refusal opens with a plain "verified" sentence before the fault, and a report.html-only run is told to use `run.rebuild_report()`; `test_report_shared_topics` the "Exploratory"/"Declared hypothesis" labels each explained by one extra line at their first finding; `test_report_topics` the Confirmation question the same in `workflows` (a Contribution's question "" or the Topic's), the ADR's rows and the README; `test_refusals` adds `report_effects` to the Report modules and checks `report.py`'s training-only refusal is in `rules.json`, and `test_report_effects::test_requested_scenarios_need_saved_evidence` expects a `Refused` in rules' words; `test_run_file` no `RUN_FOLDER_PATTERN` re-export in `workflows`/`run`, no `file_digest` in `predictions`, and the module help says `export_topics` names at least one Topic; `test_page` no hand-built `<a href` outside `link_html` in the five modules; `test_report` one `clean_folder_of`; `test_cache` `cache.rows_per_level`; `test_paths` `PROFILE_FILE` among the fixed names (and `test_clean_dataset`'s profile test now lets `paths.py` name it), plus the Split's part names from `clean_dataset` in `steps_effects`, `report_explore_shared`, `report_explore_drift`; `test_graphical_models` calls without `training` (its tests pass the Training rows' values sliced) and checks the signature; `test_text_features` drops the Confirmation positions and column. Not tested (no behaviour): `report_share`'s key constants, `standards.md`'s rows; `run_summary.py:688` was already reworded by 08's wording phase.
- Implement phase (2026-12-17): made every item. `report_share`: new rules.json sentences `none_completed` and `only_report_html` (checked before `published_generation`, when a run has `report.html` and no overview), `no_sharing_records` and `cannot_verify` reworded as decided; `report_library`'s key constants are used, and the overview's library link goes through `link_html`. `report_shared_topics`: labels `EXPLORATORY`/`DECLARED`, and `LABEL_MEANINGS` adds one line under the first finding of each label (deduplication still compares the bodies without it). Confirmation: both Effects' and Forecast's own questions are dropped, so each shows the Topic's; the ADR's three rows and README:733 quote it. Choice the user should review: Forecast's "How accurately did the selected method predict unseen weeks?" goes too, because the tests phase's test holds every Confirmation contribution and ADR row to the Topic's question. `report_effects`' missing scenario table refuses with `report_publish.missing_evidence` (topic what_if_analysis, step node_effects), and `report.py`'s training-only sentence is now `graph_menu.training_only`. One `report.clean_folder_of` replaces the two step copies. The `RUN_FOLDER_PATTERN` re-exports are gone, and `predictions` imports it and `hash_of_file` from `run_file`. `cache.rows_per_level` is the one level counter. `gaussian_graphical_model_of` takes the Training rows' arrays alone. `top_terms_of` has no Confirmation arm and no `confirmation_log_odds` column. `paths.PROFILE_FILE` is new, and `steps_effects`, `report_explore_drift` and `report_explore_shared` take part names from `clean_dataset` (`report_explore_shared.CONFIRMATION` is the step's name, taken from the part it is named for). `standards.md` gets 9 rows, and `rows_per_level`'s row moves to `cache`. `docs/main-readme.md:820`'s "empty list selects none" now matches `run_file`'s help. `dashboard.html` and `guide.html` (its sources hash) are regenerated. `run_summary.py:688` was already reworded by 08. Edits outside Files: `steps_prepare.py` imports `PROFILE_FILE` from `paths`, and `report_forecast.py` calls `report.clean_folder_of` (callers of moved names). `test_steps_explore_blanket.py`'s stand-in fit is updated to the signature without `training`. `test_report_shared_topics.py::test_section_keys_follow_findings_through_reordering_and_removal` now compares keys, because the first finding's body now explains its label.
- Fix phase (2026-12-17): `report.py`'s training-only sentence moves from `graph_menu` (whose reader, `graph_menu.py`, never names it) to `run_file.graph_training_only`, and `run_file.refuse_beyond_training` holds the check beside `training_only`, which `report._requested_chart` calls. `gaussian_graphical_model_of` counts rows with `max(map(len, ...), default=0)`, not a `next` with a default. `test_report_exposure::test_exposure_scales[rows]` passed on rerun: a timing flake, untouched by this ticket. `dashboard.html` and `guide.html` regenerated for the moved sentence.
- Review-fix phase (2026-12-17): Standards 1 made: `run_file.one_clean_dataset` (sentence `run_file.one_clean_dataset` in rules.json, "This {workflow} run reads one Clean dataset, ...") replaces both steps' `_clean_dataset_name` and `report.clean_folder_of`'s unpacking; standards.md gets its row. Standards 2 made: `row_count` named in `gaussian_graphical_model_of`. Standards 3-4 declined: the duplicate check must compare a finding's body without its label line (a repeat of the first finding carries no line, so building with `meaning` first would let it through); the second build happens at most once per label. Standards 5 declined: `report_explore_shared.CONFIRMATION` is the step's name, a key of `inputs.earlier` beside `DISTRIBUTIONS` and `MODELS`, and only takes its value from the part; `report_explore`, `report_explore_opening` and `report_explore_confirmation` read it as a step name. Spec (a) answered in the Answer; (b) Confirmation choice there for the user; `refuse_beyond_training`/`graph_training_only` kept (the sentence's one reader); `only_report_html` sits before `published_generation` because a run with only report.html has no generation to read. (d) both loosenings are the ones the implement phase disclosed. `dashboard.html` and `guide.html` regenerated.
- Wording phase (2026-12-17): saved the beginner reader's report (`../reports/10-beginner-reader.md`, its absolute worktree path written relative) and linked it in the Answer. Made stop 3 (`run_file` help and README:820 say an empty `export_topics` list is refused, an empty `topics` list selects no Topic), stop 7 (`graph_training_only` says an Explore run with `analysis` at "full") and stop 8 (`gaussian_graphical_model_of`'s docstring: pass only the Training rows' arrays; it does not check which rows they are). Left for the user: stops 1, 2, 4, 5, 6 and 9 and the stale `top_terms` source/`m_tc` cost sentences, each changing what a sentence claims or the code. `dashboard.html` and `guide.html` regenerated.

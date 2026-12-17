# 08's remainder: the follow-ups and wording changes outside its Files

Type: task
Status: open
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

## Comments

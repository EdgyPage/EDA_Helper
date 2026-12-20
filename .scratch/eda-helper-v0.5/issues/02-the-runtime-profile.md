# 02: The Runtime profile as the one benchmark

Type: task
Status: resolved
Blocked by: -

## What to build

[D04](../decisions.md#d04---the-runtime-profile-is-the-dev-side-benchmark). The benchmark
exists: `tests/toolbox/test_workflow_growth.py` (`--workflow-growth-*` options in
`tests/conftest.py`), `eda_helper/runtime_growth.py` and `docs/runtime-growth.md`. Extend it,
don't add a second one.

- **Every model named.** A mode that names every model whose tier isn't "always run" or out
  (14 in 0.4.0) and gives explore one Target of each type: a number, a count, yes/no, an
  ordinal, a category and a time-to-event Target, as the full build of 2026-12-19 did
  (`Prototype/full-build-2026-12-19/make.py`, git-ignored). It accepts the models step's
  Proposals, so the second pass is measured too.
- **What it records.** Beside today's per-step times: each model's fit and predict seconds
  and calls, by step and Target, and the search's total, as the full build's timers did; each
  run's sittings; Report time apart from analysis.
- **Its report.** The comparison the user asked for: Workflows against each other, the steps
  within each, and the models within explore, at each row count, with how each grows between
  counts (`performance.md`'s tables are the model).
- **The history.** A committed, dev-only folder of profiles and their reports, one per
  measured commit, as `ci-history/` keeps CI's runs; never exported. AGENTS.md's Claude usage
  section names when it runs.
- Retire the full build's `make.py` and `timings.py` into it: nothing the prototype measured
  is lost.

## Files

- `tests/toolbox/test_workflow_growth.py`, `tests/conftest.py` (its `--workflow-growth-*`
  options): the every-model mode and what it records.
- `eda_helper/runtime_growth.py`, `tests/toolbox/test_runtime_growth.py`: the profile's
  reader and its report.
- `docs/runtime-growth.md`: how to run the mode and where its output goes.
- `runtime-history/` (new, dev only): the committed profiles and reports.
- `AGENTS.md`'s Claude usage section: when the profile runs.
- `tools/export_main.py`, `tests/repo/test_export_main.py`: only if the export needs telling
  the new folder stays off `main`.
- This ticket.

## Done when

- One profile, every model named, is committed with its report, measured on an idle machine
  at this ticket's commit, at a scale whose largest point is about 10,000 Raw orders
  (mechanically sufficient: every model and Target type runs); it is the baseline later
  tickets compare with.
- `docs/runtime-growth.md` says how to run the mode and where its output goes.
- The repo's checks (local paths, offline, export) pass with the new folder.

## Comments
- Tests phase: `tests/toolbox/test_workflow_growth.py` pins the every-model mode through the file's own helpers: the `--workflow-growth-every-model` option, `_every_model(content)` (suite add = every model neither "always run" nor out, one Target per `suite_models.TARGET_TYPES`, one time-to-event), `_every_model_unmet(parts)`, `_model_timers()` (context manager wrapping `suite_models.MODELS` fit/predict, `search.run_search` and `steps_explore_models.time_to_event_fits_of`, attributed by step through `run._take_piece_result`, restored on exit), `_go_to_the_end` returning each sitting's seconds, and `_report_seconds(run_folder)` (every `publication.json`'s graph, assembly and verification seconds); `tests/toolbox/test_runtime_growth.py` pins `runtime_growth.profile_report(path)`'s three sections (Workflows against each other, Steps within each Workflow, Models within explore) with growth between counts on a synthetic two-point profile whose runs carry `sittings`, `report_seconds` and `parts`, and that `docs/runtime-growth.md` and `AGENTS.md` name the mode and `runtime-history/`. Note for the builder: `RUN_ORDER` runs neither experiment nor forecast, yet `_sample_at` asserts every built Workflow took time.
- Implement phase: built `--workflow-growth-every-model` (`tests/conftest.py`) and, in `tests/toolbox/test_workflow_growth.py`, `_every_model` (the full build's six Targets and Predictors, `EVERY_MODEL_TARGETS`, on the wide orders; suite add = `EVERY_MODEL`), `_every_model_unmet` (the serial test asserts it empty after saving the profile), `_model_timers` (also times `time_to_event_scores_of` as "score", as the prototype did; cox's Target is left blank, its type named), `_go_to_the_end`'s sittings and `_report_seconds`; every run of every mode now records `sittings`, `report_seconds` and `parts`, and `RUN_ORDER`/`RUNS` gain experiment and forecast (the fix for the builder note), `SETTING_KEYS` their sections. `runtime_growth.profile_report` plus `python -m eda_helper.runtime_growth PROFILE.json --report REPORT.md`; `PROFILE_VERSION` stays 1 (the new run fields are additions the preview doesn't read). Choices: the history files are named `runtime-history/<date>-<short commit>.json/.md`, measured at scale 0.05 (about 2,500/5,000/10,000 orders); AGENTS.md says to measure at the end of each version's build and after a ticket that changes a step's cost. `runtime-history/` itself is not made yet: the baseline profile is to be measured at this ticket's commit (explore every-model ran past 10 minutes at 2,500 orders with 20 resamples). The export needed no change (it writes `main` from a list). Fixed the tests phase's fixture in `test_runtime_growth.py` to match its own docstring (explore's models step growing 2.5×: the order_value piece is 4 s then 11 s; it grew 2× before).
- Found while smoke-testing at about 1,000 orders (outside this ticket's Files): describe's Report raises `IndexError` in `report_describe._cluster_questions` (a one-column cluster passes no Predictors to `wording.joined_as_list`); explore every-model refuses in `steps_explore_models._seed_plain_losses` ("some actual or predicted values here are missing"), with QDA's divide-by-zero warnings when offered the wide number columns. Either would stop the profile if it occurs at the measured sizes.
- Review fixes: `_summed` adds with an explicit `None` branch; `_models_section` keys its calls by `(count, key)`, one shape at both sites; the comment above `_RUN_KEYS` says a run's pieces are its steps' seconds and its parts its models' timed work. Declined: `_table` against `workflows._table_lines` (two callers with different shapes; refactor if a third appears); a dataclass for runs (the profile is JSON, checked by `_measured_runs`); `_PART_KEY` against the report's headings (the headings are the reader's words, not the field names); AGENTS.md not saying "the export leaves it out" (its "the same way" carries `usage/`'s "never ships to `main`", and `tools/export_main.py` writes `main` from a list that names no history folder); measuring at the end of each version's build and after a step-cost ticket stands as the builder's choice for the user to confirm.
- Review, still open: the baseline profile and report in `runtime-history/` (Done when's first item) are not measured. They need this ticket's commit, an idle machine and a run longer than a phase allows, and the two failures found while smoke-testing (`report_describe._cluster_questions`' `IndexError`, `steps_explore_models._seed_plain_losses`' refusal) are outside this ticket's Files and may stop the run; they need tickets of their own or the maintainer's call before the baseline can be measured. The folder's local-paths, offline and export checks run once it exists.
- Follow-up, after the build: the first baseline attempt failed after 49 minutes, in two
  places. `_execution_evidence` read `predictor_set` and `predictors` from every Model card,
  and effects' Bayesian network card has neither; it now keeps the fields a card holds.
  `test_the_every_model_mode_is_an_option` asserted the option is off, so the profile's own
  command always failed it; it now asserts the option is a flag. Two Toolbox faults the
  build's trial runs met are fixed as toolbox-faults 04 and 05.
- Second follow-up: the baseline on de1897e measured every Workflow, then its every-model check
  failed: "bayesian_network was never fitted". The only Causal graph was drawn just before
  effects, after explore, and spans staffing, so explore on the orders had none, and
  `bayesian_network.fit_network` wasn't timed. The every-model mode now draws
  `EVERY_MODEL_GRAPH`, the orders alone, before explore, and times the network's fit. A smoke
  profile at scale 0.03 with 20 resamples then passed, after toolbox-faults 06 and 07, which
  smaller runs found. Its partial baseline put explore at 4,306 of the sweep's 4,460 seconds at
  9,941 orders: segments_and_leads 1,866, models 1,120, confirmation 134, and 1,133 outside its
  steps and Reports.

Baseline measured on `a559956` at scale 0.05 (2,504, 5,010 and 9,941 Raw orders), every model,
17 passed in 3h29m: `runtime-history/2026-12-19-a559956.json` and `.md`. Explore is 5,865 of the
sweep's 6,060 seconds at 9,941 orders: `models` 2,189, `segments_and_leads` 1,980,
`confirmation` 154 and 1,479 outside its steps (its third sitting). Periods 81, forecast 44,
describe 40. Ticket 03's long steps come from this table.

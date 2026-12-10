# The Run file's 0.4 keys

Type: task
Status: resolved
Blocked by: 02, G3, G4, G5, G6

## What to build

Every 0.4 key's shape, validation and default, in one ticket (R6), in both places that
check a Run file: `run_file.py` and the Dashboard's validator.

- **Two Workflows**, `experiment` and `forecast`: the Run file's allowed values, their
  `Workflow` entries in `workflows.py` with stub steps, notebook stubs, the Run plan's lists,
  and every text that counts the Workflows.
- **Per Target:** `target` may be `{"start", "end"}` (with an optional `censor_date`) or
  `{"duration", "event"}`, read by its shape (G3); optional `better` ("higher" or "lower"),
  `smallest_difference` and `spread_by` (G4), each added the way older Run files get new keys.
  Every reader of `target` (validation, the Dashboard's Target field, the Run plan, explore's
  type check) takes the new shape here; explore's Target-kind dispatch is stubbed for 21.
- **`experiment` and `forecast` sections** (G5), each allowed only in its Workflow's runs,
  with the names, defaults and refusals drafted here for the user to check once.
- **`columns.locations`** (D41 Q23) and the latitude and longitude types (the Types form's
  proposing is 09's).
- **`suite.add`'s `capability:<column>:<LSL>:<USL>[:<target>]`** (D35 Q1): either limit may be
  empty, the target optional; the parser and its Dashboard twin.
- **Text and location settings:** `terms` (10 to 200), pairs and TF-IDF when named, a radius,
  clusters when named, the levels to keep for the best-level comparison (D48).
- **Explore's Report sections** for 0.4 stubbed in its assembly, so later tickets fill their
  own section modules and none edits the assembly.
- Warnings, not refusals, for everything "don't refuse ever" covers; refusals only for an
  unknown name, a wrong type or a shape that can't be read.

## Files

- eda_helper/run_file.py
- eda_helper/rules.json
- eda_helper/dashboard.py and the generated eda_helper/dashboard.html
- eda_helper/workflows.py
- eda_helper/notebooks.py
- eda_helper/run_plan.py
- eda_helper/study.py
- explore's shared module and Report assembly (from 01)
- docs/workflows.md (generated), docs/main-readme.md
- tests for each

## Implements

D35 Q1; D36 Q6; D37 Q8; D38 Q13; D39 Q17; D41 Q23; D48; G3 to G6.

## Done when

- A Run file of every 0.4 shape validates the same in Python and in the Dashboard.
- A Run file written before 0.4 still reads, with the new keys' defaults.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


- 2026-12-09, maintainer: runs beside 0.3's 38 (the user: 38 edits neither `run_plan.py` nor
  `rules.json`). Also take 38's note: explore's Run plan step reads `suite.search` and
  `suite.budget` in `workflows.py`, so 36's Search plan shows in a real run; update
  `test_each_new_key_restarts_at_the_first_step_that_needs_it` to match, since editing the
  budget then reopens the Run plan.
- Tests phase: pins the seams `run_file.problems_in_run_file`/`warnings_in_run_file`/`starting_run_file`/`read_run_file`/`write_run_file`/`hash_of`, the Dashboard's embedded panel data, `workflows.WORKFLOWS`, `run_plan.run_plan_result` and `Study.new_run`. Tests: `test_run_file.py` "The 0.4 keys" (SECTIONS gains `experiment`, `forecast` after `periods`; ADDED_DEFAULTS gains `columns.locations`/`keep_levels`); `test_dashboard.py` "The 0.4 keys" (Python checks of `every_0_4_shape`/`every_0_4_shape_broken` held to `NODE_0_4_SHAPES`/`NODE_0_4_PROBLEMS`, left `[]` for the implement phase to fill from a scratch Node 22 run of the page's script, as the earlier NODE_* were: the offline policy refuses `subprocess` in a test, so no live Node; the held NODE_* hashes above change once the new sections exist, so re-record them too); `test_workflows.py` (seven Workflows, each new one reading only its own section, explore's Run plan step reading `suite.search`/`suite.budget`, the restarts test updated per the note above, no text counting "five Workflows"); `test_run_plan.py` (a time-to-event Target's sections name its columns); `test_study.py` (a new experiment/forecast run). Drafted names for the user to check: `experiment` {factors [], planned_shares null, balance_columns [], randomized_by null, compliance null, three_way [], notes}; `forecast` {date null, measures [{"measure", "how"}], group null, horizon 13, notes}; Target optional `better`/`smallest_difference`/`spread_by` written after `units`, `censor_date` inside the start/end object; `columns.locations` [{"name","lat","lon"}], `columns.keep_levels` {column: [levels]}; `columns.features` `terms`, `word_pairs`, `tfidf`, `radius_km`, `location_clusters` {location: k}; `ALLOWED_VALUES["better"]`. Not pinned: explore's Report 0.4 section stubs and the Target-kind dispatch stub (nothing observable until 14 to 26 fill them), and the latitude/longitude cache types (`cache.py` is outside Files).
- Implement phase: built every 0.4 key in `rules.json` (sections, keys, defaults as later keys, `read_in`, ranges, sentences), `run_file.py` (checks, warnings, order, `target_name`/`is_time_to_event`, `capability_limits`) and its twin in the Dashboard's script (checks, order, a `target` field kind taking a column or JSON braces, `number_or_left_out`, the experiment and forecast panels); NODE_* re-recorded from a scratch Node 22 run of the generated page, every Run file matching Python. Choices left open: ranges horizon 4 to 52, terms 10 to 200, clusters 2 to 20, at most 7 kept levels; a time-to-event Target's name is "start to end" or "duration until event"; experiment and forecast each have one stub step and Report in `workflows.py` that refuse with "can be set up but not run" (their real steps belong in `steps_experiment.py`/`steps_forecast.py`, outside Files, for 23 and 27, which must then edit `workflows.py`); explore's Target-kind dispatch stub refuses a time-to-event Target in `steps_explore._targets_of`; explore's Report assembly shows `LATER_PARTS` (capability, time to event, text, locations) only once `_later_part_html` returns a body, and filling it is still a one-line assembly edit, since the section modules are outside Files. Outside-Files routine edits: updated older expectations in `test_run_file.py` (seven Workflows, columns' keys, broken sections) and `test_dashboard.py` (allowed values); regenerated `dashboard.html` and `docs/workflows.md`.
- Implement phase, left failing outside Files: explore's Run plan now reads `suite.search`/`suite.budget` (38's note), so the default Search plan runs in every real explore run; 14 tests in `test_steps_explore.py` and 3 in `test_report_explore.py` change (one more stop at the search plan, more models fitted, the Example Report at 5.6 MB past its 5 MB budget, a section order). These are the maintainer's to judge, not expectations to rewrite here, and the size budget is a regression. Also `tests/repo/test_copilot_files.py` (Copilot files 01 and 02 don't name `experiment`) and `test_copilot_eval.py` (a repair task's held refusal now lists `capability:...`), whose files belong to 30 to 34.
- Fix phase: the 17 failures in `test_steps_explore.py` and `test_report_explore.py` fail the same way at the base 76abdcc (a run of those files on `git archive 76abdcc`: the extra stop, the model lists, the 5.6 MB Example Report, the section order, `_replay_model_columns`'s `level`, the math domain and index errors), so they are dev's, not this ticket's; nothing changed for them. Left for 30 to 34, outside Files: Copilot files 01 (Studies and runs) and 02 (Writing a Run file) must name `"experiment"` and `"forecast"`, and `tools/copilot_tasks/07-fixing-a-refusal.toml`'s T0705 prompt must quote the refusal's new `suite.add` list ending in `capability:<column>:<LSL>:<USL>[:<target>]`.
- Review fixes: the experiment and forecast stub steps are now `_refuse_experiment_run` and `_refuse_forecast_run`, hinted `-> NoReturn`, and both Reports use `_refuse_not_built` directly, so `_no_report_yet` is gone. The two step functions stay separate because the overview names each step by its function, and `test_each_decision_and_only_a_decision_is_marked_in_the_overview` holds each one to a single row. `capability_limits` now unpacks the request's parts and reads each with `_number_or_none`; the Dashboard's `capabilityLimits` and `numberOrNull` match it. `_targets_warnings` checks `"smallest_difference" in target` first, and `_ordered_target` uses `is_time_to_event`. Regenerated `dashboard.html` and `docs/workflows.md`.
- Rows for the one-function table:
  | A Target's name, from a column or a time-to-event Target's columns | `run_file.target_name` | Reviewer |
  | Whether a Target is time-to-event | `run_file.is_time_to_event` | Reviewer |
  | A capability request's specification limits and target | `run_file.capability_limits` (the Dashboard's twin is `capabilityLimits`) | Reviewer |
  | Whether text spells a finite number | `run_file._is_number_text` | Reviewer |
- Declined, Speculative Generality (`LATER_PARTS`/`_later_part_html`): the ticket asks for explore's 0.4 Report sections to be stubbed in its assembly. Each filling ticket's edit is then one line.
- Declined, Primitive Obsession (a Target's `target` as `str | dict`): the value is the Run file's JSON, read and written as-is, which the standards allow as a plain dict. `is_time_to_event` is the one place that tells the two shapes apart. Repeated Switches follows from this.
- Answered, the parity of the time-to-event checks: `test_dashboard.py`'s 0.4 tests hold `every_0_4_shape_broken`, which covers the start/end shape with `censor_date` and the broken censor date, to `NODE_0_4_PROBLEMS`.
- Answered, Shotgun Surgery: the design spreads each new section across these files, so there is nothing to fix.
- For 21 and 11 to 13 (from the Spec review): two readers of `objective.targets[].target` outside Files still assume a column name. `comparing.py:96` uses `str(entry["target"])` and `report.py:1240` uses `names += [target["target"], ...]`. Each should use `run_file.target_name` once a time-to-event Target reaches it. `steps_explore._targets_of` refuses one before that can happen for now.
- Still open (not this phase): the beginner-reader report for the user-facing wording, and the Copilot files and T0705 failures left for 30 to 34.
- Wording: the [beginner reader report](../reports/03-beginner-reader.md) (its absolute worktree path written as "its worktree", since no tracked file holds a user path). Fixed: the not-built refusal (no "a experiment", and "set up" now says the Run file passes its check but the run can't start); the Dashboard's "Compare spread by", "Randomized by" ("empty where each Unit was assigned on its own"), three-way example (three factors, not the balance column `orders`) and location features ("for each row, the rows within 5 km of its location") help; `suite.add`'s help now shows a `capability:` request, its nominal value and an empty limit. Regenerated `dashboard.html`. Left for the user: saying experiment and forecast aren't built yet in the `new_run` docstring, README and notebook (stop 1), their placeholder rows in `docs/workflows.md` (2), a time-to-event Target no Workflow reads (3), `<target>` in the held `capability:` form (4), which groups `planned_shares` means with two factors (5), "the comparison with the best level" (8), "term" and TF-IDF (9), the forecast example and what `"count"` counts (11), CONTEXT.md's Workflow list without forecast and experiment's hypotheses (12), "the range it is made for", held by the tests (14), the after-Report advice (15), and the causal "effect"/"changes" and crossed-limits sentences.

- 2026-12-09, maintainer (finishing the build): the suite failed only on three Copilot checks this ticket made stale. Copilot files 01 and 02 now name `"experiment"` and `"forecast"` (01 lists them among the Workflows without saying they don't run yet, which their refusal says; three Terms lines tightened to stay under 9,000 characters), and T0705 quotes the refusal with the `capability:` form. The 17 explore failures the run saw at 76abdcc are fixed on dev (631aec9 and 65fb665), except the 5 MB Report bound, which 36 takes.

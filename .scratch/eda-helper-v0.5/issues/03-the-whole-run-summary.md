# 03: The whole Run summary, and Progress lines

Type: task
Status: resolved
Blocked by: 01, 02

## What to build

[D02](../decisions.md#d02---the-run-summary-is-the-one-record-of-a-run),
[D03](../decisions.md#d03---progress-lines). Folds in
`.scratch/explore-performance/issues/03-a-silent-models-step.md` (its printing part).

- **Every sitting kept.** Today a step that runs again in a later sitting replaces its lines
  (`run._run_step` writes them with the piece Checkpoint), so the full build's Run summary
  lost explore's 131.5-minute first pass of the models step. Keep each sitting's lines in
  `run-record.json` and `run-summary.csv`; the Report reads the latest sitting as now and
  shows the earlier ones as earlier.
- **Lines inside a long step.** For each Target, each model fit and each search stage of
  explore's models step, written to `run-record.json` as each ends, so a crash keeps them.
  The search's lines exist and are unused: `run_summary.search_rows_of` and
  `search_cost_artifact` are called only by tests. Wire them in, or replace them with the
  one shape this ticket gives every inner line.
- **Progress lines.** Each inner line is printed as it is written, with its time, step,
  Target and count: "[02:14:07] models · order_value · knn fit 9/14 (41 s)". Nothing is
  printed that isn't a line. The step's piece line ("done in N s") stays.
- **Other long steps.** Apply the same to any other step the profile (02's baseline) shows
  past a minute at the default scale, by Target: `segments_and_leads` and `confirmation` in
  explore, `held_out_tests` in periods, `forecasts` in forecast.
- `CONTEXT.md`'s Run summary and Progress line already say this; keep them true.

## Files

- `eda_helper/run.py`, `eda_helper/run_summary.py`, `eda_helper/checkpoints.py`: every
  sitting kept; the inner lines' one shape; the printed Progress line.
- `eda_helper/steps_explore_models.py`, and the other long steps' modules the baseline names
  (`steps_explore_segments.py`, `steps_explore_confirmation.py`, `steps_periods.py`,
  `steps_forecast.py`): their inner lines.
- `eda_helper/report_library.py`: the Run summary's section, earlier sittings shown as
  earlier. Not the other `report_*` modules, which 09 owns this stage.
- `tests/toolbox/test_run.py`, `test_run_summary.py`, `test_checkpoints.py`,
  `test_steps_explore.py`, `test_report_history.py`, `tests/toolbox/end_to_end.py`, and the
  long steps' own test files.
- `CONTEXT.md` (Run summary, Progress line) only if a definition needs one word changed.
- `eda_helper/suite_models.py`, `eda_helper/steps_explore_model_rows.py`, `eda_helper/comparing.py`, `tests/toolbox/explore_walks.py` only as the Comments say, and their test files (the maintainer's answers).
- This ticket.

## Done when

- A small explore walk's Run summary holds a line for each Target's model fits and search
  stages, and a walk stopped at the models Decision and carried on keeps both sittings.
- The printed lines in a walk's captured output equal its inner Run summary lines, one for
  one.
- The byte check passes, but for the Run summary's own files and the Report pages that show
  them, which are this ticket's change; list them in the Answer.

## Comments

The baseline (`runtime-history/2026-12-19-a559956.md`) names the long steps: explore's `models`
(2,189 seconds at 9,941 orders), `segments_and_leads` (1,980) and `confirmation` (154), periods'
`held_out_tests` and forecast's fitting step (about 40 each). Explore also spends 1,479 seconds
outside its steps, almost all in its third sitting, which the whole-run summary should make
visible.

- Tests phase: `test_run.py` (`test_a_step_that_runs_again_in_a_later_sitting_keeps_each_sitting_s_line`, `test_the_report_shows_the_latest_sitting_s_line_as_now_and_the_earlier_one_as_earlier`) pin every sitting kept through `Run.go` (`run-record.json`, `run-summary.csv`, the published Run summary section); `test_run_summary.py` (`test_a_progress_line_is_its_line_s_time_step_target_count_and_seconds`, `test_the_run_plan_s_rates_read_each_piece_s_latest_line_never_an_earlier_or_inner_one`) pin the new `run_summary.progress_line(line)` and `earlier_rates` over kept lines; `test_steps_explore.py`'s six tests from `test_a_walk_stopped_at_the_models_decision_and_carried_on_keeps_both_sittings` to `test_a_crash_inside_the_models_step_keeps_the_lines_written_before_it` pin, on the small walk, the inner lines' one shape (a `RunSummaryRow` of its step whose piece is "<Target> · <what> <k>/<n>", fits as "<model> fit", search stages naming "search"), each sitting's models lines, segments/confirmation lines by Target, printed Progress lines equal to the record's inner lines, and a crash keeping lines written. Existing expectations the inner lines will make wrong are the implementer's to update: `test_the_models_step_counts_the_fits_it_ran_of_each_model`, `test_each_explore_step_leaves_no_size_of_its_stated_cost_not_known` and the `search_rows_of` tests if it is replaced. Periods' and forecast's inner lines are left unpinned (walk cost).
- Implement phase: every sitting is kept. `run._record_piece` appends lines and never replaces them, and `run_summary.latest_of` tells the run as it is now from earlier lines. The Report shows earlier lines in a second collapsed table after the run as it is now, `earlier_rates` reads only each piece's latest piece line, and the caption adds what earlier sittings took. Inner lines have one shape: `checkpoints.inner_part`/`inner_parts`/`write_inner_line` (L1, so any module can mark a part) send "<Target> · <what> <k>/<n>" to the runner's `lines_inside` writer, which records each to run-record.json as it ends and prints `run_summary.progress_line`. Inner lines are written in these places: the search's stages and halving (`_SearchLines`, models step), "models fitted again" (segments and confirmation), and each view's "segments" / "segments again". Routine edits: `test_the_models_step_counts_the_fits_it_ran_of_each_model` and `stated_work_not_counted` now skip inner lines. Left open: per-fit lines need `suite_models.fitted_models_of` (not in Files); the small walk's search is "off", so the search-stage half of `test_each_sitting_of_the_models_step_holds_each_target_s_fits_and_search_stages` can't pass; `comparing._step_seconds_of` sums every line; `search_rows_of`/`search_cost_artifact` are still unused; periods' and forecast's lines are not done.
- Fix phase: the Report's summary for the run as it is now keeps "Open the <n> lines of the Run summary", and the earlier lines' explanation moves into their collapsed summary, which keeps `report_library.py` within its siblings' size. `_SearchLines` is a plain stateful class, not a mutable dataclass. Two lines in the tests phase's code (`test_run_summary.py` import, `test_steps_explore.py` comprehension) were re-wrapped for ruff's E501, with no change to what they assert.
- Review fixes: `latest_of` reads each line through `_is_now`; one `run_summary.latest_piece_lines(lines, key)` serves `earlier_rates` and `_measured_sentence` (its argument is now `lines`, the kept ones `now`); the Report names its mask `is_now`, a pandas Series inverted with `~`; `SEARCH_PIECE_WORK` is `INNER_LINE_WORK` (the `test_run_summary.py` reference renamed with it); the fits again run in their own `_fitted_again`, with no re-indent. Periods' `held_out_tests` writes one "<Target> · Periods tested k/n" line for each search, and forecast's `forecasts` writes one "<measure> · forecast k/n" line for each measure. The search's last stage line is now also written when the search ends with no halving.
- Declined, Standards: (4) no shared timer, because a stage's line sums the seconds of fits interleaved with other work, a different measure from `inner_part`'s one span; (8) the "1/1" stays, because every inner line has one shape and its count; (baseline) no `InnerPart` record or `RunSummaryRow` field, because that changes the run-summary CSV's columns beyond a review fix; `sizes | result.sizes` equals `sizes_of(..., step_sizes=result.sizes)`, which returns `sizes | step_sizes`, and the runner computes the sizes once because the inner writer needs them before the step returns.
- Declined or left open, Spec: (1, 2) per-fit lines need a mark inside `suite_models.fitted_models_of` (and `steps_explore_model_rows._fit_model_rows`), and neither file is in Files. The small walk's search is "off", so the tests phase's search-stage half can't pass either. (4) `search_cost_artifact` is not wired in, because it needs the search's budget, fit count and plain/best scores as one run-wide Artifact, and removing it removes the Report's search-cost section; the maintainer decides between the two. (5) `comparing._step_seconds_of` should sum `run_summary.latest_piece_lines`, but `comparing.py` is not in Files. (6, 7) The Answer, the byte check and the Status belong to the finish phase. (c) A crash inside a part ends no line for that part, the same as `inner_part`.
- Wording phase: the beginner reader's report is [reports/03-beginner-reader-first.md](../reports/03-beginner-reader-first.md) (its scratch path written as `<scratchpad>`, since no tracked file holds one). Fixed: the Report's intro counts the inner parts and splits the total into the run as it is now and the earlier lines (stop 1); the earlier toggle reads "Open the <n> earlier lines, from sittings before the one that last ran its piece" (9); the caption names "<piece> · <what> <k>/<n>" as the kth of n parts, with examples that are written (one stage of the search, the Segments for one class), says an inner line shows its piece's memory peak so far and its piece's rows and columns, and that printed Progress lines show the end on the computer's own clock (2, 3, 8, 11); an inner row's Operations reads "in its piece's line" (6); the Segments lines read "Segments for each class k/n" for a Target of classes, else "Segments 1/1", and confirmation's add " again" (4); "the models step's models fitted again" (5); "Earlier sittings also spent <t>, not in that total, on pieces a later sitting ran again"; `progress_line`'s docstring example is a line the run writes. Left for the user: per-fit lines in the models step, the bracketed time's label (the tests phase's pattern pins "[HH:MM:SS]"), parts listed under their piece, the step's title in Progress lines, Periods' and the search's count gaps, time outside steps, the glossary's "knn fit 9/14" example.
- Second fix phase: `run_summary.latest_piece_lines`' `key` is keyword-only, so its lambdas stand as `key=` (the standard's lambda rule); `run_summary.now_and_earlier` splits the Run summary's lines for the Report, and `_run_summary_html` and `_search_cost_html` are tightened, so `report_library.py` is back within its siblings' size (564) with the same page text. The models step writes one "<Target> · models fit 1/1" line around the plain fits (`_with_interaction_fits`), so a crash keeps a models line written before it; one line for each model's fit still needs a mark inside `suite_models.fitted_models_of`, not in Files. Left failing: `test_each_sitting_of_the_models_step_holds_each_target_s_fits_and_search_stages`' search half, since the small walk's search is "off" (`tests/toolbox/explore_walks.py`'s `new_explore_run`, not in Files), and `test_row_loops.py`'s loop in `report_explore_cards._cox_formula_html`, from dev's 31b19a6 (`any(... for column in shown.columns)`), not this ticket's and not in Files.
- Finish phase: not committed. The suite failed on two tests: `test_row_loops.py`'s Toolbox row-loop check (the loop in `report_explore_cards._cox_formula_html` came from dev's 31b19a6) and the search half of `test_each_sitting_of_the_models_step_holds_each_target_s_fits_and_search_stages` (the small walk's search is "off"). The ticket stays open for the maintainer.
- Maintainer's answers (all implementation, none a decision of the user's):
  - **Per-fit lines are this ticket's** ("each model fit", and the user's own example,
    "model x fit 2/60"). Files now add `eda_helper/suite_models.py` (`fitted_models_of`) and
    `eda_helper/steps_explore_model_rows.py` (`_fit_model_rows`) for the mark around each
    model's fit, and their test files. Replace the "models fit 1/1" line with one line per
    model: "<Target> · <model> fit <k>/<n>".
  - **`comparing._step_seconds_of`** sums `run_summary.latest_piece_lines`: Files add
    `eda_helper/comparing.py` and its test file.
  - **`search_rows_of` and `search_cost_artifact` are removed**, with the Report's
    search-cost section and their tests: the ticket's "or replace them", and nothing calls
    them, so no Report a run makes loses anything. The search's stage lines replace them.
  - **The search-stage test** turns the search on in its own run:
    `explore_walks.new_explore_run` already takes `search=` (its docstring: "a test of the
    search turns it on in a run of its own"), so pass it there; no walk default changes.
  - **The row loop in `report_explore_cards`** is fixed on dev; this branch takes it from dev.
  - The "1/1" stays and no `RunSummaryRow` field is added, as the builders declined.
  - The reader's points that stay inside these Files are the builder's to take: the
    bracketed time's label in the caption, and CONTEXT.md's Progress line example if it no
    longer matches a line a run writes. Time outside steps is ticket 11's (how this run ran).
- Implement phase (maintainer's answers): `suite_models.fitted_models_of` writes one "<Target> · <model> fit <k>/<n>" line for each model it fits (the model's fitted name, such as "knn (full)", counted over every list and row it plans), replacing the "models fit 1/1" line; `_fit_model_rows` needed no change, and the Bayesian network's fit stays uncounted, since it is outside that n. The fits again in segments and confirmation keep their "models fitted again 1/1" line, with each model's fit line inside it. `comparing._step_seconds_of` sums `run_summary.latest_piece_lines` (its sentence says "each from the latest sitting that ran it"). `search_rows_of`, `search_cost_artifact`, `search_cost_warning`, `SEARCH_COST_ID` and the Report's search-cost section are removed, with their tests in `test_run_summary.py` and `test_report.py` (routine: tests of removed code). The search-stage test runs its own explore run with `search="default"` and a 2-minute budget on a copy of the small walk's Study (`new_explore_run`, no walk default changed; about 3 minutes, so marked `slow`). The caption names one model's fit among its examples and says each Progress line starts with its line's end, in brackets; CONTEXT.md's and `inner_piece`'s example read "knn (full) fit 9/14". Left for the maintainer: `docs/agents/standards.md`'s one-function row for `run_summary.search_cost_artifact`/`search_cost_warning` (not in Files) fails `test_each_function_the_one_function_table_names_is_in_the_toolbox` until removed; the row loop's fix from dev is a merge this phase doesn't make.
- Fix phase: regenerated `eda_helper/guide.html` with `tools/build_guide.py` (CONTEXT.md changed its sources; routine). `test_preview_bytes_scale_with_graph_size` was millisecond timing noise and passes on rerun, no change. Blocked: `test_each_function_the_one_function_table_names_is_in_the_toolbox` needs `docs/agents/standards.md` line 321 (the `run_summary.search_cost_artifact`/`search_cost_warning` row) removed, not in Files.
- Review fixes, Standards: (1) the packet lines' step, piece and sitting are read by one `run_summary.packet_line_key`, which `earlier_rates` and `comparing._step_seconds_of` both pass to `latest_piece_lines`, the one entry point for "the run's latest piece lines" (`_measured_sentence` reads `RunSummaryRow` fields, so its key stays); the one-function table's row for it is `docs/agents/standards.md`'s, not in Files. (2) The Report cell tells an inner line by `checkpoints.is_inner(piece)`, no longer by comparing its stated-cost text. (3) `latest_piece_lines` indexes its keys plainly, and `_SearchLines` holds one `open_stage` (stage and start) in place of two fields that moved together. Declined: inner-line naming stays in `checkpoints` (L1), so every step's module and `suite_models` can mark a part without a layer break; `is_inner` reads the " · " separator, which a Target name made by `inner_piece` always has and a piece's own name never does, and `WHOLE_PIECE` "all" is the step's own piece name, read only with the step; `inner_part`'s "a part that raises ends no line" is what its plain `yield` does, the same as Python's own context managers, so no try/except is added; `inner_row_of` and `run_summary_row_of` build different lines (no operations versus stated cost), and `_SearchLines.halving` keeps the search's stage line written first, so both stay.
- Review fixes, Spec: the Answer, byte check and Status are the finish phase's. `docs/agents/standards.md:321`'s row for the removed `run_summary.search_cost_artifact`/`search_cost_warning` is not in Files, so `test_each_function_the_one_function_table_names_is_in_the_toolbox` stays failing until the maintainer removes it. Periods' lines are one per search and forecast's one per measure, each prefixed with its Target or measure, the parts those steps' time grows with; segments' and confirmation's lines count segments and fit groups within each Target.
- Second wording phase: the beginner reader's report is [reports/03-beginner-reader.md](../reports/03-beginner-reader.md) (its scratch path written as `<scratchpad>`; the first reader's report moved to `03-beginner-reader-first.md`). Fixed: the caption's first sentence counts the parts inside a piece and each sitting (3); an inner line is named "<Target> · <what> <k>/<n>", a part inside a piece of its step, for its Target (in forecast, its measure) (1); a part can hold parts of its own, so a sum of the seconds counts some time more than once (2); an inner row's Stated cost and Operations both read `INNER_LINE_WORK`, "counted in its piece's line" (8); the earlier toggle says "each piece" (9); "every model fitted again" (7); `comparing`'s step times say "each piece from the latest sitting" (12); CONTEXT.md's Progress line example starts with its bracketed time (11), and `eda_helper/guide.html` is regenerated with `tools/build_guide.py` (routine). Left for the user: "The steps took <t> in all" (what "in all" covers), the caption's n against the shown table, line volume of refits' fit lines, "fit" for a rebuilt quantile model, the silent time after a Target's last fit, the step's code name in Progress lines.
- Second finish phase: not committed. The suite fails on `tests/repo/test_standard.py::test_each_function_the_one_function_table_names_is_in_the_toolbox`, since `docs/agents/standards.md`'s one-function row names the removed `run_summary.search_cost_artifact`/`search_cost_warning` (not in Files; the row should also name `run_summary.packet_line_key`/`latest_piece_lines`). The workflow's run of the slow tests near the change also failed; this phase did not rerun them. The ticket stays open for the maintainer.
- Maintainer's fix after the finish phase: the standard suite found a narrowed run writing
  "shallow_tree (full) fit 4/12" for a model `suite.only` leaves out. With `suite.only`, the
  models step fitted every always-run model and then dropped those outside it
  (`_kept_fits`), a cost older than this ticket that its lines made visible. Now
  `suite_models.fitted_models_of(kept=...)` plans only the kept rows and `_kept_fits` is
  gone, so a narrowed run neither fits nor writes a line for a dropped model; a run without
  `suite.only` is unchanged. The narrowed Report's test leaves out the Run summary's earlier
  lines, which rightly name every model of the copied run's first sitting. Standards.md's
  dead search-cost row is replaced by rows for `latest_of`, `latest_piece_lines`,
  `packet_line_key`, `progress_line` and `inner_part`. Both review axes ran on these changes:
  no hard finding; taken, the `planned` line split and the `packet_line_key` row; declined, a
  wrapper hiding `packet_line_key` (one caller) and importing the earlier lines' wording into
  the test (the test asserts the table exists, so a wording change fails loudly).
  Standard suite: 9,970 passed. Nearby slow tests: passed.

## Answer

Built as the Comments say, committed as `9a1380a`. The byte check against `a59ebe2`
(`tools/byte_check.py check a59ebe2`): 18 of 1,870 files differ once per-run noise is out, all
this ticket's change and nothing else. They are each Workflow's `packet/table/run-summary.csv`
(in the run's packet and its Report's: the inner lines, and every sitting kept, so prepare's
reads 16 lines in 5 sittings where it read 8 in 2) and the Run summary section of each Report's
`library.html` (its count of lines and sittings, and the earlier lines' table). No other Report
page, Data packet table or graph changed.

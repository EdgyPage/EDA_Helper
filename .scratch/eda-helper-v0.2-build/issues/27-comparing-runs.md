# Comparing runs

Type: task
Status: resolved
Blocked by: 11, 14, 24

## What to build

D44 Q18, the 0.2 part (the paired difference is 0.3's ticket 45):

- `compare_with: "<run name>"` (ticket 11's key) is refused unless the earlier run is a
  finished run of the same Workflow in this Study.
- The newer Report gains a "Compared with <run>" section showing what differs in the two Run
  files, section by section; each shared Target's model scores side by side, each with its own
  interval; the two Run summaries' times per step.
- Worded as description ("scored 0.81 here, 0.78 there"), never as one run beating the other.
- Read from the two runs' Data packets only, so it costs seconds.

## Files

- `eda_helper/comparing.py`, `eda_helper/report.py` (the section in the shell)
- `tests/toolbox/test_comparing.py` (new), `test_report.py`

## Implements

D44 Q18.

## Done when

- Two runs of the example, the second with a changed setting, give the section; a run naming an
  unfinished run, or another Workflow's, is refused with the reason.
- Each sentence describes each run ("scored 0.81 here, 0.78 there") and none ranks one run
  over the other; the Report passes `report_checks`.
- The section reads only Data packet files (a test with the Clean dataset removed).
- The section and refusal: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
- Tests phase: `tests/toolbox/test_comparing.py` (new) runs a made-up explore/prepare Workflow through the real runner, its Report the shell's `report_page`, and pins the seam `comparing.compared_with_html(study_folder, run, earlier) -> str` (the section body; refuses with the run's name and the reason: not in "this Study", not "finish"ed, another Workflow's) and the shell's section `<section id="compared-with"><h2>Compared with <run></h2>` (Run-file differences by key with both values, each shared Target's scores side by side in one line with both intervals at each run's own level, per-step seconds summed over pieces, no ranking word, `report_checks` clean, no Clean dataset in the Study); one `slow` test runs the example twice (second at confidence 0.9) and rewrites the Report with the Clean dataset removed. `test_report.py` adds two through `report_page` (no section for `compare_with: null`; a run the Study lacks is refused). The refusal comes when go writes the Report: an earlier refusal at go's start would need `run.py`, outside Files.
- Implement phase: `comparing.compared_with_html` reads only the two runs' Run files and Data packets (csv, not pandas: `pd.read_csv` is the offline policy's library fetcher); "finished" is the Run summary in the Data packet, as `run_summary.earlier_rates` reads it; the shell adds the section after the Workflow's own sections (`report._compared_with_sections`). Choices left open: Run-file differences reuse `run_file.changes_between` ("was X, now Y"), leaving out `proposals`, `compare_with` and each Decision's `date`; scores pair rows by (model, class) over every `<measure>` with `_low`/`_high`, skip a measure neither run scored, and each Target's list is collapsed; a step only one run ran says "not run" there; naming this run itself is refused too. Left: the slow test's ranking-word check fails on explore's own step titles ("predict worse than the rest", "Score the best models"), which the step times name: a test or title change, not mine to make. Refactor for its owner: `_packet_lines` and `run_summary.earlier_rates` both read a packet CSV by id; one reader in `artifacts.py` would serve both. Wrapped three tests-phase lines in `test_comparing.py` to 96 columns for ruff.
- Review fixes: fixed in `comparing.py`: each Run file is read once (`_run_files_of`, refusing in the same order); the five-argument clump is one `_ComparedRun` record (folder, Run file, `where` it is said: "here" or "in <run>"), which also holds each run's level and Targets, so `levels` is gone, the "not run here"/"not run in X" switch is one `_seconds_text`, and `here`/`there`/`there_by_row`/`_finished_run_of` are renamed; `NOT_COMPARED_DECISION_KEYS` is gone (`decision.pop("date")`). In `report.py`, `.comparing` (and the older stray `.text`) imports are in sorted place.
- Review declined: one packet-CSV reader for `_packet_lines` and `run_summary.earlier_rates` needs `artifacts.py`/`run_summary.py` and a standards row, all outside Files: left for the maintainer. `_number_of` stays: `cache.measure_values` reads a pandas column with its column type, `artifacts.json_number_of` goes the other way (float to JSON), neither reads one CSV text. `_compared_part_of` beside `run_file.changes_between` would be in `run_file.py`, outside Files. `["objective"]["targets"]` is how every Report reads the Targets (no accessor exists; making one is a cross-file refactor); here it is read once, in `_ComparedRun.targets`. The `study_folder is None` guard stays: the runner always gives the Study folder, so None is only a Report built outside a run (tests), where nothing can be compared. The self-naming refusal stays: naming the run itself is not an earlier run, as the ticket's own words say. Run-file leave-outs and score pairing are as the implement phase's comment records.
- Review: still blocked: the slow `test_two_runs_of_the_example...` finds "worse" and "best" in explore's own step titles (`workflows.py`: "predict worse than the rest", "Score the best models"), which the step times name and the fast test needs named. These describe the step, not a run beside another, but meeting the test takes rewording those two titles in `workflows.py` or the slow test leaving step titles out, both outside this phase's edits. The refusal at Report time (not go's start), the beginner reader and the Definition of done are the maintainer's later steps.
- **Beginner reader:** [report](../reports/27-beginner-reader.md) (saved as given, its worktree and scratchpad paths written as `the b27 worktree` and `<scratchpad>`). Fixed in `comparing.py`: every refusal now ends by saying run.go() run again keeps its steps from their Checkpoints and writes only the Report (stop 1's message half); "a explore run" is "an explore run" (`_run_of`, stop 2); "hasn't finished" says "it has no Report yet" (stop 3); each score line says where before the number ("here 0.81 (...); in run-x 0.78 (...)", stop 8); step times sit in parentheses after the title (stop 9's colon); the Checkpoint sentence says "the seconds it took when it ran, not 0" and a sentence says a step's time varies with how busy the computer was (stops 10, 11); where the levels differ, a sentence says a lower level's interval is narrower, so only one holding 0 may come from the levels alone (stop 14); the module docstring's "split, cleaned and chosen" is "read, split and chosen" (stop 13). Left for the user: the refusal at go's start, before the steps (stop 1, `run.py`, and `refusals.py:3`'s rule), and the Dashboard intro (`dashboard.py:400`) and `run_file.py:86-87` saying the earlier run must be finished and of the same Workflow; a line saying every estimate matches (stop 4); measure labels as the run's own Report gives them, which have no shared map (stop 5); rounding noise such as 4.441e-16 shown as a score (stop 6); "(full)" (stop 7); a long list setting's difference (stop 12, `run_file.changes_between`); whether the runs read the same rows (stop 13); citing each Artifact id (stop 15); Confirmation-part scores (stop 16); the level labels read from each run's current Run file, not its scores table; "The two Run files hold the same settings" saying nothing of the data; and "worse"/"best" in explore's step titles (`workflows.py`, stop 9).
- Maintainer: the slow example test now takes explore's step titles out before it looks for ranking words (the titles name steps, not runs), and its last check calls `compared_with_html` before and after the Clean dataset and its column caches are removed, since re-rendering the whole explore Report needs the lineage it removed. `--full` on `test_comparing.py` and `tests/repo` passes.

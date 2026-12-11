# Copilot files 02, 05 and 08 for 0.4

Type: task
Status: resolved
Blocked by: 14, 21, 24, 26, 29

## What to build

0.4's keys and readings taught in the existing files (G7, as corrected):
02 (writing a Run file: a time-to-event Target, `better`, `smallest_difference`, `spread_by`,
`columns.locations`, `capability:`, the text and location settings), 05 (reading a Report:
the detectable difference, "alike", capability, the best level and its four readings,
Kaplan-Meier and censoring) and 08 (choosing models: `cox` and Harrell's C).

## Files

- copilot/02-writing-a-run-file.md, copilot/05-reading-a-report.md, copilot/08-choosing-models.md
- tools/copilot_tasks/ (their tasks)

## Implements

G7.

## Done when

- The Copilot files' structural checks pass; its tasks are in the file's task set; the file under 9,000 characters. The simulated rounds run once, in 35.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: `tests/repo/test_copilot_files_02_05_and_08.py` pins, through the three Copilot files' text, their JSON blocks and `copilot_eval.tasks_from_text` over their task sets, what 02 (time-to-event Target shapes, `better`/`smallest_difference`/`spread_by`, `columns.locations`, `capability:`, text and location settings), 05 (detectable difference, alike, Cpk, best level's four `READINGS`, Kaplan-Meier, censored) and 08 (`cox`, Harrell's C) now teach, with dev and held-out tasks for each; the folder's checks stay in `test_copilot_files.py`. 39 fail for the missing teaching, 3 (no planning record) pass. Note for the build: 0.3's `test_copilot_files_08_and_02.py::test_each_task_set_gains_two_to_four_tasks` caps 08 at 10 tasks and 02 at 12 (now 9 and 11), so it needs its bound updated if 32 adds more.
- Implement phase: 02 teaches `better`/`smallest_difference`/`spread_by` (R3), both time-to-event shapes (R18), `columns.locations` (R19), the text and location settings (R17) and `capability:` requests (R11), all shown in W1; 05 teaches the detectable difference and "alike" (R6), capability with Cpk (R15), the best level's four readings (R16) and Kaplan-Meier with censored Units (R17); 08 lists `cox` as always run and reads Harrell's C against the Kaplan-Meier baseline's 0.5 (R13). Choice left open: to fit 9,000 characters, 02 dropped its `split` and combination examples (R9 now says to copy `split` whole from `run.json`; R10 and R14 describe combinations and periods in words), 05 dropped its Lead example (R7 keeps the rule), 08 the Model library page's row description. New tasks: T0212-T0215, T0513-T0516, T0810-T0811 (T0513's made-up Report adds a Methods appendix line, since a Report's not-detected sentence never writes "alike").
- Outside Files (routine): `tests/repo/test_copilot_files_08_and_02.py` and `tests/repo/test_copilot_files.py` now count only 0.3's tasks (ids up to 0.3's last) in their 0.3 two-to-four-tasks checks, which 0.4's added tasks broke; `docs/copilot-eval.md`'s task counts set to 132 (02: 15, 05: 16, 08: 11).
- Review fixes: 05 now defines AUC and Harrell's C in R11 (the share of pairs ranked rightly; 0.5 is chance) and capability with Pp, Ppk, Cp and Cpk in R15; 02's R11 names `<LSL>`/`<USL>` as the lower and upper spec limits and gives the trailing `:<target>` in the pattern; 08 defines a Unit where the time-to-event Target first uses it. Room came from wording trims (05's Objective, Output, Steps 1, R12 and W1; 02's C1, Output and R17; 08's R13 and C5); all three stay under 9,000. T0513's Methods line now quotes the real Methods section, which copies the guide entry "The detectable difference, power and equivalence (TOST)" and its "alike" sentence. The test file names the eight new-edit predicates once (`NEW_EDITS`) and holds the list and time-to-event checks in `as_list` and `names_time_to_event`.
- Declined (Standards): one shared source of per-version task counts, and a helper for `int(task.id[-2:])`. Both would span `test_copilot_files.py` and `test_copilot_files_08_and_02.py`, which are outside this ticket's Files, so they belong to a refactor of their own. Declined: renaming the test file. It follows the `test_copilot_files_<files>.py` pattern of its siblings, and its docstring names 0.4.
- Answered (Spec): the cuts to 02's `split` and combination examples stay. R9 still says to copy `split` whole from `run.json` and lists its keys, and R10 lists the keys and operations of `combinations`. The simulated rounds in 35 measure whether Copilot still writes them. The beginner reader and the Status line are left for the finish phase.
- Wording: the [beginner reader report](../reports/32-beginner-reader.md) (its worktree path written repo-relative). Fixed in 02: R17's `radius_km` counts `sites.csv`'s sites within it, not rows (1); R18 says an empty end is censored at `censor_date`, else the latest date, and the event column is 1/0 (2); R9 names `method`'s `"auto"` (3); `location_clusters` is clusters per location `name` (6); R11's target is optional and an empty limit is a one-sided spec (7); "two or more" (8); `"day"` sits by the grain (9); a Derived set is a column a run made (10); `terms` is a count (11). In 05: R16's readings say "tied for" (13); R15's Ppk is the nearer limit's distance from the mean over 3 SD, Pp over 6 SD, against 1.33 (12); R6 quotes any detectable difference given, as what the rows would have detected 80% of the time (14); R17's days are 30, 90 and 365 (15); a censored Unit counts until last seen (16). In 08: the Kaplan-Meier baseline's 0.5 is chance by design (18). Room for these came from "Load it alone in a new chat." (02, 05) and 05's Output 1 dropping "each number with its Artifact id", which R2 and C2 still require. Left, for want of room under 9,000 characters: 4 (a yes/no Target's `smallest_difference` units), 5 (what `spread_by` names), 17 (AUC's pairs), 12's percentile and one-sided capability cases, and 19 (which default models fit a time-to-event Target).

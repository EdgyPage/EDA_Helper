# Copilot files 10 and 11

Type: task
Status: resolved
Blocked by: 33, 44, 45, G16

## What to build

A run's models afterwards, describe and comparing runs, taught for 0.3 as G16 lays them out,
tasks written before each file is tuned.

- **10, a run's models afterwards**: the prediction table's prediction interval,
  `prediction_set` and `decision` columns, and the new `uncertain_because` reason.
- **11, describe and comparing runs**: describe's Gaussian graphical model, unusual rows and
  drift; the paired difference, and the sentence when it can't be made.
- Each file under 9,000 characters; each new task in its file's task set.

## Files

- `copilot/10-a-run-s-models-afterwards.md`, `copilot/11-describe-and-comparing-runs.md`
- `tools/copilot_tasks/10-a-run-s-models-afterwards.toml`,
  `tools/copilot_tasks/11-describe-and-comparing-runs.toml`

## Implements

D33 Q18; D34 Q22; D46 Q2; D45 Q23, Q24; G16.

## Done when

- The Copilot files' checks pass; each file under 9,000 characters.
- The changed text: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **Simulated Copilot rounds move to 0.4's release check** (the user, 2026-12-08): this ticket keeps only the Copilot files' structural checks and its tasks (each new task in its file's task set). The simulated rounds for every Copilot file 0.3 and 0.4 change run once, in 0.4's release check (`.scratch/eda-helper-v0.4-build/issues/35-the-0.4-release-check.md`).
- 2026-12-10, tests phase: `tests/repo/test_copilot_files_10_and_11.py` (new, outside Files: the two files' own tests, as 42 kept its own beside `test_copilot_files.py`) pins both files through their text and `copilot_eval.tasks_from_text`: 10 names `prediction_interval_low`/`_high` (worded as a prediction interval, set apart from a coefficient's), `prediction_set`, `decision` (from the stated costs) and the pooled `uncertain_because` reason; 11 cites `table:gaussian-graphical-model`, `table:unusual-rows` and a PSI drift table, teaches the paired difference on Validation rows with its "flattering" caveat, and the "can't be compared row by row" sentence beside the Clean dataset and Split; neither names a planning record; each task set grows by 2 to 4 from 6, some held-out, covering those. 18 fail for the missing text and tasks; 5 guards pass. The builder will also need `docs/copilot-eval.md`'s task counts (rows 10 and 11 and the total).
- 2026-12-10, implement phase: file 10 gains R12 to R15 (the prediction interval set apart from a coefficient's, `prediction_set`, `decision` from the stated costs, the pooled `uncertain_because` reason) and a Grouping column term, routed from P5; file 11 gains a Split term, P6/P7 and "Rules for reading these Reports" (R14 describe's Gaussian graphical model, unusual rows and PSI drift tables by id; R15 the paired difference on Validation rows with its flattering caveat; R16 the "can't be compared row by row" sentence), and Output/C4 now allow a sentences-only reply. To stay under 9,000 characters (CRLF) both files were tightened elsewhere (file 10 at 8,975, file 11 at 8,991): shorter Terms, R1 to R11 wording, file 11's Steps and W2's notes strings; no rule was dropped. Tasks: T1007 (dev), T1008, T1009 (held-out) in 10; T1107 (dev), T1108, T1109 (held-out) in 11, report explanations except T1009. Outside Files: `docs/copilot-eval.md`'s task counts (10 and 11 to 9, total 119). Left for 00-start-here's owner: its routing names no request for describe's new tables or a paired difference to file 11.
- 2026-12-10, fix phase: outside Files, measured `tests/repo/test_copilot_files_10_and_11.py`'s time into `tests/file_seconds.json` (`--durations=0 --durations-min=0`, then `tools/ci_shards.py measure-log`).
- 2026-12-10, review fixes: renamed the test's `TASKS_BEFORE` to `TASKS_BEFORE_0_3`, the name `test_copilot_files.py` gives the same value.
- Declined (Standards, duplicated helpers): `text_of`, `tasks_of`, `passages_of` and `PLANNING_RECORD` repeat the ones in `test_copilot_files.py` and `test_copilot_files_08_and_02.py`, but one shared helper means editing those two files and adding a module, outside this ticket's Files; left to the maintainer. `export_main.planning_references` can't replace `PLANNING_RECORD`: it misses `.scratch`, bare `G16` and `D33`, so the switch would loosen the check.
- Declined (Standards, `int(task.id[-2:])`): `copilot_eval.TASK_ID` fullmatches every id as `T` and four digits, so the slice can't drift silently; it is the sibling test's shape too.
- Declined (Standards, prose by substring): the tests pin the wording the ticket asks the files to teach; a match on it is the check.
- Declined (Standards and Spec, `card["conformal"]`, `card["decision"]`): both are public, named in `FittedModel.predict`'s docstring (`eda_helper/predictions.py`).
- Declined (Standards, `0.0` seconds): measured, not a placeholder; `tools/ci_shards.py` rounds to 0.1 s and the file reads text only, like `test_copilot_forecast_file.py` at 0.0.
- Open for finish (Spec): the beginner reader's report is not yet linked; that runs in the Definition of done, not in this phase.
- 2026-12-10, wording phase: the beginner reader's report is [reports/46-beginner-reader.md](../reports/46-beginner-reader.md).  Saved verbatim except the worktree path, written relative to the repo. Fixed its wording stops 2 to 4 and 6 to 11, 13 (unusual rows are Training rows least like the rest), 14 (R15's difference as a sentence), 15 to 17 and 19, plus "likeliest" for stop 5's two-class wording; to make room under 9,000 characters, dropped file 11's opening sentence that repeated Steps 2 and 4, shortened file 10's R2 to "If several fits match" and R9's `chosen_by_only` line. Left for the user, since each changes what a sentence claims: the version label (stop 1), R14's missing "no `decision` column when a threshold failed its calibration check" and the threshold or least-expected-cost rule (stop 5), R3's "refits" against "tries refitting", R14's size readings or guide pointer and when robust Mahalanobis distance runs (stops 12, 13), R15's dropped "the difference describes these rows" (stop 14), "explore runs only" for the paired difference (stop 18), and a size reading for T1107's PSI 0.27.

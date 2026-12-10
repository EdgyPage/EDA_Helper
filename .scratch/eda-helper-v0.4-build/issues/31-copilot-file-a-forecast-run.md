# Copilot file: a forecast run

Type: task
Status: resolved
Blocked by: 23, 28

## What to build

A new Copilot file teaching a forecast run, with its tasks, measured by the Copilot
evaluation (G7).

## Files

- copilot/ (new file)
- tools/copilot_tasks/ (its tasks)

## Implements

G7.

## Done when

- The Copilot files' structural checks pass; its tasks are in the file's task set; the file under 9,000 characters. The simulated rounds run once, in 35.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests (tests phase): `tests/repo/test_copilot_forecast_file.py`, 8 tests, through the files themselves and `copilot_eval.tasks_from_text`: the file is `copilot/13-a-forecast-run.md` (30's experiment file takes 12), starts `new_run("forecast", ...)` and `.go()`, names each `forecast.<key>`, each way (sum, mean, count) and each method in `forecasting.METHODS`, names only real Run file keys, its JSON blocks pass `problems_in_run_file` for forecast, and its task set holds a forecast `run_file_edit` in dev and held-out, a `new_run` notebook task and a report explanation. The folder-wide checks in `test_copilot_files.py` cover size, shape and version; its `test_the_folder_holds_files_00_to_03...` names the allowed files, so the build adds 13 there as a routine edit.
- Build (implement phase): wrote `copilot/13-a-forecast-run.md` (7.6k characters: Terms, P1-P4, R1-R15 for the forecast section, the notebook, refusals and reading the Report, W1-W3, C1-C5) and `tools/copilot_tasks/13-a-forecast-run.toml` (T1301-T1307: 4 dev, 3 held-out; three Run file edits incl. two refusals, a `new_run` cell, two Report explanations), each good answer scoring pass. Choices left open: `count` names the row's id column as its measure; a too-few-weeks refusal sets the horizon to the largest of (weeks - 52) / 2, and under 60 weeks says more history is needed; `00-start-here.md` doesn't yet route to 13 (outside Files).
- Routine edits outside Files: `tests/repo/test_copilot_files.py` gains `ADDED_IN_0_4` so the folder check allows file 13; `tests/repo/test_copilot_forecast_file.py`'s docstring's first line wrapped for ruff's line length (no expectation changed).
- Left undone, outside Files: `docs/copilot-eval.md` line 121's task count (89 to 96) and a `13-a-forecast-run | 7` row in its table, which `test_copilot_eval.py::test_the_guide_gives_the_task_counts_the_repo_holds` needs; and `copilot/00-start-here.md`'s index and routing for file 13.
- Review fixes: R13 now says STL is left out unless the weeks before Validation span 2 years, matching `forecasting.py`'s `training >= SEASONAL_YEARS * SEASON_WEEKS` (Spec c).
- Declined: T1304/T1307's "revenue ... are expected" quotes the Toolbox's own sentence (`forecasting._forward_line`), so the fixture stays as the Report reads; the Toolbox's plural is outside this ticket's Files.
- Declined: renaming `test_the_folder_holds_files_00_to_03...` and deriving its allowed set from one list predate this ticket and are a refactor of a test file it doesn't own; a test tying R3/R11's 7, 52 and 4-52 to `TOP_LEVELS`, `SEASON_WEEKS` and `HORIZON_RANGE` is a fair follow-up, left out to keep this ticket's tests as the tests phase wrote them.
- Still open, outside Files (reviewers' first findings): `docs/copilot-eval.md` line 121 (89 to 96) and its `13-a-forecast-run | 7` row, which no open ticket owns and `test_copilot_eval.py::test_the_guide_gives_the_task_counts_the_repo_holds` needs; `copilot/00-start-here.md`'s routing to 13 is ticket 34's (its Files hold 00), not this one's. The beginner reader and the code-review answers belong to the finish phase.
- Wording (beginner reader, [report](../reports/31-beginner-reader.md); its worktree path written as `<user folder>/...` so no tracked file holds a local path): fixed stops 1 (R11 also matches "needs more than <n> weeks"), 2 (horizon is (weeks - 52) / 2 rounded down; under 4 means more history), 4 (count counts dated rows; the column only names the series), 5 (MASE glossed as the guide defines it: seasonal naive's mean miss over the weeks before Confirmation, compared with seasonal naive's MASE, not 1), 7 (more than 8 values; `Other (<n> levels)`), 8 (the last <horizon> weeks), 9 (Training defined in R13) and 10 (Artifact id in Terms). Left for the user: stop 3 (what `objective.confidence` does here), 6 (glosses for ETS, ARIMA, STL), 9's second case (a short series runs ARIMA without the year's shape), 11 (the `Copy` header is every Copilot file's), 12 (explaining the combined Ljung-Box and known-inputs p), 13 and the Toolbox's own overclaims ("beat", "no sign"), and T1304's good answer dropping the 4,210 vs 5,880.
- 2026-12-09, the maintainer: merged dev (30's file 12) into the branch; `ADDED_IN_0_4` holds both 0.4 files, and `docs/copilot-eval.md` counts 102 tasks with a 13-a-forecast-run row. tests/repo passes.

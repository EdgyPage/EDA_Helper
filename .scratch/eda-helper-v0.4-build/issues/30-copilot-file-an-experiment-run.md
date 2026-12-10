# Copilot file: an experiment run

Type: task
Status: resolved
Blocked by: 27, 28

## What to build

A new Copilot file teaching an experiment run, with its tasks, measured by the Copilot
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

- 2026-12-09, tests phase: `tests/repo/test_copilot_files.py` (outside Files: the Copilot files' own test file) pins `copilot/12-an-experiment-run.md` and `tools/copilot_tasks/12-an-experiment-run.toml` through the file's text and `copilot_eval.tasks_from_text`: `ADDED_IN_0_4` in the folder check (so every structural check covers it), and eight `test_the_experiment_run*`/`test_each_json_block_of_the_experiment_run_file*` tests (the `experiment` Workflow and each section key, only real keys, JSON blocks the Run file check takes, `table:sample-ratio` and `table:balance` before the effects in Steps, no planning record, a Run file edit task and a Report task). The builder also updates `docs/copilot-eval.md`'s task counts, which `test_the_guide_gives_the_task_counts_the_repo_holds` holds.
- 2026-12-09, implement phase: wrote `copilot/12-an-experiment-run.md` (8,556 characters; Patterns P1-P4, Run file rules R1-R8 for each `experiment.*` key, refusal and warning rules R9-R14 in the Toolbox's words, Report rules R15-R19 reading `table:sample-ratio` and `table:balance` before `table:experiment-effects-<target>` and `table:best-level-<target>-<factor>`, worked patterns W1-W3) and `tools/copilot_tasks/12-an-experiment-run.toml` (6 tasks: dev T1201-T1203, held-out T1204-T1206; four Run file edits, two Report explanations, one of them a sample ratio mismatch). Choice left open: the file teaches reading the Report itself rather than pointing to 05, since 32 owns 05; 00's routing to 12 is left to 34. Outside Files: `docs/copilot-eval.md`'s task counts (95 in all, a `12-an-experiment-run` row), which `test_the_guide_gives_the_task_counts_the_repo_holds` holds.
- 2026-12-09, review fixes: R3 now says "Each column the run measures is one Target" ("response" is a glossary Avoid word). Declined: reusing `export_main.planning_references` for `PLANNING_RECORD` would loosen the tests phase's check (it also refuses "ticket", G/D ids and "build map"); the duplicated W1/W2 JSON in the md and toml stays, since the held-out evaluation needs its own answers; parametrizing the experiment-file tests over (file, workflow) waits for a second Workflow file. "don't add to 1" is the Toolbox's wording (`rules.json` `planned_shares_sum`). The beginner reader's report is the finish phase's step.
- 2026-12-09, wording: the [beginner reader report](../reports/30-beginner-reader.md) (its absolute worktree path written as "its worktree", since no tracked file holds a user path). Fixed in `copilot/12-an-experiment-run.md`: a `term` entry (a Factor or an interaction of two or three; every pair of Factors tested), defined before Declared hypothesis; no Split said as "each declared hypothesis is tested once, on all the rows"; R3's "with the Factors as its predictors" and "(not each alone)" for an interaction; R4's combination key in Factor order; R7 in the Toolbox's words ("effects are of being assigned (intent to treat), not of being treated"); R16's difference "in pooled standard deviations", past 0.1 either way; R18's best "by the Target's `better`"; A2 names the sections it leaves; P2 copies R4 to R7; C3 asks for the checks the Report holds; `run = study.new_run(...)`; W3's reply says "in line with", not "matched". In the tasks: T1203's good answer says "come first, and neither warns", "in line with" and the balance threshold, not "alike"; T1206's good answer is two sentences with the qualifier on the number; both cite in brackets. Left for the user: Hsu's MCB and Holm not glossed (the file is at 8,992 of 9,000 characters with CRLF), "Only a claim about a Factor may say it changed a Target" and R17's "keep that opening" under a mismatch or balance warning, and the Toolbox's own Report wording ("in line with the plan", "alike", "more than chance allows", the causal sentence after a mismatch).

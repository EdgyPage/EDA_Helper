# Copilot file 08, choosing models

Type: task
Status: resolved
Blocked by: 26, 30, 32, 35

## What to build

D43 Q1 and Q3: `copilot/08-choosing-models.md`, under 9,000 characters, written to
`docs/agents/instruction-rules.md`, teaching `suite.only` (names or "best", and that "best" re-runs
the best of each family in the earlier run's top 10), `suite.settings` and their warnings,
`suite.leaderboard`, `columns.fills`, and reading the Model library page. (`suite.search` and
`suite.pin` are 0.3 and left out.)

- **Its tasks first** (D43 Q3): `tools/copilot_tasks/08-choosing-models.toml`, 6 tasks (3
  `held_out`, 3 `dev`), kind `run_file_edit`, written before the file is tuned.
- **Measured** with `tools/copilot_eval.py` and the Copilot proxy (`docs/copilot-eval.md`).

## Files

- `copilot/08-choosing-models.md` (new)
- `tools/copilot_tasks/08-choosing-models.toml` (new)

## Implements

D43 Q1 (file 08), Q3 (its six tasks); D10, D11, D28 Q14 and round 9's Q8 as taught.

## Done when

- The Copilot files' checks pass (size, instruction rules, glossary words, no planning words).
- A proxy round scores the six tasks with and without the file, the scores in the Comments.
- The file is what a user loads: the beginner reader reads it.
- The Definition of done.

## Comments
- Tests phase: the six tasks, `tools/copilot_tasks/08-choosing-models.toml` (T0801-T0806, `run_file_edit`; dev: `suite.only` names with `suite.settings`, `"best"` with `suite.leaderboard`, `columns.fills`; held out: the Toolbox's own warnings for a setting `suite.only` leaves out, for a run-when-named model's setting (fixed through `suite.add`), and for values outside their ranges), test file 08 through `tools/copilot_eval.py`'s seam (`run_file_edit_problems` and the Run file check; each good answer passes, the unchanged Run file fails, and arm C refuses each while the file isn't written); `test_copilot_files.py`'s parametrized checks cover 08 once written (`ADDED_IN_0_2` already names it), so no other test changed.
- Implement phase: wrote `copilot/08-choosing-models.md` (8,816 characters, 8,993 with Windows line breaks): Terms, a Model library page section (each tier's model names, each model's setting names in brackets, ranges left to the page for room), Patterns P1 to P12, rules R1 to R16 (which models, settings and the leaderboard, fills, and each `suite` warning and the `"best"` refusals in the Toolbox's words), A1 to A3, worked patterns W1 to W3 (none copies a held-out task), Steps, Output, Self-check C1 to C5; each JSON block passes the Run file check. Choices the ticket left open: questions about what one model does are left out (no room under 9,000), and `suite.settings.sample_rows` is one clause of R4. The proxy round and beginner reader are still to run.
- Fix phase: `test_ruff_passes_with_the_standard_s_rules` fails on four E501 lines in `eda_helper/dashboard.py` (29, 99, 662, 2951), which ticket 37 (f7a9a85) brought onto dev; this ticket leaves that file unchanged and it is outside its Files, so the fix belongs on dev or with 37, not here.
- Review fixes: R2 now names, as a positive rule, only always run, proposed or run when named models; R6 is two sentences; R9 says what an unfilled column gets (a category keeps missing as a level, rows missing a number are left out, as `steps_explore` does); R16 names "that run" for its pronouns; R12 is "as R11, but name it by R3" and R13's last sentence shorter, to pay for them (now 8,791 characters, 8,968 with Windows line breaks).
- Review, declined: a worked pattern for a warning or refusal (P7 to P12) has no room under 9,000 characters; R11 to R16 each name the warning's own words and the edit, which stands in for one.
- Review, declined: stating each step's goal besides its action and "Done when" (the reviewer's own "minor"); the steps already follow the instruction rules' shape, and room is 32 characters.
- Review, declined: the hand-listed model and setting names drifting from the Model library; `test_copilot_files.py`'s checks over 08 pass, and keeping the file in step with the page is the Model library's tickets' job when they change it.
- Review, open by design: the proxy round's scores and the beginner reader's report are later phases' work, and the E501 lines in `eda_helper/dashboard.py` stay with dev or 37 (see the Fix phase).
- **Beginner reader** (opus): [report](../reports/41-beginner-reader.md), saved verbatim but for its `Path:` line, written relative to the repo since no tracked file holds an absolute path. Changed from it (stops 1, 3, 4, 6, 7, 8, 9's "beside them" and C2, 10, 11, 14, 15): the always-run tier reads "for each Target whose type it takes"; the Leaderboard is "best first on the Validation part"; a setting is `name = default (range)`, in parentheses; the Patterns column is "Follow"; P7 and P8 are `suite.settings` warnings, matched on their shorter words; R4 puts `sample_rows` beside the models; R6's top slots are "as many as that run's `suite.leaderboard`", as `run_plan.best_of_latest_run` reads them; R7 points to R13; R11 names the model by R3, so R12 is "as R11"; R13 writes "a value inside it"; C2 excepts `sample_rows` (8,800 characters, 8,978 with Windows line breaks).
- Beginner reader, left for the user (each would change what the file claims or add to it, with 22 characters of room): whether naming a proposed model in `suite.add` or `suite.only` fits it without a Decision (stop 2; the code does); R9's "each filled Predictor" gets an indicator though a `"missing_level"` fill gets none, why one would write `"missing_level"` when an unfilled category already keeps missing as a level (W3 does), and what rows "missing a number" are left out of (stop 12); a Patterns row for R10's fill refusal, and the "has no value on any Training row" refusal (stop 13); which models `sample_rows` samples (stop 9); what the models are for and each one's family (stop 5); a shape for `objective` edits (stop 16); what a `columns.fills` change reruns (stop 17); "best" as a possible tie (claims section).
- Beginner reader, for ticket 45: `copilot/00-start-here.md` still says "one of the eight files", has no Index row for 08, and its R1 sends the `"best"` and fill refusals to 07 (stop 18).
- **Maintainer:** committed with the suite's one failure, ticket 37's long lines in `dashboard.py`, which ticket 40 rewraps; the proxy round runs on dev after the merge, its scores below.
- **Maintainer, proxy round (2026-12-06, haiku, split all):** arm C 6 of 6, arm A0 4 of 6 (without the file the proxy left `suite.only` empty for "best" and wrote a fill as words, not "missing_level").

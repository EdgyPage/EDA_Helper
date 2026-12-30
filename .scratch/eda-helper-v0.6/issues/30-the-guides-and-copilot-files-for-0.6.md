# 30: The guide, the Copilot files and the readers for 0.6

Type: task
Status: open
Blocked by: 14, 15, 17, 18, 19, 25, 26, 27, 28, 29, 31 to 37, 39, 40, 42, 43, 45

## What to build

- The Copilot files teach what 0.6 adds: links between datasets, the time rules, marking fixed values, and running a
  Replay script. Split or add files; never cut teaching for the 9,000-character limit.
- Copilot is tested as 0.5's 88 describes, and the personas read 0.6's Reports as 0.5's 89 does.
- One file lists every sentence that changed, before and after, for the user.
- `CHANGES.md` names every published number that moved: 14, 15 and 22.

## Done when

- The Copilot check passes at no lower a rate than the last export's.
- The user has the changed sentences and the personas' findings.

## Comments

- 2026-12-24, from 0.5's closing handoff. 0.5's Copilot sweep left two rules that may reach too far (T0115 and
  T1911, in its ticket 88) and a scorer that reads no number's sign: start there. Its persona sweep asked no reader
  why something was left out of explore: ask that. Any edit to a Copilot file, a Copilot task, a public name or the
  Run file's shape makes the sweep stale, so the sweep comes last. 0.5's D41 keeps its sentences and Reports as they
  are, so its 10 open choices aren't raised again here.

- 2026-12-27, maintainer. **Every guide entry's source is now read:** the 35 that said "no" say "yes", with their sources and what each
  supports. Several claims were corrected. The faults this found in the code are [46](46-faults-the-source-check-found.md)'s, which changes seven of those
  entries again.

- 2026-12-27, maintainer. **The writing starts,** with everything but 35's part 2 on dev. In this order:
  1. **The Copilot files and their tasks** say what 0.6 does, from every "For ticket 30" list in 15 to 46. The rows for the one-function table go
     in `docs/agents/standards.md`, from every ticket's Comments, and the small code points left for this ticket are done.
  2. **`reports/30-changed-sentences.md`,** one file for the user of every sentence a person reads that 0.6 changed, before and after, by
     Workflow, from the tickets' tables; and `CHANGES.md` checked against them, for each published number that moved.
  3. After 35 merges: its facts, then the Copilot sweep (`docs/copilot-eval.md`) on Haiku, then the personas on fresh Reports.
- 2026-12-27. **Part 1: the Copilot files, their tasks, the one-function table and the small code points.** Forty-one files now, none
  over 9,000 characters as the test counts them (each line break as two). Every fact was checked against the code first.

  | File | What it gained |
  |---|---|
  | 00, 24 | Nine Index rows, P29 to P37, and a changed P20 and P25. The list of files, and Rules R21 on, moved whole to the new 40. R10 and R20 no longer reach too far (T0115, T1911) |
  | 02 | P15 and P16, which send `links` to 31 and `known_times` to 32 |
  | 03, 04, 07 | A script saved as UTF-8, a chunk's mean, a seed; what accepting `grouping:` also does, `leave_out:` and a straightened pair; an edit already in `run.json` (39), a script that isn't UTF-8 |
  | 05, 06, 25 | Routes to the new files. A missing Topic moved from 05 to 25 |
  | 08, 16, 20 | No fit reads `suite.fit_weights`; a pin the search can't fit; `preparation`; a larger budget only moves the warning (31); a pair is tried though neither column relates alone |
  | 10, 18, 19 | The weights files; a blank share is never 0 (46); `weight_files` against `weights`, every version, straightened columns |
  | 11, 13 | How strong a pair is, and a perfect pair (35); why the same weeks can keep another method or give another forecast (46) |
  | 12 | Centre points and a central composite design refused (R20); how a finding opens where the group sizes don't fit (R17 said the opposite) |
  | 14, 17, 28 | `parameters.straightened`; Link, Run log, Replay script, predicting script, Weights; a row's `straightened` and `preparation` |
  | 26 | The gate only warns; what each gain is measured by; a chosen model whose chances aren't to be read. Its R4 said that a refused kNN has a score: it is left out of the scores |
  | 27 | Known before the outcome, always; the default outcome time; same-day rows for every Node; keys from `links`; shared rows |
  | 31, 32, 33 | New: writing a link; when a value was known; reading a link's evidence and what each Node adds |
  | 34, 35, 36 | New: the Replay scripts of explore, effects and experiment; the predicting script; the packet's other files, versions and weights |
  | 37, 38 | New: straightened columns; an effect that depends on another column, and a question the data ask of a graph |
  | 39, 40 | New, from splits: 26's part on fewer Predictors; 00's list of files with 24's last Rules |

  **Each file touched, line by line against its base.** Most lines differ only since a wrapped line is now one line, which frees two or three
  characters a line. What else differs:

  | Verdict | Where |
  |---|---|
  | Moved whole | 00's The files and 24's R21 to R26, to 40; 26's size groups, smallest lists and leaderboard columns, with their worked pattern and self-check, to 39; 05's missing Topic, to 25 |
  | No longer true, so replaced | The search that stops (00, 05, 08, 16, 17, 20, 24, 26); `fit_weights` (08); two class balances a pin can't get (20); 27's R1, R5 and R7; 12's R17; 19's `versions` |
  | Lost, and put back | 12's R17 for a finding the balance check holds back; 16 and 26, that `rounds` at `"off"` skips the check for every Target; 24's `"reduced"` example; 27's words for shared data; 10's pointer to the packet's README; 24's "that the run finished" |
  | Dropped, nothing lost | 12's opening sentence that its Steps repeat, its unused term Topic, and the labels "Action:" and "step" |
  | Nothing lost | 02, 03, 04, 06, 07, 11, 13, 14, 18, 28: added to, and spaces in 02's and 12's JSON |

  **Tasks.** 353, from 277. Each new file has two dev and two held-out tasks (39 has the two that measured it in 26), and each new Rule of 40 a
  routing task of each kind. Corrected, since their answers were no longer true: T0033, T0037, T0038, T0815, T0816, T2006, T2008, T2601, T2602, T2708.
  T1911 asked with a rounded number and no longer does. T2405 to T2408 are dev tasks like T0115 and T1911.
  **The scorer** reads a number's sign: a number the Report gives only below 0 needs its minus, or a word in its sentence such as "lower". Two faults
  found on the way: a number the Report writes in brackets, "(85)", wasn't read as the Report's; and "it isn't 0" and "version 0.6" were read as results.
  Arm R loads 00, 24 and 40. **No sweep was run,** so no rate is known for any of this.
  - No task measures: 03's UTF-8, chunk and seed; 04's `grouping:`; 07's P3, P6 and R10; 14's `parameters`; 17's new words. No kind of task scores the
    by-hand steps of 07.

  **`docs/agents/standards.md`** has 117 more rows. Left out: 36's `run_plan.rows_at`, which is `links.rows_at` now, and 32's `scaling.new_folder_in`, a
  test's helper. The Lineage's rows name `run_log.lineage`, where 44 moved it.

  **Code.** The periods grid counts the Validation rows its Leads are measured on, without those the Split left out, with a test. Its caption says so.
  `CHANGES.md` has no line on it yet. Left, with why:
  - 44's one function for the Targets' names: a refactor over several modules, not a few lines.
  - `search.past_budget_warning` still advises a larger budget, which only moves the warning (31). It is a sentence the user reads, so it is theirs.

  **For 35, when it merges.** Its scripts go in 34: The files, R2's list of what each leaves out, and 40's R29 and 00's P32 if their words change. 34 has
  about 400 characters left, so a part may have to move.

  Outside Files: `tests/repo/test_copilot_*.py`, `tests/file_seconds.json`, `tools/test_registry.py`, `tools/copilot_eval.py`, `docs/copilot-eval.md`,
  `eda_helper/steps_periods.py` and its test. Neither `CONTEXT.md` nor a guide entry changed, so `guide.html` wasn't built again.

- 2026-12-27, maintainer. **The finished parts merge to dev for a push, at the user's word; the ticket stays open.** 35's scripts have their lines in files
  34 and 13, in `CHANGES.md` and in the list of changed sentences. Left: the dev rounds, which had not begun when a usage limit stopped them, the
  held-out sweep, and the readers on fresh Reports.

- 2026-12-29. **The personas read 0.6's Reports:** [the report](../reports/30-persona-sweep.md). Round 10 had 275 of 290 answers right. On the 199
  that 0.5 asked too, 184, against 188 and 179 in 0.5's two rounds. All 91 on what 0.6 added or that were reworded were right.
  - **The Study** was made at 9021cb07 by `study --every-workflow`, then `tests/toolbox/bakery_runs.py`, which adds two small runs for what the
    example doesn't show. Rounds 11 to 13 read its mended Reports again. It has to replace the main checkout's
    `Prototype/report-readability/baseline/` at the merge, or `Prototype/BASELINE.txt` has to name it: until then the two baseline tests fail there.
  - **The questions:** three Reports have some for the first time (the forecast, and the bakery's explore and effects), and explore, the
    experiment and describe gained or changed a few. Six old answers follow what 0.6's search now gives, such as a winner that no longer comes
    first on Confirmation. The test takes up to twelve judge tasks for a persona, and a kind of its own for "why".
  - **Mended:** eleven sentences, each with a test. Each is in the report, and those that 0.5 had are in the list of changed sentences.
  - **Found on the way:** `CHANGES.md` said that the intervals of a skewed Target moved little. In the whole example every model now shares one, whose
    coverage is 90.8%, where 0.5's ran from 88.3% to 89.1% by model. It says so now.
  - **No Copilot file or task quotes a changed sentence.** 34 or 35 could teach that a match doesn't show good choices, if they don't yet.
  - **The scorecards quote the replies,** so they aren't in git. A round's folder holds copies of the packets' scripts, which the code audit reads: keep it
    outside the repo's folder, or that test fails.
  - A Report built again after a code change keeps each page whose data didn't change, so its old words stay. The rounds forced every page.
  - Left for the user: six choices on what a Report shows, at the end of the report.
  - Outside Files: `CHANGES.md`, `predict_script.py`, `predict_script_text.py`, `replay_recipe.py`, `steps_explore_node_gains.py`,
    `steps_explore_run_log.py` (sentences alone), and the baseline's rows in the report-readability `decisions.md`.

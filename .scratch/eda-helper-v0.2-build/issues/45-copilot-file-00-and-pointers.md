# Copilot file 00 and the pointers

Type: task
Status: resolved
Blocked by: 14, 20, 22, 24, 41, 43

## What to build

D43 Q1, Q2 and Q4:

- **00 rewritten for 0.2.0** (D43 Q2): "the twelve files"; index lines P8 to P11, one per new
  file (P10 names file 10, which ticket 46 writes); rules R10 to R13 as D43 Q2 words them; the
  Terms gain the 0.2 words (`CONTEXT.md`). Ids already given never change meaning.
- **The old files' pointers** (D43 Q1): each old file trimmed to make room for its one-line
  pointer; the Run summary taught in 05; the take-away Dashboard in 01.
- **07 and warnings** (D43 Q4): 07 keeps "Fixing a refusal" and gains a short "A warning in the
  run's output" step; its examples cut to the refusals that stay (reading R5); its tasks
  rewritten.
- **Tasks** (D43 Q3): 3 `routing` tasks in 00's set (for R10, R11 and R13); a
  `report_explanation` task in 05's set for the Run summary; 07's tasks rewritten.
  `docs/copilot-eval.md` gives the new counts.

## Files

- `copilot/00-start-here.md`, `01-studies-and-runs.md`, `02-writing-a-run-file.md` (its pointer
  only), `03-a-cleaning-script.md`, `04-answering-proposals.md`, `05-reading-a-report.md`,
  `06-the-causal-graph.md`, `07-fixing-a-refusal.md` (pointers and trims, each under 9,000
  characters)
- `tools/copilot_tasks/00-start-here.toml`, `05-reading-a-report.toml`, `07-fixing-a-refusal.toml`
- `docs/copilot-eval.md`
- `tools/copilot_eval.py` and `tests/repo/test_copilot_eval.py` (`run.model` among the taught
  calls; Comments)

## Implements

D43 Q1 (pointers, 05 and 01), Q2 (00, P8 to P11, R10 to R13), Q3 (routing and Run summary
tasks), Q4 (07's warning step).

## Done when

- The Copilot files' checks pass; a proxy round on 00, 05 and 07's tasks, the scores in the
  Comments.
- The changed files: the beginner reader reads them.
- The Definition of done.

## Comments

**From the stage 2 merge** (2026-12-05): `run.model` is a public name from 03, but the Copilot
evaluation's `PUBLIC_CALLS` leaves it out until `copilot/01-studies-and-runs.md` teaches it:
`tests/repo/test_copilot_eval.py` holds `NOT_TAUGHT_YET = ("model",)`. With 01's rewrite, add
`"model": Run.model` to `PUBLIC_CALLS` and `PUBLIC_METHODS` in `tools/copilot_eval.py`, write its
signature in 01 (the Copilot files test reads it there), and empty `NOT_TAUGHT_YET`.

**Tests phase** (2026-12-06): `tests/repo/test_copilot_files.py` pins, through the Copilot files' text and their task files read by `copilot_eval.tasks_from_text`, 00's twelve files, Index P1 to P11 (P8 to P11 load 08 to 11), R10 to R13 and the files each names, every 0.1 id kept, the Terms' 0.2 words (Model library, Model card, Graph request, Analyst note, Run summary, Take-away Dashboard), a pointer to a new file in each of 01 to 07, `run.model`'s signature and `dashboard-<run folder>.html` in 01, the Run summary and `table:run-summary` in 05, 07's "A warning in the run's output" step and `Warning:`, routing tasks to 08, 09 and 11, a Run summary `report_explanation` task in 05 and a warning task in 07; `tests/repo/test_copilot_eval.py` empties `NOT_TAUGHT_YET`, scores a `run.model(...)` cell through `notebook_code_problems`, and holds `docs/copilot-eval.md` to the repo's task counts (in all, as `<N> tasks`, and on a line naming each task file).

**Implement phase** (2026-12-06): 00 names the twelve files, gains Index P8 to P11, R10 to R13 (placed after R8, before R9's own section), and Terms for Warning, Take-away Dashboard, Model library, Model card, Graph request, Analyst note and Run summary; 01 teaches `run.model(target, model, predictors="full")` (pointing to 10) and the take-away Dashboard (R11, P9); 05 the Run summary (Term, P9, R12) and points to 09; 02, 03 and 04 point to 08, 06 to 09; 07 gains step 2 "A warning in the run's output" and R13 (no fix unless the person asks for a change, pointing to 08 and 09), and its W3 is cut for room (P3 copies R6). `run.model` joins `PUBLIC_CALLS` and `PUBLIC_METHODS`. Tasks: T0011 to T0013 (routing to 08, 09, 11), T0509 (Run summary), T0709 and T0710 (warnings, as `run_file_edit`); `docs/copilot-eval.md` gives 83 tasks and each file's count. Choices left open: every 0.1 refusal 07 shows still refuses in the code, so none was cut; the headers stay "EDA Helper 0.1.0", since the test ties them to `version.txt` and the version is the user's; open question: R1 still sends every refusal to 07, though 08, 09 and 11 each teach their own refusals (ids keep their meaning, so R1 was left as it is). Every file is under 9,000 characters, with no room to spare in 01, 02, 04, 05, 06 and 07. `tests/repo/test_row_loops.py` fails on `report_explore.py`, a file this ticket doesn't touch.

**Fix phase** (2026-12-06): blocked on `tests/repo/test_row_loops.py`: `eda_helper/report_explore.py:1582` (`table["term"].map(term_text_of)`, from ticket 38's commit e14db45, already in base 83d0aa8) is a row loop; its fix belongs to that file, outside this ticket's Files, and growing `LEFT_FOR_THEIR_TICKETS` is not a routine edit.

**Review fixes** (2026-12-06): fixed: 00's P8 now names "a `Warning: suite...` line", the line the run prints, not a bare `suite` warning; 05's step 1 again stops at an effects run's Report ("reply as R9 says and stop") and its C5 ("no fenced block") is back, so no 0.1 id goes; 07's R4 again says "If no `run.json` is pasted, ask" and its Output again says "Write no other fenced block". Room came from duplicates: 05's Run summary Term (R12 says "not the data"), Output's "in brackets" (R2 says it), the `compare_with` clause and a Citation chips rewrap; 07's Warning Term and Output wording. 05 and 07 are 8,997 and 8,994 characters with Windows line breaks. Declined:
- Standards 1 and 2 (`" ".join(text.split())` repeated, `GIVEN_IN_0_1` naming): `tests/repo/test_copilot_files.py` is outside this ticket's Files and is the tests phase's; left for the maintainer.
- Standards 3 (count table drifts): `tests/repo/test_copilot_eval.py` already holds `docs/copilot-eval.md` to the task files' counts, in all and per file.
- Standards 5 (P{n} loads file {n:02d}): the ticket asks for it, with P8 to P11 one per new file and P10 naming file 10.
- Spec, other trims: 01's sentence on numpy's threads explains why. The instruction (import `eda_helper` first) stays. 07's Run file section list and Clean dataset Term went because R4 and R12 name the sections the fix needs, and "Clean dataset" appears only inside W2's quoted message. The examples cut from 05's P2 and R4 survive in P5's row. No rule's meaning changed.
- Spec, 07's examples and tasks: each refusal W1, W2 and W4 quote, and each one T0701 to T0708 quote, is still raised in `eda_helper/` (checked by its text), so none was cut. W3 went for room, since P3 points to R6. The 0.1 tasks stay valid, and T0709 and T0710 add the warning cases.
- Spec, the proxy round scores and the beginner reader's report: this phase cannot spawn agents; left for the maintainer, as the Done when says.
- Spec, `tests/repo/test_row_loops.py`: `report_explore.py` is ticket 38's file and outside this ticket's Files (see the Fix phase note).
- Spec, R1 still sending every refusal to 07: an open question for the maintainer, since ids keep their meaning.

**Beginner reader** (opus, 2026-12-06): [45-beginner-reader.md](../reports/45-beginner-reader.md).
Wording fixed from it, with no claim changed: 00's Warning Term says it is a line in a cell's
output, not a Proposal's warning, and P7 now reads "any other `Warning:` line in a cell's
output", so P8 alone takes `Warning: suite...` (stops 2, 3); the Take-away Dashboard Term holds
its Run file and is for "a computer whose browser runs scripts", as `run.py` says (8); Model
library says "Target types" and "time and memory cost" (9); Graph request says it is written in
the Run file's `graphs`, of a kind from file 09's Graph menu (10); P9 and R11 say "Analyst
note" (11); the Run summary is "a rough count of its operations" in 00, and "operations" in
05's Term, as R12 and the Report say (18); 01's R11 says "no data", and that the person copies
the file to a computer whose browser runs scripts (13); 04's R6 again says "Answer it again"
(16; room from dropping "file" before 08 in R3's `run-plan` line); 05's Citation chips are "bracketed once pasted"
(17); 06 says "A chart added to a Report is a Graph request" (21); 07's Objective is "from a
message a notebook cell printed, write the change it needs" (22), R3 says "A Proposal's
warning", R13 and C6 say "A `Warning:` line" (23, 28), and R13 names the file for each section
(25). Every file stays under 9,000 characters with Windows line breaks.
Left for the user (each changes what a sentence claims or needs room cut elsewhere): stop 1 and
12 (file 10 is missing until ticket 46, and `Run.model` refuses in this version: 00's Model card
Term and 01's `run.model` line promise more; export only after 46); stop 4 (R1 sends every
refusal to 07, though 08, 09 and 11 teach their own); stops 6 and 7 (no rule breaks "too slow"
between P5 and P8, nor says which file explains a describe run's Report); stop 5 (R9 sits after
R10 to R13; ids keep their meaning); stop 14 (01's reason for importing `eda_helper` first);
stop 15 (01's Terms cut for room); stop 19 (05's C3 lost "in any form"); stop 20 (05's R9 pointer
to 09 reads as for effects Reports only); stop 24 (07's step 2 sends a warning with no fix to
step 5, whose checks assume a fix); stop 26 (07 has W1, W2 and W4, no W3); stop 27 (which
Dashboard 07 means); 05's R12 "It says nothing about the data" while the table shows rows ×
columns.
- **Maintainer:** committed with the suite's one failure, ticket 38's row loop in `report_explore.py`, which dev's 16fd19e vectorizes; the proxy round runs on dev after the merge, its scores below.

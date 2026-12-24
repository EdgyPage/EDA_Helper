# 87: The Copilot files for 0.5, and the tasks that measure them

Type: task
Status: resolved
Blocked by: 66, 90

## What to build

The user, 2026-12-23: "readd any copilot testing, etc. as new tickets or reorient old ones, whichever
works". No Copilot ticket was open, so this follows 0.4's [32](../../eda-helper-v0.4-build/issues/32-copilot-files-02-05-and-08.md),
[34](../../eda-helper-v0.4-build/issues/34-copilot-file-00-and-pointers.md) and
[39](../../eda-helper-v0.4-build/issues/39-copilot-content-complete.md).

0.5's tickets changed single lines of the Copilot files. Bring every file up to what 0.5 does, from
`CHANGES.md`'s 0.5.0 section, line by line: for each line, which file should know it, what that file
says now, and what it should say. List that table in the Comments. On 2026-12-23 a search of the files
and tasks found these gaps, and there will be others:

- **The search's rounds:** `suite.rounds` and its four values, what each rules out, and a Target whose
  search stopped (08, 20 and 16). No task asks about it.
- **"What explore ruled out"** in the Report, and the record's classes: no relation found, redundant,
  interaction-only, uncertain (05, 18 or a new file). No file names it.
- **The new Predictor lists:** each screen's list, kNN's `reduced`, a Family's one list, how to pin one,
  and when a list is taken (20). No task asks about one.
- **The leaderboard's size columns,** the size groups and each model's smallest list (18 or 25).
- **A Model card** with importance not measured, a fit that didn't converge, or kNN's space (19).
- **Effects:** a Node's count, happened and hours; ids written two ways; what is left out for time; a
  Segment with no estimate (06, and the file that reads an effects Report).
- **The Run plan** and where a changed run goes on from (01, 02 and 08).

Write to `docs/agents/instruction-rules.md`. A file over its 9,000 characters is split, never cut.

**Tasks first.** For each file whose teaching changes, write its new `held_out` tasks before the file is
edited, then its `dev` tasks. Each thing in the list above has at least one of each. A Report task reads
a Report the current Toolbox makes: make the evaluation's Reports again where they are older. Drop or
correct a task that asks for something 0.5 no longer does, and say why.

## Files

- `copilot/`, `tools/copilot_tasks/`, `docs/copilot-eval.md`'s counts, file 00's Index and Terms, file 24,
  and the tests in `tests/repo/test_copilot_files*.py` and the evaluation's own.
- Not the Toolbox. A fault found in it goes in the Comments for the maintainer.

## Done when

- Every line of 0.5.0 in `CHANGES.md` has its row in the table, taught or marked as needing nothing.
- Each public name, Run file key and value the files give exists: the tests that hold that pass.
- The beginner reader has read the changed files, and its report is linked here.

## Comments

- 2026-12-24, maintainer. Built beside 89, which may still reword a Report page: teach what a section
  is for and how to read it, and quote its words only where a task's answer needs them. From 66: 73's
  stop 15 and 51's stop 14 are about Copilot files, and are this ticket's.
- Tests phase: `tests/repo/test_copilot_files_for_0_5.py` reads the Copilot files' text and the task files (through `copilot_eval.tasks_in`): file 20's rounds and Predictor lists; new file 26 (`26-what-explore-left-out.md`: a stopped search, dropped models, the four classes, kNN refused, the sizes); 19's three cards; new file 27 (`27-an-effects-report-s-events-and-units.md`, loaded beside 06); where a changed run goes on from (01, 02, 08); pointers from 05, 06, 08 and 16. `test_copilot_file_00.py` holds 00's Index to 0.5's topics.
- Tests phase, choices. The sizes go in 26, not 18 (full) or 25 (views, loaded with 05): "how few Predictors do as well" sits with what was left out. 27 is beside 06, not a split of it: every task of 06 reads a Report, so moving its reading rules would leave one of the two with no tasks. The Report's names have moved since this ticket was written: "What explore ruled out" is "What explore left out", and the class "no relation found" is `noise`.
- Tests phase, 37 new tasks, held-out and dev, written before any Copilot file changed: T0033 to T0038, T0115, T0116, T0816, T0817, T1907 to T1912, T2006 to T2012, T2601 to T2606, T2701 to T2708. Their Reports' text comes from runs of the Toolbox at this ticket's base: the byte check's searched explore run, `test_report_effects.py`'s fixtures, and `model_card_of` and `predictor_record_of` on planted data. Names were changed, tables shortened and, in T1909 and T1911, the card's Target, its id and the library's real iteration limit filled in.
- Tests phase, older tasks corrected. T0809's Report used 0.4's "fits spent": its text is now 0.5's. T0605's second estimate has an interval holding 0, so it now "shows no clear change" (its request text changed, so it is asked again). T0801, T0814, T1601, T2001, T2002 and T2004 said that a change to the models or the search goes on from the models step: their good answers now name the Run plan first. No task was dropped.
- Tests phase, routine edits outside Files: `tools/test_registry.py` lists files 26 and 27 and 0.5's Copilot index; `tests/file_seconds.json` has the new test file's time; `docs/copilot-eval.md`'s counts.
- For the implement phase. The table of `CHANGES.md`'s lines isn't written yet: it is yours, and lines with no test here may need teaching too (Segment tables for the top five and `why_scored` on Confirmation, in 15 and 18; the kernel SVM's limits, in 19; a family's list on the leaderboard, in 08). 08's R13 still says "best Validation score so far by fits spent": the Report counts scores asked for. File 20's Output 3 and 16's A3 leave out `rounds`. 73's stop 15: say what `"blanket"` and `"reduced"` are outside the list of values. 17 lacks Family, Target gate and Predictor screen. File 00's count of files and 24's Rules change with 26 and 27.
- Implement phase, built: new files 26 and 27; 20 gains the rounds, a Predictor lists section (73's stop 15, 51's stop 14) and how a list is taken; 19 reads importance not measured, a fit that didn't converge, kNN's space and the kernel SVM's limits; 00, 01, 02, 05, 06, 08, 15, 16, 17, 18 and 24 are brought up to 0.5. 0.5's rules for a changed run are in 01's R12, 02's Output, 08's and 16's A3.
- Implement phase, choices. The full files (00, 01, 02, 05, 06, 08, 18) took their new pointers by tighter wording, not by another split: 00's, 05's and 06's Steps now have the shorter form the other files use, 01's opening sentence that repeated its Steps went, and `eh.guide()` lost its own code block, which only added the import line. A search left out for the kernel SVM's memory needs no rule: the search's path says it in words. No Copilot file quotes the 1 GB figure, which a person can't change.

- Review fixes. Goals are back in the Steps of 00, 05 and 06 and written into 26's and 27's; 26 defines Pin and Predictor record, 27 Artifact, Run file and Cleaning script; 02's A2 has its target again; the indentation of 02's W1 and W2 and 08's W1 and W2 is back; 05's P11 and P12 are in order. 26's R10 reads the leaderboard's size columns; 27's R1 has the events that hadn't ended, its R7 the end of the follow-up days and a Unit with no value; 19's R5 has which models get importance intervals. 0.5's Copilot index and `TOPICS` now hold 19 and 27, so `test_copilot_file_00.py`'s `INDEX_ROW` reads a row that loads two files. The new test file uses `test_copilot_files.py`'s `blocks_of`, and its matchers are named for what they return.
- Review fixes, room: 00, 02, 05, 06 and 08 are at the 9,000 characters once a Windows editor saves them, so they took the restored text by wider lines and by dropping what the same file said twice: 00's opening repeated step 2, and 05's overview repeated R15.
- Review fixes, declined. `text_of` stays in the new test file: it takes a file's name, where `test_copilot_files.py`'s takes a path. The Steps of 16, 19 and 20, which had the shorter form before this ticket, are as they were. The beginner reader's report belongs to a later phase.
- Wording phase: the beginner reader's report is [reports/87-beginner-reader.md](../reports/87-beginner-reader.md), saved verbatim but for its one absolute path. Its 26 stops are fixed. 08's rule on which additions rerun an earlier step moved from A3 to R8, whose pointer to file 20 joined R7. 06, 08, 18 and 19 took the room by wider lines and by dropping what they said twice.
- Wording phase, left for the user: the report's five sentences that claim more than their numbers show (27's W1 with R1, 27's W2, 08's R13, 19's R8 and 19's W2).

### `CHANGES.md` 0.5.0, line by line

"Said" is what the file said before this ticket; "none" is a line no Copilot file needs, with why.

| Line of 0.5.0 | File | Said | Says now |
|---|---|---|---|
| Reading the Report: Run summary, estimate, updated rates | none | 05's R12 reads the summary's rows as written | The same; the new words explain themselves |
| Reading the Report: guide entries (shared Leads, cards with no score) | none | - | The Statistics guide's own; 15 has the shared Lead |
| The kernel SVM's column limit for classes | 19 | Nothing | R8: the rows used, kernel columns, and the card's reason for the limit |
| The kernel SVM's memory in the search | none | - | The search's path says what was left out; nothing to set |
| Models that fit by iterating | 19 | Nothing | R6, W4: which fit stopped, at its limit or its solver, and how to read it |
| A check for a predictive signal before searching | 20, 26, 16, 08, 17 | Nothing | 20's R5, 26's R1 and R2, 16's R11; 08 points to 26; 17 defines Target gate |
| A plain model can keep the search going | 26, 17 | Nothing | R1: no stop where a plain fit is shown to beat the baseline |
| Explore leaves things out, and says why (rounds, classes) | 20, 26, 05, 17 | Nothing | 20's R5; 26's R3, R5 and R6; 05's R16 points to 26 |
| Segment tables for the top five; who competes in a Segment | 15, 05 | The first five models; two needed for a Lead | Also: only models with tables compete for best in a Segment |
| Confirmation scores fewer models, `why_scored` | 18 | Nothing | The parts: `why_scored` says why a model is there |
| Permutation importance only where the Report reads it | 19 | Give the reason if `not_measured` | R5, W3: what it doesn't mean, and `suite.leaderboard` to measure more |
| Importance intervals only for models shown to beat the baseline | 19 | Nothing | R5: and the two values of `suite.rounds` that measure more |
| Importance intervals from 500 resamples | none | 19 quotes the interval | The same; the card shows the count |
| Segments and Confirmation reuse saved models | none | - | Nothing to ask or set |
| The search tries more settings for the same budget | 08 | The best score by fits spent | R13: by scores asked for |
| More evidence before the Predictor list changes | 20 | Nothing | R6, R7 |
| Models read beside their size | 26, 05, 08 | Nothing | 26's R7, R8, R10 and W3; 05 and 08 point to it |
| Models in a Family share a list | 20, 08, 17 | Nothing | 20's R6, 08's R13, 17's Family |
| Four more Predictor lists; `blanket` and `reduced` pins | 20, 17 | Their names alone | Predictor lists: what each holds; 17's Predictor screen |
| The Run plan counts the models you chose | none | - | Its numbers are right with nothing to do |
| A change to the models or the search keeps more of a run | 01, 02, 08, 16, 20 | 08, 16 and 20 in part | 01's R12, 02's Output, 08's and 16's A3, 20's Output, with `rounds` |
| kNN reads fewer columns | 19, 20 | `"reduced"` as a value | 19's R7; 20's Predictor lists |
| kNN left out where its nearest rows show nothing | 26 | Nothing | R4, with the empty pin |
| Effects: count, happened, hours | 06, 27 | 06's W1 draws them | 27's R1 to R3 read them |
| Which events and Units those estimates use | 27, 06 | 06's W1 on events not ended | 27's R1, R3 and R5 |
| The Report's index puts design first | none | - | An order of sections; 12 names none |
| A Unit's part of the Split from its Target's event | none | - | A fix with nothing to read or set |
| Unit keys written two ways | 27 | Nothing | R4 |
| No estimate within groups the exposure may change | 27 | Nothing | R8, W2 |
| Shared data stamped after the outcome | 27, 02 | 02 gives `keyless_lag_days` | 27's R7 |
| Events and outcomes with no time | 27 | Nothing | R5, R6 |
| "shows no clear change" where the interval holds 0 | 27, 06 | Nothing | 27's R9; 06's R16 points to it |
| The effects Run plan says what won't be estimated | 27 | Nothing | R8 says why, a found graph's Segments too |
| A multinomial Logit on very large values | none | - | A fix with nothing to read or set |
| A pinned model uses `suite.settings` | 20 | Takes the plain fit's choice for what it omits | R2: and the settings `suite.settings` gives it |

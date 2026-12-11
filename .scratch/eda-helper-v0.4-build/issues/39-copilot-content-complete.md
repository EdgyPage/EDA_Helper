# Copilot content complete: split files, never cut

Type: task
Status: resolved
Blocked by: 34

## What to build

The user, 2026-12-10: "Make sure all the content is there. Split or make more files. 9k
character limit is for editing and grokking purposes."

The 9,000-character limit on each Copilot file (Q113, Q116; `docs/agents/instruction-rules.md`)
keeps a file small enough to edit and take in at once. It was never a budget to cut teaching
against. Through 0.2 to 0.4, builders cut content, or left out what a reader asked for, to fit
the limit: every file in `copilot/` now sits within 60 characters of it. This ticket puts that
content back, and splits a file in two, or adds a new numbered file, wherever the content
won't fit.

1. **Find every cut.** Read each Copilot ticket's Comments and reader reports for content cut
   or left out "for room", "under 9,000", "no room" or "to make room". Those tickets are 0.3's
   03, 19, 42, 43, 46 and 47, and 0.4's 03, 30, 31, 32 and 34. Also read `git log -p -- copilot/`
   for removed teaching: an example, a rule or a Terms entry. List each item in Comments with
   where it came from. 0.4's 32 and 34 name these:
   - 02's split and combination examples;
   - 05's Lead example;
   - 08's Model library row description;
   - the units `smallest_difference` uses for a yes/no Target;
   - what `spread_by` names;
   - which pairs AUC counts;
   - capability's percentile and one-sided cases;
   - which default models fit a time-to-event Target;
   - 00's Terms for time-to-event and detectable difference;
   - 00's opening purpose sentence;
   - 00's R9 under Always.
2. **Put each item back**, written to `docs/agents/instruction-rules.md`.
3. **Split by topic where a file overflows.** A file over 9,000 characters splits along a seam a
   person would look for: one task or reading per file, each standing alone. Use new numbers
   after 13, or lettered parts (`05a`, `05b`) if the numbering scheme the tests and 00's Index
   use allows it; choose one scheme and keep it. Each new file gets its own task set in
   `tools/copilot_tasks/`, its own Index line and routing rule in 00, and its own entry in
   `docs/copilot-eval.md`'s counts.
4. **00 routes to every file.** File 00 may itself split, for example into a router and an
   index. Every routing and Terms rule the reader asked for goes in.
5. **Tests:** the existing per-file checks (`tests/repo/test_copilot_files*.py`) follow the
   new files. The tests that count files ("fourteen files") count from the folder or from one
   list, not from a number written in several places. Record each new test file's time in
   `tests/file_seconds.json`.

The simulated Copilot rounds run once, in 35, over the finished set.

## Comments

- Blocks 35.
- Tests phase: `tests/repo/test_copilot_content_complete.py` pins, through the `copilot/` folder's text, each item 32 and 34 name (02's split and combination examples, 05's Lead example, 08's Model library row description, `smallest_difference`'s yes/no units, what `spread_by` names, AUC's pairs, capability's percentile and one-sided cases, the time-to-event defaults, 00's Terms, opening purpose sentence and R9 among the Rules), found in whichever file now teaches it, plus one numbering scheme, an Index line for every file, a routing rule and The files entry for each file a split makes, and 00's file count from the folder; `test_copilot_files.py` and `test_copilot_file_00_for_0_4.py` drop their written "fourteen" and P1-P13 counts for it. 14 fail for the missing content.
- Implement phase: numbers after 13 (the scheme `tools/copilot_eval.py` reads, two-digit ids). New files: `14-a-split-and-combinations.md` (02's `split` and `combinations` rules, with the cut split and ratio/sum examples), `15-a-lead.md` (05's Lead rule, the cut Lead example and a Partial Lead example) and `16-a-model-warning.md` (08's warning and refusal fixes, two warning examples); 02, 05 and 08 keep a pointer rule in the moved rule's id. Put back: 02 R10 (`smallest_difference` as a share of yes for a yes/no Target; `spread_by` names a batch, shift or date-part column), 05 R11 (AUC's yes/no pairs, Harrell's C's Unit pairs), 05 R15 (percentile method below a 0.99 Q-Q correlation; one-sided spec: Ppk and Cpk only), 08 (the Model library page's row; the Kaplan-Meier baseline and `cox` as a time-to-event Target's defaults), 00 (opening purpose sentence, Terms time-to-event and detectable difference, R9 under Rules, The files, Index P14-P16, R4/R6/R10 naming 14/15/16), plus 02's cut pattern words ("a second Target", "a Grouping column", "dates are in") and R12/R13 wording. Each new file has a dev and a held-out task (T1401-T1602, `docs/copilot-eval.md` now 141); the old tasks a split moved (T0206-T0208, T0503, T0804-T0806) load the new file beside theirs (`loads_with`), and held-out routing task T0010 now routes to 14, as R4 does. Other cuts the old Comments name and left out here: 05's pattern words and Report-section list (0.4-32), 08's R8 example and W2 "best" (0.3-42), 10's R2/R9 and 11's opening (0.3-46), 00's Steps wording.
- Blocked: 00 holds 9,536 characters (CRLF) with everything put back, so `test_each_file_is_at_most_nine_thousand_characters[00-start-here.md]` fails; it can't fit without cutting. Splitting 00 needs a second part named `00a-...`, which this ticket's tests refuse (`test_the_splits_keep_one_numbering_scheme` forbids a lettered part beside 14-16, and `test_the_folder_holds_files_00_to_03` wants the first four files to be 00 to 03), and which `tools/copilot_eval.py` doesn't read (two-digit ids in `COPILOT_FILE_NAME`, `TASK_ID`, `task.file[:2]`; arm R loads only `00-*.md`). The maintainer chooses: let 00 split (those tests and the eval read a lettered 00 part, and the old 00 tests read Terms across 00's parts), or trim 00.
- Review fixes (Standards a1, Spec a1, 00 over 9,000): 00 splits into a router and a glossary, new `17-what-a-word-means.md`, which holds every Term in its full wording from before the 0.3 and 0.4 trims (Toolbox, Raw data, Cleaning script, Model library "and cost", Prediction interval "around a number prediction", Graph request's Graph menu and so on). 00 keeps Copilot file (now "twenty-one files", pointing to 17), Workflow, time-to-event and detectable difference, and is at 8,515 characters (CRLF). The space also brought back 00's cut wording: the opening's "Copilot, asked which files to load, follows the Output", A2's "and Artifact ids" and "each number it gives", Steps 1 and 3 in full, and the Output's example file name. Index P17 to P20 and rules R12, R18, R19 and R20 route to 17 to 20. For the maintainer: 0.2's Q1-Q4 put the 0.2 words in 00's Terms, and those words now sit in 17, which 00's Terms point to.
- Review fixes (Spec a2, cuts the old Comments name): 05 splits its model and data parts into new `18-a-report-s-model-and-data-parts.md`. That file holds the parts list, R11 scores, R14, and R15 to R17 (capability, best level, time to event), with worked examples for a score, capability, the best level and Kaplan-Meier. 05 keeps a pointer rule in each moved id. 05 gets back: its Objective; Test ledger as "every test the run made"; the Report-section list (Summary's parts, inputs, exclusions, Compared with <run>, what explore read, Collinearity and pruning, Periods' effects); the pattern words ("summarise it", "can I trust it", "how much bigger", "as a percentage", "in-sample", "how accurate", "how long it took", "the blanket"); the Words alternatives ("the data are consistent with", "or the Q-Q line", "is higher where"); R4's "quote the numbers it does give"; the W1 summary example (0.3-43); Steps with goal and action; and Output's "each number with its Artifact id". 10 splits its Model card reading into new `19-a-model-card.md` (R1 to R3, with examples of a logit card and a tree's rules) and gets back R2's "several Targets or fits" and R9's "Use the Leaderboard to see how the fit ranked" (0.3-46). 08 splits the Guided search's R7/R8 into new `20-the-guided-search.md` (examples: a pinned longer search, and no search). 08 gets back W3 `"best"` ("refit the winners", 0.3-42), each worked pattern's Person line, A1's list of `suite` and `columns` keys, and A2/A3 in full.
- Review fixes (Standards a2-a4): 16 gains W3 to W7, one for each of P1, P4 (memory, then budget), P5 and P6. 14 gains W3, explore's `"slope by level"` and `"combined"`, for R7. 15 gains W3, a Segment that is no Lead, for P4.
- Review fixes (Standards a5, Speculative Generality): `test_each_file_s_topic_is_one_task_the_index_names` is now `test_each_file_after_00_is_loaded_by_an_index_line`. Taking the numbered scheme, the content test drops lettered parts. `FILE_NAME` reads two digits, `start_here_text` reads 00 alone, and `test_the_splits_keep_one_numbering_scheme` is now `test_the_files_are_numbered_from_00_with_no_gap`.
- Tests that follow the new files (ticket item 5; routine): `test_copilot_files.py` reads the 0.2 words from 17's Terms, checks that 00's Terms point to 17, and reads 0.3's Report parts in 05 and 18. `test_copilot_file_00.py` reads the 0.3 words from 17. `test_copilot_files_02_05_and_08.py` reads 0.4's readings in 05 and 18. `test_copilot_files_08_and_02.py` reads pin stages, budget minutes and the search's JSON blocks in 08 and 20.
- Tasks: T1701-T2002, one dev and one held-out per new file. T0510-T0512 and T0514-T0516 load 18 beside 05, T0807/T0808 load 20 beside 08, and T1006 loads 19 beside 10. `docs/copilot-eval.md` now counts 149 tasks. `tests/file_seconds.json` records `test_copilot_content_complete.py`.
- Declined (Standards b, Duplicated Code): `text_of`, `sections_of` and `INDEX_ROW` stay local. No test file in `tests/repo/` imports another, and each Copilot test file keeps its own small readers (`section_of` is already in five). A shared reader module would be a refactor across test files this ticket doesn't own, so it is left for the maintainer. `BEFORE_THE_SPLITS` is not `PLANNED` plus `ADDED_IN_0_2`: it is a fixed record of the folder before this ticket, 12 and 13 included.
- Declined (Standards b, Primitive Obsession): the number words up to thirty stay. Past thirty files, the test fails with the count, which is the time to extend it.
- Declined (Spec a2): 11's opening sentence stays cut. It repeated Steps 2 and 4 word for word (0.3-46), so no teaching was lost. 08's inline R8 example is not put back either: 20's W1 shows a pin, which is what the example taught.
- Audit (Spec a2, cuts traced): 0.3-42 (08: W2 `"best"`, Person lines, A1 keys, back; R8 example, see above), 0.3-43 (05: W1 summary, Words alternatives, back; Always folded into R1/C3, kept), 0.3-46 (10's R2/R9 back; 11's opening, see above), 0.3-47 and 0.4-34 (00's Terms, back in full in 17; opening, Steps, A2, Output, back), 0.4-32 (05's sections, pattern words, Objective, Steps, Output, back; 02's examples, Lead example, Model library row, put back by the implement phase). 0.3-03 and 0.3-19 cut no Copilot teaching. 0.4-30 and 0.4-31 (files 12, 13) record no cut for room.
- Left (not put back here): 02's Patterns "Section" column, and W3's own `objective` (0.3-42); the three 01/02 Terms lines 0.4-03 tightened. 01 and 02 sit at 8,996 and 8,994, so each needs a split, as above. The definitions the old Comments name as "left for the user" (PSI, adversarial validation, the Gaussian graphical model, and the reader stops of 0.3-42/46/47 and 0.4-03) change claims, so they are the user's to decide, not cuts to restore.
- Wording phase: the beginner reader's report is [reports/39-beginner-reader.md](../reports/39-beginner-reader.md) (its worktree path written as `<user folder>`). Fixed its small stops: 00's opening names "the Output section below" (stop 1); 00's time-to-event Term says "each item followed, such as a part or a customer" (stop 2); the split files 14, 15, 16, 18, 19 and 20 say "Load this file in a new chat; ... beside it", dropping "alone" (stop 10); a Lead in 15's Terms and 05's pointer misses "by more than overall" (stop 15). Left for the user, since each changes what a rule claims or routes: the warning and refusal routing (stops 5, 43), one file or two per chat and what 05 does without 18 (stops 6, 38), `suite`'s keys in the worked JSON and 16 W4/W5's numbers (stops 19, 20, 42), 20's Pin against its R2 (stop 34), 17's "every word" claim (stop 8), the unexplained keys and terms (stops 11-13, 27, 31, 35-36, 44), and the report's claim-size findings.

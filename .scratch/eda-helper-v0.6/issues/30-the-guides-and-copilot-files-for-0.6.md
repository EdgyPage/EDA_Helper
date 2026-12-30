# 30: The guide, the Copilot files and the readers for 0.6

Type: task
Status: resolved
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

- 2026-12-29. **The dev rounds of the Copilot evaluation.** Three rounds, on Haiku. No held-out task was asked or read for tuning. The replies, the
  memo and the ledger are in this worktree's `.eval-local/`, not in the main folder's.

  **First, what was missing.** 35's list didn't fit in 34 and 13, so its facts are in a new file, `41-forecast-periods-and-describe-scripts.md`, loaded
  with 34: newer weeks, what each script makes and leaves out, how to read the last line, the intervals. File 30 says what `unit_key` is for. Files 28 and 29 needed
  nothing. 27 new tasks, 380 in all, measure what none did: 03's UTF-8, chunk and seed; 04's `grouping:`; 07's P3, P6 and R10; 14's `parameters`; 17's new
  words; and the scripts of forecast, periods and describe. 13's R17 has no task of its own in 13: a request about newer weeks goes to 34 with 41, so its
  two tasks are 41's. The scorer can't see a missing seed or a missing word on UTF-8: T0309's replies were read, and were right.

  | | Round 1 | Round 2 | Round 3 |
  |---|---|---|---|
  | C, asked | 135 | 51 | 16 |
  | C, standing | 114 of 135 | 134 of 144 | 140 of 144 |
  | R, asked | 207 | 207 | 42 |
  | R, standing | 182 of 207 | 203 of 207 | 202 of 207 |
  | Proxies, tokens | 58, 1,654,424 | 44, 1,260,873 | 14, 384,901 |

  "Standing" is each task's last reply, some of them on a text edited since. Arm C asked files 31 to 41, 00, 03, 04, 07, 08, 12 to 14, 16, 17, 20, 24 and 26 to 28, and
  from round 2 also 18, 29 and 30. In round 2 it left out 00, 24 and 40, whose tasks arm R asks with the same files loaded. In round 3 arm R asked only
  files 01, 05, 13, 20, 24 and 31, since only R20 had changed. Round 3's C count is after two scorer faults were mended: T1805 and T3003 failed for those alone.
  Much of the rise in arm R is the tasks' repair, not the files'.

  **What each edit was for**

  | Edit | Why |
  |---|---|
  | 16, 34, 35, 36, 41: give each pasted Artifact id | 14 replies of round 1 cited none, most of them from files with no rule for it. In 41 the rule alone changed nothing (0 of 4); an id in a worked reply and in the self-check did (3 of 4) |
  | 13's R14: the interval's level is the Report's | It told the reply to say 80%, whatever the Report gave (T1308) |
  | 26, 33, 37: "never compute one, not even a difference or a remainder" | Three replies subtracted two numbers of the Report |
  | 35's R15: no example of the file is quoted | A reply gave the file's own example time |
  | 24's R4 and 00's P14: a joined category, a slope, a deviation | They named only number columns, so T1405 went to 02 |
  | 24's R20: the cell that carries a run on goes to 01 | It said the opposite of R10 (T0116) |
  | 40's R26, R29, R34 | A log's rows drew in a second file by their subject; a periods script drew in 08 by the word "search"; a smallest list drew in 20 |
  | 29: an effect's sentence opens "If the drawn graph is right," | It used other words than 06 and 38 do |
  | 30's R3: the row lacks the 0.05 | The reply quoted the file's number as the log's |
  | 27's R11: a pasted id | A reply made up a table's id (T2704) |
  | 22 dev prompts, and 5 held-out ones written today | Arm R shows no pasted text, and they didn't say what was pasted. T0818 moved to 16 as T1609, where its warning is taught. T1805 loads 05 too. T2901 and T2903 are now marked as an effects run's |
  | The scorer, each with a test | "speed-up" says a number is a fall; "blank rather than 0" gives no number; "The first step 2024-05-06" lost its year and read as -5 |

  One of these commits, `3aafd893`, changed the wrong prompts, held-out ones among them. `3b45284d` put every task file back and made the intended edits
  alone. No proxy was asked between the two.

  **Each failure left**

  | Task | Arm | Cause |
  |---|---|---|
  | T3401, T3403, T3405 | C | The file: they cite no id. On one text, 2 of the 3 passed in round 2 and none when asked afresh. 34 then got what worked in 41, a worked reply with an id and a self-check line. **That edit is not measured** |
  | T4105 | C | The task: the id it must cite is named in passing, and the question isn't about it |
  | T3103 | R | The file, perhaps: it went to 32 twice, 31 once. 00's P29 and P30 both list a time "known". The prompt doesn't say that clean-lab-1 is another dataset |
  | T0110, T0111 | R | The proxy: it added 25 for the word "notes". Both passed in rounds 1 and 2, and R7 sends them to 01 alone |
  | T1304, T1308 | R | The proxy: 05 for 13. Both passed in rounds 1 and 2, and R17 names 13 |

  **For the held-out sweep.** Many held-out prompts in 18 and 26 to 38 may have the faults mended here in the dev ones: a prompt that doesn't say what was
  pasted, which arm R never shows; and in 18 and 29 a missing `loads_with` or `is_effects`. They were left as they are, since mending them is the
  maintainer's to decide, best before the sweep asks them.

- 2026-12-29. **Before the held-out sweep: the held-out prompts' own faults, and the last edit measured.** No held-out task was asked, and no reply to one was read.

  **The rule for a held-out prompt.** Arm R shows the prompt alone. So where a task pastes text apart from its prompt (`report`), the prompt names what was
  pasted: a Report, a Model card, a log's rows, a warning or a script's words. Where it didn't, a few words were added. A prompt that already named it stands, and so does one
  that holds its paste. A script compared each task with its earlier version: in the held-out ones only `prompt`, `loads_with` and `is_effects` moved.

  | Added | Tasks (51) |
  |---|---|
  | From my Report, most with the run's Workflow | T0504 to T0507, T0509, T0511, T0512, T0514, T0516, T0603, T0605, T0607, T0811, T1113, T1307, T1310, T1702, T1704, T1802, T1806, T2011, T2603, T2703, T2707, T2710, T3802, T3804, T3901, T4106 |
  | From a Model card | T1706, T1909, T1911, T1914, T3604, T3702 |
  | Rows of my `run-log.csv`, with the Workflow where 29 and 30 teach it, and in T2808 | T2802, T2804, T2806, T2808, T2810, T2812, T2814, T2902, T2904, T2906, T3002, T3004, T3006 |
  | A warning, or what my predicting script printed | T0815, T3602, T3504 |
  | `loads_with` 05; `is_effects` | T1806; T2902, T2904 |

  T3602 and T3804 were first worded nearer to two lines of 00's Index, which had not been read then. Both were cut back to neutral words once it had.

  **Other faults of held-out tasks, left as they are**
  - T0815 pastes the warning that moved its dev twin, T0818, to file 16. Its own file is still 08.
  - T1706 asks for a word on a Model card, so 19 may be named for it, not 17.
  - T4102 and T4106 must cite an id that is named only in passing, as T4105 did.
  - Some Run file edits, such as T0819, T2002, T2005, T2009, T2014 and T3102, don't say that a Run file is pasted. No dev one was mended for that.

  **T4105** (dev) now asks for the table whose id it must cite.

  **The dev rounds**, on Haiku: 9 proxies, 236,846 tokens.

  | Arm, file | First | After the mend |
  |---|---|---|
  | C, 34 | 1 of 3 | 3 of 3 |
  | C, 41 | 3 of 4 | 4 of 4 |
  | C, 36 | not asked | 2 of 2 |
  | R, 31 | 2 of 2, then 1 of 2 and 2 of 2 asked afresh | |
  | R, 32 | 2 of 2 | |

  **Why no id was cited.** The files were at fault. T3401, T3405 and T4103 followed the Rules their Patterns row names, and none of those asks for an id. The worked replies
  with one were of other cases, and the self-check alone wasn't enough. Now Output asks for it in both files, and so do 34's R5 and 41's R10; 41's W4 shows it. To make room, 34's rule on
  `__pycache__`, which no Patterns row reached, moved to 36's R10, whose row is "can I share this". Each result is of one ask, so a later one can differ.

  **T3103.** 00's P29 now speaks of a dataset's row known at a time, and P30 of a Predictor. It went to 31 in 2 of 3 asks, against 1 of 3 before: too few to call it settled.
  The third read `released_at` as a Predictor's own date, and the prompt never says that clean-lab-1 is another dataset. The other arm R dev tasks were not asked again on the new 00.

- 2026-12-29, maintainer. **The held-out sweep, on Haiku, at `6ae83ff3`: arm C 162 of 173, arm R 154 of 173.** `session end` said that it stands. 0.5's were
  106 and 104 of 110. On the 109 tasks both sweeps asked: arm C 105 then and 104 now, arm R 103 and 102. The 64 new tasks: 58 and 52. This is
  the measure of 0.6's files. Nothing was tuned on it before it was scored.
  - Arm C's 11 misses: the file 7 (08, 19, 28, 29 and 36: a right answer with no Artifact id, or a banned word that the file doesn't list), the scorer 2,
    the task 1, the proxy 1. Arm R's 19: the task 8 (six never say what the pasted text is about), the file 6, the proxy 5.
  - **What follows:** the faults of the files are mended against new dev tasks, not these. The sweep then has to run again before an export: any edit asks for
    it, and so does the version line of files 00, 24 and 40 once the user raises the version. So it runs once, then, and not twice. A held-out
    task whose fault was seen here is no longer a fair measure of its mend, so the numbers above stay the ones to quote for 0.6.

- 2026-12-29. **What the held-out sweep showed is mended, against new dev tasks.** No held-out task was asked, and no rule was worded after one. The edits below
  are general, and 16 new dev tasks, which make 396 tasks in all, measure them on other data and requests.

  | File | Edit |
  |---|---|
  | 08 | Any plain-sentence answer on pasted text gives its Artifact id (Output, C6). R14 and P10: the Run plan's count of fits is what the plan expects. |
  | 36 | The same, in Output, C4 and W1 |
  | 28 | W3 names the id of the Proposal's own row: an answer to a Proposal has no `evidence`, its `proposal_made` row has (R13) |
  | 29, 19 | A "Words" section with the banned words. 29's R8: an effect not estimated has a size that isn't known |
  | 24 | R6 and R19: what a Lead is, and whether to look into it, go to 15. R10: the Run plan's fits go to 08, its answer to 04. R15: `suite.coverage` goes to 08. R18: censored Units go to 05 with 18 |
  | 40 | R24 leaves censored Units to R18. R31: another result since a new version is the forecast or experiment file's. R32: the table of preparations goes to 37 |
  | 00 | P8 lists the count of fits and `suite.coverage`, P35 the table of preparations |

  **Moved, to make room.** 08's definitions of Warning and Refusal: 16 defines both, and 08 sends each there. 08's "each budget is in minutes": 20's C1 has it. 29's definition of
  Workflow: 28, always loaded with it, has it. The rest of the room came from shorter wording in 08 and 19.

  **Tasks.** T0815 is now T1610, in 16's file: 08 sends every warning to 16, and T1609 is its twin there. T0816 stays in 08, which now teaches the count; 04 answers the Run plan's Proposal, and sends
  its models and search to 08. T1806, T3304, T3502, T3602, T3702 and T3804 say what the paste is about, in a person's words. T2906 asks with 0.03, which its rows hold.

  **Scorer.** A denial may say whom not to tell, or what doesn't let you ("doesn't let you tell a client that nobody saw", T0520's kind). Ten sentences whose "not" denies something else still fail.
  T3504's kind is left as it was. A Report's "it doesn't show that crew causes delays" holds every word of the claim "crew causes delays", so shared words can't tell a quotation from a claim. T3504's own reply also says the word of another
  thing than the pasted text does.

  **The dev round**, on Haiku: 22 proxies, 637,498 tokens.

  | Arm | Files | Pass |
  |---|---|---|
  | C | 08, 19, 28, 29, 30, 36 | 34 of 40: 9 of 11, 7 of 9, 8 of 8, 4 of 5, 2 of 3, 4 of 4 |
  | R | 04, 08, 13, 15, 17, 18, 24, 26, 36, 37, 40 | 55 of 61, with all 7 new routing tasks of 40 |

  **Mended once more, and not measured since:**
  - T0820 and T0821 (C) gave no id: P10 names R14, which didn't ask for one. It does now.
  - T1915 and T1916 (C, 19) and T2908 (C, 29) used a banned word to deny it. Both files now say "even to deny it", and 19's R3 gives the words for "why".
  - T0820 (R) went to 20 for its budget. 24's R20 now gives way to R10 on the count of fits.
  - T1304 and T1308 (R) went to 05, as in the last dev round, though R17 named 13. R17 and 00's P13 now name a forecast run's Report.

  **What still fails**
  - T3005 (C, 30): the scorer. "The distributions tried, which were normal, gamma" names a distribution. T2908 also gives "95%", which its row holds as 0.95.
  - T0408, T0802, T3603 (R): a second file was named. Each passed on every earlier text. T3603 does ask two things.

  File 00's own tasks weren't asked in arm R. The sweep has to run again before an export.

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

- 2026-12-29. **The Toolbox and the guide are mended after the two readings.** The README, `CHANGES.md` and `test_readme.py` are another builder's.
  - **D99, the setting nothing read.** An experiment and an effects run now read each level's spread across the periods of a Target's `spread_by`. The
    column is one of the Clean dataset's, or in an effects run one a Node holds. A row with no period is left out of the spread alone, and counted. A column
    the data lacks is refused before anything is fitted. The log says why it is read, an experiment's Replay script follows it, and an effects one says that
    it leaves the spread out. An effects run's Report never showed a spread, so it shows one only where the setting is named.
    Without the setting, [the byte check](../../byte-check/6598aa96-7bd33108.md) finds 6 of 3,791 files changed. All six are the Replay scripts' files of
    functions, which hold copies of the Toolbox's own code.
  - **Found on the way:** no step of explore ever compared Segments with the best level, though 0.4 built it and the guide said so. The guide no longer
    says it. Wiring it or taking it out is in 0.7's notes, for the user.
  - **The drift items:** D93, D95 to D98 and D100 to D102 are fixed. D94 was a false alarm: explore's plan never reads `suite.pin`, as the guide says.
  - **The reader's stops,** by number:

  | Stop | Answer |
  |---|---|
  | 3 | "Consistent", with the difference, its interval and the caution on a wide one; or "Different", smaller, larger or of the other sign, by how much. A Lead gives the overall miss beside its own. The same in Decide, the effects sentences and the log |
  | 4 | The plan and the run's page say first how many steps are counted, and that the model steps take most of the time and aren't |
  | 6 | The script looks for the weights in the Study it is given, and takes the ones its own run wrote, by their hash. Its error and the README say both ways |
  | 7 | As the reader asked, with the part and the limit. Where another model came first on Confirmation: "Other models did as well or better here" |
  | 8 | A run never lists the Report being written: that one has no record yet. It lists a Report it wrote before, which had shown its held-out results. That exposure is true, so it stays, and the line now says so |
  | 10 | "These are the first 5 of 6 series forecast", with the names of the others and their page. The same for effects, experiment and periods |
  | 11 | Under 20 weeks, the count says that it can't show whether the interval holds its share |
  | 12 | Where the data had nothing to check a graph against, the opening says that. No opening says "Passing the checks" |
  | 13 | The row says that the date column is still read and can make Predictors. It stays the person's choice: the Objective doesn't name them |
  | 25 | The row says why the Split leaves rows out |
  | 26 | "The step ran again, and its later rows hold what it chose then. This undoes no answer you gave." |
  | 28 | Where both ends are rounding, the loss "was the same on these rows", and the interval is 0 to 0 |
  | 29 | "which is better" only where the intervals don't overlap |
  | 30 | The row says that explore and effects both read the setting, and when to name a column |
  | 31 | An open Proposal is "for a later run", and the results stand without it |
  | 32 | "so running one is a check of its own" |
  | 35 | The line on the level says that a prediction interval is of another kind, and the share it was set to hold |
  | Interaction Leads | "were smaller", not "mostly go away"; how many Segments it was picked from; and a caution where the interval nearly reaches 0 |

  - **Left for 0.7,** in its [handoff notes](../../eda-helper-v0.7/handoff-notes.md): stops 22 to 24, 27, 33 and 34, and the sweep's six choices.
  - **Copilot files:** 00, 05, 15, 25, 35, 38 and 40 follow the new words, and so does dev task T2501's Report. No held-out task changed. None was measured
    again: the sweep has to run again before an export anyway.
  - **Report tasks:** four requests used the old words ("hold up", "mostly go away"), so they ask in the new ones. Their answers are the same.
  - Outside Files: the modules above and their tests, `CONTEXT.md`'s entry "Held up", now "Consistent", and ADR 0003's list of Decide's groups.

- 2026-12-29, maintainer. **The ticket is done.** The Copilot files, the guide, the README and `CHANGES.md` say what 0.6 does; the held-out sweep, the
  personas and the beginner reader have run, and what they found is mended or in 0.7's notes. On `c2c24320` the standard tests ran whole:
  four failures, all in tests of old words or a heading, mended and passing. **Before an export** the held-out sweep runs once more, after the
  user raises the version.

- 2026-12-30, maintainer. **The held-out sweep at 0.6.0** (the user asked for the version change), on Haiku: arm C 163 of 173, arm R 164 of 173. It stands by
  `session end`, and `export-check` lets the export go. Eleven of arm C's tasks and nineteen of arm R's had failed on 2026-12-29 and had a file or a prompt changed
  since: 6 and 15 of them pass now, and they are no fair measure of their own mend. On the 109 tasks 0.5 asked too: 104 and 103 now, 105 and 103 then.
  The 19 misses left are in 0.7's notes and weren't mended, since any edit asks for the sweep again.

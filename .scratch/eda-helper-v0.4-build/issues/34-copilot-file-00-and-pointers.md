# Copilot file 00 and the pointers

Type: task
Status: resolved
Blocked by: 30, 31, 32

## What to build

File 00's pointers to the two new files and to what 05 and 06 now teach (G7).

## Files

- copilot/00-start-here.md
- tools/copilot_tasks/00-start-here.toml

## Implements

G7.

## Done when

- The Copilot files' structural checks pass; its tasks are in the file's task set; the file under 9,000 characters. The simulated rounds run once, in 35.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


- Tests phase: `tests/repo/test_copilot_file_00_for_0_4.py` pins, through 00's text (its The files, Terms, Index rows and rules numbered above R16) and `copilot_eval.tasks_from_text` over its task set (ids above T0016), what 0.4 adds: 12 and 13 listed by full name and "fourteen files"; Terms naming the experiment and forecast Workflows; Index lines P12 (experiment, 12) and P13 (forecast, 13), and Index words "time-to-event" (02), "detectable difference" and "Kaplan-Meier" (05), "cox" (08); new rules sending an experiment run to 12, a forecast run to 13, and the capability tie to both 02 and 05; new routing tasks in dev and held-out, routing to 12, 13 and one of 02/05/08. All 21 fail for the missing pointers. Note for the build: the new rules must keep R1's "07" while 12 and 13 fix their own runs' refusals.
- Outside Files (routine, expectations 34 makes wrong): `test_copilot_files.py` now asks for "fourteen files" naming 12 and 13, and Index lines P1 to P13; `test_copilot_file_00.py`'s 0.3 two-to-four-tasks check counts only T0014 to T0016.
- Implement phase: 00 lists 12 and 13 ("fourteen files"), names experiment and forecast among the Workflows, gains Index P12 (12) and P13 (13) and the words time-to-event (P2), detectable difference, Kaplan-Meier, Cpk (P5) and cox (P8); R1 keeps 07 but defers an experiment or forecast run's refusal to R17 (anything of an experiment run: 12; of a forecast run: 13), R18 breaks the capability tie (`suite.add`: 02; reading it: 05), and C3 now says "where R1 says". Tasks T0017 (dev, 12), T0018 (held-out, 13), T0019 (held-out, Cpk to 05). To stay under 9,000 characters (8,991 with CRLF) I tightened wording across 00: the opening's second sentence, Terms (Workflow, Guided search, Prediction interval, Rote feature, Model library), R2/R4/R9/R16, A2, Steps 3-5 and the Output; "What to give Copilot" merged into Always (R9 kept); P1 lost "start working on my files", P5 "such as a median". The 35 rounds should check these cuts did not cost routing.
- Outside Files (routine): `docs/copilot-eval.md` task counts, 132 to 135 and 00's 16 to 19.
- Review fixes: the Output again opens "Asked which files to load," (Spec b's routing trigger); R1 reads "07, whatever it names, except in an experiment or forecast run (R17)"; R9 "never rows of data, nor example values that must not leave your computer"; step 5 "Done when one is picked"; step 3 says "a new chat" on one line to pay for them. 00 is now exactly 9,000 characters with CRLF, so any later addition needs a cut.
- Declined (Standards 1-3): the shared helpers, the version bounds and the `TIES`/`NEW_WORKFLOWS` shape are in the tests phase's file and `test_copilot_file_00.py`, outside this ticket's Files and not this phase's to rewrite; the per-file helpers follow the existing pattern. A shared Copilot-file test helper module is a refactor for its own commit.
- Declined (Standards 4, Spec b): the opening's second sentence and the old "What to give Copilot" heading stay cut, since 00 has no room under 9,000 characters and Steps 1-4 say the same; C3 keeps "went where R1 says", as R1 sits just above it and naming 12 and 13 there would not fit; A- and R-numbered ids mixing under Always is cosmetic. The 35 rounds measure whether the cuts cost routing.
- Wording: the [beginner reader report](../reports/34-beginner-reader.md) (its absolute worktree paths written repo-relative, since no tracked file holds a user path). Fixed: `cox` in backticks (5); "treatment compliance" (4); R18 says `suite.add` is in a Run file (3); the Prediction interval is "a predicted range" (9); an Interaction feature "joins two Predictors" (10); the Guided search's "in a Search plan of fits and a Budget of minutes" (11); the long lines rewrapped. Paid for by "one per task" in the Copilot file Term, P7's "any other `Warning:` line" and the Output's example file name (C1 and The files still give full names); 00 is 8,990 characters with CRLF. Left for the user: whether a Python error, or a forecast refusal not naming `forecast`, in an experiment or forecast run goes to 07 or to 12/13 (1); which of R6/R18 and R17 wins for an experiment or forecast run's Report (2); Terms for time-to-event and detectable difference (6), the opening's cut purpose sentence (7) and R9 under Always (8), all for want of room; the 0.1.0 heading is version.txt's (12); A2 as a certainty to a person.

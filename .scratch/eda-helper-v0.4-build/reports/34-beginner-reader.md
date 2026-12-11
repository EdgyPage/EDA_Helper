Beginner-reader report, ticket 34 (worktree b434, diff against bf254fb)

What a user sees in this diff: `copilot/00-start-here.md`, plus three new task prompts in `tools/copilot_tasks/00-start-here.toml` (T0017 to T0019) and the task counts in `docs/copilot-eval.md`. No docstrings, refusals, Report sentences or Statistics guide entries changed, so steps 1 to 4 of the reading order (cheat sheet, docstrings, notebook and Report, guide entries) have nothing new to read. I read all of 00 as a newcomer would, and checked the new pointers against 02, 05, 08, 12 and 13.

## Stops

1. `copilot/00-start-here.md:80-81` "R1 A refusal or a Python error pasted from a cell: 07, whatever it names, except in an experiment or forecast run (R17)." with `:99` "R17 Anything of an experiment run: 12; of a forecast run: 13."
   - Expected: "whatever it names" to mean always 07.
   - Confused: the exception then takes it back. For a refusal that is fine, since 12 (P3, R9-R14) and 13 (P3, R8-R12) do teach their refusals. But 13's P3 covers only "a refusal naming `forecast`", and neither 12 nor 13 has a rule for a Python error. So a Python error (or a refusal not naming `forecast`) in a forecast run is sent to a file that can't handle it. I couldn't tell whether 07 or 13 is right.
   - Held: stuck.

2. `copilot/00-start-here.md:88` "R6 Explaining an effects run's Report: 06. Any other Report: 05." against `:99` R17 and `:116` "apply the Rules, R1 first".
   - Expected: one rule per case.
   - Confused: an experiment or forecast run's Report is "any other Report" (05) under R6 and "anything of an experiment run" (12/13) under R17. Step 2 sets an order only for R1, so I had to guess that the newer, more specific R17 wins. The same tie exists between R18 "Reading capability, such as Cpk: 05" and a capability table inside an experiment run's Report.
   - Held: a reread, then a guess.

3. `copilot/00-start-here.md:100` "R18 Capability in `suite.add`: 02. Reading capability, such as Cpk: 05."
   - Expected: to know Cpk (Green Belt), but `suite.add` is not defined anywhere in 00. Nothing tells me capability is something I "add" to a suite, or what a suite is.
   - Confused: I worked it out from P8's "`Warning: suite...`" and 02 line 70.
   - Held: a reread.

4. `copilot/00-start-here.md:75` "P12 | "an experiment run", "my designed experiment", factors, compliance | 12".
   - Expected: to know "factors" from DOE.
   - Confused: "compliance" is a word I would not type. Compliance with what: regulation, spec, protocol? Only 12's R7 says it means whether a row got its assigned treatment.
   - Held: a moment.

5. `copilot/00-start-here.md:71` "P8 | ... `fit_weights`, cox, a `Warning: suite...` line | 08".
   - Expected: quoted phrases or code names, like the rest of the row.
   - Confused: a bare lowercase "cox", neither quoted nor in backticks, reads like a typo. Cox regression is past Green Belt, so I didn't know it is a model name for time-to-event Targets (08 line 29).
   - Held: a moment, then a look-up.

6. `copilot/00-start-here.md:68` "P5 | ... a detectable difference, Kaplan-Meier, Cpk | 05" and `:65` "a time-to-event Target" (P2).
   - Confused: "time-to-event Target" and "detectable difference" appear nowhere in 00's Terms. I guessed time-to-event meant survival or wait time, and detectable difference meant something power-related. Kaplan-Meier I know only by name.
   - Held: a moment each.

7. `copilot/00-start-here.md:3` "Follow the steps in order, as written, and add nothing to them."
   - Expected: what the file is for and what to do first. The cut sentence ("Find your words in the Index, load the file it names in a new chat...") used to say this.
   - Confused: I now read 37 lines of Terms before learning what the file does.
   - Held: a moment. The Steps make up for it.

8. `copilot/00-start-here.md:102-106` "## Always / R9 Paste column names...".
   - Expected: R9 among the Rules, since the Rules jump R8 to R10. Under "Always" I expected only A-numbered items.
   - Confused: I searched for R9 before finding it under "Always".
   - Held: a moment.

9. `copilot/00-start-here.md:37` "Prediction interval: a range meant to hold, say, 90 of 100 outcomes".
   - Confused: the cut dropped "around a number prediction", so the range is not tied to anything. Outcomes of what?
   - Held: a moment.

10. `copilot/00-start-here.md:34-35` "an Interaction feature joins two."
    - Confused: two of what, columns or Predictors? The antecedent sits a clause back.
    - Held: a moment.

11. `copilot/00-start-here.md:29-31` "scored by a Stand-in model; its Search plan lists the fits, its Budget the minutes."
    - Confused: "its Budget the minutes" has its verb elided; I read it twice to get "the minutes it plans for".
    - Held: a reread.

12. `copilot/00-start-here.md:1` "Copilot files for EDA Helper 0.1.0".
    - Confused: a version 0.1.0 heading over 0.4 content (experiment and forecast). It does match `eda_helper/version.txt`, so it is consistent, but a reader may wonder whether the file is current.
    - Held: a moment.

Side note, not a reading stop: lines 37, 118 and 119 now run past the file's usual line width after the cuts. No effect on meaning.

## Sentences that claim more than their numbers show

There are no Report or Statistics guide sentences in this diff. In 00 itself:
- `:109-110` "A2 Copilot never computes or invents a number: it quotes the Report's numbers or yours." This reads to a person as a certainty about Copilot's behaviour, not an instruction. The cut "Check each against the Report" now carries less: the old wording also named Artifact ids as what Copilot quotes.
- `tools/copilot_tasks/00-start-here.toml` T0019 "What does its Cpk of 0.91 tell me?" is a fine prompt, not a claim.

## Three costliest stops

1. R1's experiment/forecast exception sends a Python error, or a forecast refusal not naming `forecast`, to 12 or 13, and neither file has a rule for it (stop 1, stuck).
2. The R6 vs R17 (and R18 vs R17) tie over an experiment or forecast run's Report, with no rule order beyond "R1 first" (stop 2).
3. `suite.add` in R18, never defined in 00 (stop 3).

Files read: `copilot/00-start-here.md`, `tools/copilot_tasks/00-start-here.toml`, `docs/copilot-eval.md`, and for cross-checks `copilot/02-writing-a-run-file.md`, `05-reading-a-report.md`, `08-choosing-models.md`, `12-an-experiment-run.md`, `13-a-forecast-run.md` (the worktree's absolute paths written repo-relative, since no tracked file holds a user path).

Beginner-reader report: ticket 47 (Copilot file 00 rewritten for 0.3, plus one-line pointers in 01, 03, 04, 07 and 09)
Worktree: the ticket's worktree, diff against 0faaeb9.

This ticket changes no docstrings, printouts, refusals or Report sentences. What I read: copilot/00-start-here.md in full, the pointer lines in 01, 03, 04, 07 and 09, the tasks T0014 to T0016 in tools/copilot_tasks/00-start-here.toml, and the count lines in docs/copilot-eval.md. I looked up a few words in CONTEXT.md, and each lookup is counted as a stop below. The names the tasks use do exist in the Toolbox: `prediction_interval_low`/`_high` and `table:psi-between-years`.

## Stops

### copilot/00-start-here.md

1. **L1**: "Copilot files for EDA Helper 0.1.0: start here"
   - I expected 0.3, since this file now indexes 0.3 topics (search, intervals, drift).
   - version.txt does say 0.1.0, so the title matches the shipped version. But a reader sees 0.3-era words under a 0.1.0 title.
   - Cost: a moment.

2. **L4-5**: "Asked which files to load, Copilot follows the Output."
   - The opening participle has no clear subject. I first read it as "you, when asked...".
   - Cost: a reread.

3. **L14**: "Raw data: your data as the database wrote it, in CSV files."
   - The old line said "or zips of them". File 03 L12 and file 01 L47 (`orders.zip`) still say zips work.
   - I wondered whether zips stopped being supported.
   - Cost: a moment. It is also a small factual narrowing.

4. **L25-27**: "A **Bayesian network** models a Node's values given its parents'. A **Markov blanket**: the columns past which the rest tell nothing more about the Target."
   - "parents'" is a possessive of a word this file never defines.
   - "past which" is hard to parse. I had to look up CONTEXT.md L252 to learn it means "once you know these columns, the rest add nothing".
   - Bayesian network appears nowhere else in 00 (no Index row, no rule), so I didn't know why a routing file defines it.
   - Cost: stuck until the CONTEXT.md lookup.

5. **L31-33**: "Guided search: an explore run comparing ways to prepare and fit, one **Stage** (one choice) at a time, each scored by a **Stand-in model**."
   - "each" could mean each Stage or each way.
   - "Stand-in model" only names itself. Stand-in for what? A cheaper model standing in for the final one? I had to guess.
   - Cost: a reread, then a guess.

6. **L34-35**: "Plain fit: a fit with the run's own settings; a **Variant** changes one choice."
   - Is "the run's own settings" the Run file's settings, as opposed to the search's? I had to work that out.
   - More broadly, Stage, Stand-in model, Search plan, Plain fit, Variant, Leaderboard and Interaction feature are all defined, yet none appears in the Index or Rules. A router file teaches words its reader never uses here, which cost reading time for no routing gain. (The tests pin all 17 words, so this looks deliberate, but the reader doesn't know that.)
   - Cost: a reread.

7. **L37**: "An **Interaction feature** joins two Predictors."
   - "joins" read like a SQL join or a concatenation. CONTEXT.md says "made from two Predictors together so a model can represent their joint" effect.
   - Cost: a moment.

8. **L66 (P2)**: "what a wrong call costs"
   - No Term says that costs live in the Run file (`objective.costs`).
   - Cost: a moment. I trusted the row.

9. **L72 (P8)**: "`fit_weights`"
   - Undefined in 00. Row weights? Model weights in an ensemble? File 08 L97 shows it is `suite.fit_weights`, but nothing in 00 hints at it.
   - Cost: a moment for routing, though I couldn't say what I'd be asking about.

10. **L69 (P5)** "a learning curve, interval coverage, drift" and **L75 (P11)** "the paired difference, drift"
    - "learning curve" sits right next to the defined "Model curve" but is not defined itself.
    - "interval coverage" is not defined.
    - "the paired difference" made me think of a paired t-test. It actually means two runs' models predicting the same Validation rows (file 11 L84).
    - "drift" appears in both P5 and P11, so I went to the Rules and found R16.
    - Cost: a reread.

11. **L88-89**: Rules go R8 then R10. R9 sits under "What to give Copilot" (L100).
    - I scanned for a missing rule. This was already so before the ticket.
    - Cost: a moment.

12. **L96**: "R16 Drift or unusual rows in an explore run's Report: 05. In a describe run's: 11."
    - The elliptical "a describe run's" took a second pass to read as "In a describe run's Report".
    - It also left me unsure where drift in a *comparison* of two runs goes (11, by R13?).
    - Cost: a reread.

13. **L121-122** (Step 5): "pick from The files the one whose task is yours; if none is, these files don't cover it. Done when you have picked one; go to step 3."
    - If none covers it, there is nothing to pick, yet the step says "Done when you have picked one; go to step 3".
    - The Output (L127-128) then says Copilot "names the closest file".
    - So which is it: stop, or take the closest? The two conflict.
    - Cost: stuck for a while. I settled on "take the closest" from the Output.

### Pointer files

14. **01-studies-and-runs.md L78-79**: "Writing a Run file: `02-writing-a-run-file.md`; its models and search: `08-choosing-models.md`."
    - "its" could mean the Run file's or the run's.
    - "search" is undefined anywhere in 01 (no Guided search Term there).
    - Cost: a moment.

15. **03-a-cleaning-script.md L74-75**: "Days between two dates, holidays or earlier values per Unit: `columns.features`"
    - "Unit" is used nowhere else in file 03 and has no Term there.
    - "earlier values per Unit" (lag values) took a reread to decode.
    - Cost: a reread.

16. **07-fixing-a-refusal.md L85**: "(`suite` or the search: `08-choosing-models.md`;"
    - "the search" is undefined in 07.
    - Cost: a moment.

17. **09-graphs-and-notes.md L13-14**: "file `05-reading-a-report.md` reads the curve."
    - "reads" here means "explains". I first took it as a file reading data.
    - Cost: a moment.

## Sentences that claim more than their numbers show

- **copilot/00-start-here.md L26-27**: "A **Markov blanket**: the columns past which the rest tell nothing more about the Target."
  - This states as fact what the Toolbox estimates from data.
  - CONTEXT.md L254-255 hedges it: "A search in the data tries to find such a set".
  - A reader may take a blanket found in the data as proof that the other columns don't matter.

No Report or Statistics guide sentence changed in this diff.

## Three costliest stops

1. **00 L121-122 with L126-128**: Step 5 says "if none is, these files don't cover it", then "Done when you have picked one". The Output says Copilot names the closest file. These conflict about what to do when no row fits.
2. **00 L25-27**: the Bayesian network and Markov blanket Terms ("given its parents'", "the columns past which the rest tell nothing more"). I couldn't parse them without CONTEXT.md, and the Markov blanket line overstates certainty.
3. **00 L31-35**: the Guided search, Stand-in model, Plain fit and Variant Terms. Their meanings are ambiguous ("each", "stand-in for what", "the run's own settings"), and none of these words is used anywhere else in the routing file.

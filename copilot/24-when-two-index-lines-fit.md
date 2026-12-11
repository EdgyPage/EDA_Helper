# Copilot file 24: When two Index lines fit (EDA Helper 0.1.0)

**Follow the steps below in order, as written, and add nothing to them.** Load this file
with `00-start-here.md`, never alone: when two of 00's Index lines fit a request, these Rules
choose the file to load.

## Terms

- **Index line**: a row of 00's Index, such as P5, naming the words a person would type and
  the file to load for them.
- **Rule**: one line below, R1 to R22, sending one kind of request to its file, or to two
  files when it says "with" or "beside". R8 (two tasks in one request) and R9 (what to
  paste) are in 00, since every request keeps them.
- **Alone**: a rule saying "alone" sends the request to its file and to no other.

## Rules: when two lines seem to fit

- **R1** A refusal or a Python error pasted from a cell: 07 alone, even one naming a run
  or `open_run`, and every "`run.json` isn't a valid Run file" refusal, whatever key it
  lists; except one naming a graph (09), a describe run or `compare_with` (11), any other
  refusal or warning about `suite` or `columns.fills` (16), or of an experiment or
  forecast run (R17).
- **R2** A change to Raw data before its types are read, or one no Proposal offers (rows
  to leave out): 03. Answering a Proposal: 04.
- **R3** Writing a Cleaning script's code: 03. Only naming it in a Run file's
  `cleaning_scripts`: 02.
- **R4** A new column from other columns' values, such as a ratio or a sum, or the Split:
  14, not 02. The time from one date column to another, as a Predictor or a time-to-event
  Target: 02.
- **R5** Drawing or saving a Causal graph: 06. Naming a saved graph in a Run file: 02.
- **R6** Explaining an effects run's Report, or whether X makes Y happen and how sure that
  is: 06. A Lead: 15. Any other Report: 05.
- **R7** Starting or opening a run, or `run.go()`: 01, a periods run too; an experiment or
  forecast run: R17 alone. Answering what `run.go()` stopped to ask, and carrying on with
  `run.go()` after it: 04 alone.
- **R10** Choosing or narrowing models, or a model's settings: 08; a warning on them: 16,
  even if its fix names models. Writing any other Run file section: 02.
- **R11** Asking for a graph, or writing an Analyst note: 09. Explaining a Report's graph: 05.
- **R12** Using a model after the run, a prediction file, or a cell showing a Model card or
  any of its fields: 10 alone. Explaining a pasted Model card's values: 19.
- **R13** A run with no Target, or comparing two runs: 11.
- **R14** Writing `effects.what_if`: 02. Reading a what if in an effects run's Report: 06.
- **R15** A Report's interval coverage: 05. A prediction file's interval or set: 10.
- **R16** Drift or unusual rows in an explore run's Report: 05; in a describe run's: 11.
- **R17** Anything of an experiment run: 12; of a forecast run: 13.
- **R18** Capability in a Run file's `suite.add`: 02. Reading capability (Cpk), a model's
  score, drift, the best level or time to event: 05 with 18. The leaderboard's ranking,
  the search's path, or a time-to-event (Cox) model's score, Harrell's C: 08 alone.
- **R19** What a word means: 17. Doing the task the word belongs to: that task's file.
- **R20** Choosing models: 08. Only the search, its budget or a pin, even of one model: 20,
  with 08 beside it when the models fitted change too.
- **R21** A Clean dataset as a CSV file: 21. A periods run's Run file, its search by group
  too: 22, with 02 beside it for any other section.
- **R22** Carrying a describe run's "Questions worth asking" into an explore run:
  23, not 02 or 11.

## Steps

1. **List.** Goal: the Index lines that fit. Action: list each Index line of 00 whose words
   fit the request. Done when listed: if one fits, go to step 3; if two or more, step 2.
2. **Apply.** Goal: one file. Action: apply the Rules, R1 first. Done when one file is left,
   or two for two tasks (R8 in 00); go to step 3.
3. **Reply.** Goal: the files named. Action: reply as 00's Output says. Done when replied.

## Self-check

- **C1** Each file named is the one a fitting rule names, by its full name in 00's The files.
- **C2** A rule saying "alone" left no second file named.
- **C3** Neither 00 nor 24 is named.

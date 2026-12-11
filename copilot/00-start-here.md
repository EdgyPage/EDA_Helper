# Copilot files for EDA Helper 0.1.0: start here

**Follow the steps in order, as written, and add nothing to them.** Find your words in the
Index, load the file it names in a new chat, and send your request. Copilot, asked which files
to load, follows the Output section below.

## Terms

- **Copilot file**: one of the twenty-three files here; each teaches one task. Every word these
  files use, such as Study, Proposal, Guided search or Model card, is defined in
  `17-what-a-word-means.md`.
- **Workflow**: an ordered list of steps to one goal: prepare, explore, effects, periods,
  describe, experiment or forecast. A **run** is one run of a Workflow, started in a notebook.
- **Time-to-event** Target: how long each item followed, such as a part or a customer,
  waits for an event.
- **Detectable difference**: the difference a Report's rows would have detected 80% of the
  time.

## The files

- `00-start-here.md`: this index.
- `01-studies-and-runs.md`: a Study and its runs.
- `02-writing-a-run-file.md`: a Run file's sections.
- `03-a-cleaning-script.md`: writing a Cleaning script.
- `04-answering-proposals.md`: a Decision on a Proposal.
- `05-reading-a-report.md`: explaining a Report.
- `06-the-causal-graph.md`: a Causal graph, and an effects run's Report.
- `07-fixing-a-refusal.md`: a refusal's fix, or a warning.
- `08-choosing-models.md`: an explore run's models, settings, fills and search.
- `09-graphs-and-notes.md`: a graph for a Report, or an Analyst note.
- `10-a-run-s-models-afterwards.md`: a run's model on new data, its Model card.
- `11-describe-and-comparing-runs.md`: a run with no Target, and comparing runs.
- `12-an-experiment-run.md`: an experiment run.
- `13-a-forecast-run.md`: a forecast run.
- `14-a-split-and-combinations.md`: the Split, or a new column.
- `15-a-lead.md`: a Lead in a Report.
- `16-a-model-warning.md`: a model's warning or refusal.
- `17-what-a-word-means.md`: what a word these files use means.
- `18-a-report-s-model-and-data-parts.md`: a Report's model scores, drift, capability, best
  level or time to event.
- `19-a-model-card.md`: reading a Model card.
- `20-the-guided-search.md`: the Guided search, its budget and pins.
- `21-a-clean-dataset-as-a-csv-file.md`: a Clean dataset as a CSV file.
- `22-a-periods-run-file.md`: a periods run's Run file.

## Index: when you would type X, load Y

| ID | You would type | Load |
|---|---|---|
| P1 | "make a Study", "start a run", "open my run", "apply my edit", "run.edit.json", "the example Study", "the Statistics guide", "on another computer", "the take-away Dashboard" | 01 |
| P2 | "make X the Target", "offer the Predictors", "my hypothesis", "a Grouping column", "what a wrong call costs", `effects.what_if`, a time-to-event Target, a Run file section such as `objective` | 02 |
| P3 | "clean my Raw data", "leave out test rows", "-999 means unknown", "strip the $", "one column holds two values", "before the types are read" | 03 |
| P4 | a Proposal's id, such as `type:order_date`, "accept", "reject", "change the type", "accept_all", "the Run plan", "waits for your Decision" | 04 |
| P5 | "what does the Report say", "summarise it for my manager", a Report's number, an Artifact id, the Run summary, a learning curve, interval coverage, drift, a detectable difference, Kaplan-Meier, Cpk | 05 |
| P6 | "Causal graph", "Node", "draw how X leads to Y", "the effects run's Report", "if the drawn graph is right", "what if X were set to", the Markov blanket | 06 |
| P7 | a refusal, a Python error from a cell, "the cell stopped with", any other `Warning:` line | 07 |
| P8 | "fit only", "fewer models", "too slow", "the leaderboard", "fill the blanks", the Model library, the search, its budget, `fit_weights`, `cox` | 08 |
| P9 | "add a graph of", "plot X by Y", the Graph menu, "write an Analyst note", `notes.md` | 09 |
| P10 | "use the model on new data", "predict", `run.model`, a prediction file, a prediction interval, a prediction set, a Model card | 10 |
| P11 | "what is in my data", "no Target yet", "a describe run", "compare with my last run", `compare_with`, the paired difference, drift | 11 |
| P12 | "an experiment run", "my designed experiment", factors, treatment compliance | 12 |
| P13 | "a forecast run", "forecast the next weeks", the `forecast` section | 13 |
| P14 | "the Split", "a seed", "X divided by Y", "a new column from two columns" | 14 |
| P15 | a Lead, a Segment, "why is X worse" | 15 |
| P16 | a `Warning: suite...` line | 16 |
| P17 | "what does X mean", "what is a Stage", a word in these files | 17 |
| P18 | AUC, "how accurate", importance, "Benchmark", Pp, Ppk, "a share without the event" | 18 |
| P19 | the card's `predictors`, `formula` or `rules`, `chosen_by_only` | 19 |
| P20 | "search for longer", "no search", `suite.pin`, "keep this choice" | 20 |
| P21 | "as a CSV file", "for a colleague", `eh.to_csv` | 21 |
| P22 | "a periods run", "Periods along", "day by day", `periods.grain` | 22 |

## Rules: when two lines seem to fit

- **R1** A refusal or a Python error pasted from a cell: 07, except one naming a graph
  (09), `compare_with` or a describe run (11), a model (16), or of an experiment or
  forecast run (R17).
- **R2** A change to Raw data before its types are read, or one no Proposal offers (rows
  to leave out): 03. Answering a Proposal: 04.
- **R3** Writing a Cleaning script's code: 03. Only naming it in a Run file's
  `cleaning_scripts`: 02.
- **R4** A new column from other columns, such as a ratio, or the Split: 14, not 02.
- **R5** Drawing or saving a Causal graph: 06. Naming a saved graph in a Run file: 02.
- **R6** Explaining an effects run's Report: 06. A Lead: 15. Any other Report: 05.
- **R7** Starting or opening a run, or `run.go()`: 01. What `run.go()` stopped to ask: 04.
- **R8** Two tasks in one request: name both files; send each in a new chat with its file.
- **R9** Paste column names, Run file sections, Report sentences and refusal messages. For a
  column's type, paste its row of the Types form (`table:types-form` in prepare's Report),
  never rows of data, nor example values that must not leave your computer.
- **R10** Choosing or narrowing models, or a model's settings: 08; a warning on them: 16.
  Writing any other Run file section: 02.
- **R11** Asking for a graph, or writing an Analyst note: 09. Explaining a Report's graph: 05.
- **R12** Using a model after the run, or a prediction file: 10. Reading its Model card: 19.
- **R13** A run with no Target, or comparing two runs: 11.
- **R14** Writing `effects.what_if`: 02. Reading a what if in an effects run's Report: 06.
- **R15** A Report's interval coverage: 05. A prediction file's interval or set: 10.
- **R16** Drift or unusual rows in an explore run's Report: 05; in a describe run's: 11.
- **R17** Anything of an experiment run: 12; of a forecast run: 13.
- **R18** Capability in a Run file's `suite.add`: 02. Reading capability (Cpk), a model's
  score, drift, the best level or time to event: 05 with 18.
- **R19** What a word means: 17. Doing the task the word belongs to: that task's file.
- **R20** Choosing models: 08. Only the search, its budget or a pin: 20, with 08 beside it
  when models change too.
- **R21** A Clean dataset as a CSV file: 21. A periods run's Run file: 22, with 02 beside it
  for any other section.

## Always

- **A1** Copilot writes only Run file edits, Cleaning scripts and notebook cells calling the
  Toolbox's public names, never the Toolbox's own code.
- **A2** Copilot never computes or invents a number: it quotes the Report's numbers and
  Artifact ids, or yours. Check each number it gives against the Report.

## Steps

1. **Find.** Goal: the file for your request. Action: find your words in the Index. Done when
   you have read it: if one row fits, go to step 3; if two fit, step 2; if none fits, step 5.
2. **Break the tie.** Goal: one file. Action: apply the Rules, R1 first. Done when one file
   is left, or two for two tasks (R8); go to step 3.
3. **Load.** Goal: the file in a new chat. Action: in a new Copilot chat, attach or paste the
   file. Done when Copilot has it; go to step 4.
4. **Ask.** Goal: your request answered. Action: send it, with what R9 says to paste. Done
   when Copilot replies.
5. **No row fits.** Goal: a file chosen. Action: pick the file in The files whose task is
   yours; if none is, these files don't cover it. Done when one is picked; go to step 3.

## Output

Asked which files to load, Copilot replies with each file's full name, such as
`02-writing-a-run-file.md`, one per line, and nothing else; if no row fits, it names the
closest file in The files.

## Self-check

- **C1** Each file named is in The files, by its full name.
- **C2** One file per task (R8).
- **C3** Refusals and Python errors went where R1 says.
- **C4** Nothing pasted holds rows of data (R9).

# Copilot files for EDA Helper 0.1.0: start here

**Follow the steps in order, as written, and add nothing to them.**

## Terms

- **Toolbox**: EDA Helper, the folder `eda_helper/`: it analyses a table and writes a Report.
- **Copilot file**: one of the fourteen files here, one per task.
- **Study**: one business problem's folder: your data and every run.
- **Workflow**: ordered steps to one goal: prepare, explore, effects, periods,
  describe, experiment or forecast. A **run** is one run of it, started in a notebook.
- **Raw data**: your data as the database wrote it, in CSV files or zips.
- **Run file**: `run.json` in a run's folder, naming its **Targets** (columns it explains), the
  **Predictors** offered for each, its **Grouping columns** (each value analysed apart) and how
  its **Split** divides the rows.
- **Dashboard**: a browser page that edits a Run file and draws a Causal graph; a run's own is
  its **Take-away Dashboard**.
- **Cleaning script**: your Python file that fixes Raw data before its types are read.
- **Proposal**: a change the Toolbox offers, with its evidence; your **Decision** answers it.
- **Report**: the page a run writes; each claim cites an **Artifact**, such as
  `table:types-form`. Its **Run summary** gives each step's time and memory; an
  **Analyst note** is your text in it, never evidence.
- **Causal graph**: which business quantities you believe affect which, each a **Node**. A
  **Bayesian network** models a Node given its parents. A **Markov blanket**: columns that,
  once known, leave the rest nothing to add on the Target.
- **Refusal**: `Refused: ...` ending a stopped cell. A **Warning** (`Warning: ...`) stops
  nothing.
- **Model library**: every model the Toolbox fits, by Target type.
- **Guided search**: an explore run trying ways to prepare and fit, one **Stage** (choice) at
  a time, scored by a **Stand-in model**, in a **Search plan** of fits and a **Budget** of
  minutes.
- **Plain fit**: a fit with the run's own settings; a **Variant** changes one choice. The
  **Leaderboard** ranks a Target's fits.
- **Rote feature**: a Predictor made from a column by its type, such as a date's month; an
  **Interaction feature** joins two Predictors.
- **Model card**: a fitted model's record, to use on new data.
- **Prediction interval**: a predicted range meant to hold, say, 90 of 100 outcomes;
  a **Prediction set** lists classes for a class Target.
- **Graph request**: a graph a Run file's `graphs` asks for. A **Model curve**: a model's
  prediction as one Predictor moves.
- **Unusual rows**: rows whose values rarely occur together. **Drift**: Predictor values
  changing across the Split or over time.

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

## Index: when you would type X, load Y

| ID | You would type | Load |
|---|---|---|
| P1 | "make a Study", "start a run", "open my run", "apply my edit", "run.edit.json", "the example Study", "as a CSV file", "the Statistics guide", "on another computer", "the take-away Dashboard" | 01 |
| P2 | "make X the Target", "offer the Predictors", "my hypothesis", "a Grouping column", "the Split", "X divided by Y", "a new column from two columns", "what a wrong call costs", `effects.what_if`, a time-to-event Target, a Run file section such as `objective` | 02 |
| P3 | "clean my Raw data", "leave out test rows", "-999 means unknown", "strip the $", "one column holds two values", "before the types are read" | 03 |
| P4 | a Proposal's id, such as `type:order_date`, "accept", "reject", "change the type", "accept_all", "the Run plan", "waits for your Decision" | 04 |
| P5 | "what does the Report say", "summarise it for my manager", a Report's number, an Artifact id, the Run summary, a learning curve, interval coverage, drift, a detectable difference, Kaplan-Meier, Cpk | 05 |
| P6 | "Causal graph", "Node", "draw how X leads to Y", "the effects run's Report", "if the drawn graph is right", "what if X were set to", the Markov blanket | 06 |
| P7 | a refusal, a Python error from a cell, "the cell stopped with", any other `Warning:` line | 07 |
| P8 | "fit only", "fewer models", "too slow", "the leaderboard", "fill the blanks", the Model library, the search, its budget, `fit_weights`, `cox`, a `Warning: suite...` line | 08 |
| P9 | "add a graph of", "plot X by Y", the Graph menu, "write an Analyst note", `notes.md` | 09 |
| P10 | "use the model on new data", "predict", `run.model`, a prediction file, a prediction interval, a prediction set, a Model card | 10 |
| P11 | "what is in my data", "no Target yet", "a describe run", "compare with my last run", `compare_with`, the paired difference, drift | 11 |
| P12 | "an experiment run", "my designed experiment", factors, treatment compliance | 12 |
| P13 | "a forecast run", "forecast the next weeks", the `forecast` section | 13 |

## Rules: when two lines seem to fit

- **R1** A refusal or a Python error pasted from a cell: 07, whatever it names, except
  in an experiment or forecast run (R17).
- **R2** A change to Raw data before its types are read, or one no Proposal offers (rows
  to leave out): 03. Answering a Proposal: 04.
- **R3** Writing a Cleaning script's code: 03. Only naming it in a Run file's
  `cleaning_scripts`: 02.
- **R4** A new column from other columns, such as a ratio: 02 (prepare's Run file).
- **R5** Drawing or saving a Causal graph: 06. Naming a saved graph in a Run file: 02.
- **R6** Explaining an effects run's Report: 06. Any other Report: 05.
- **R7** Starting or opening a run, or `run.go()`: 01. What `run.go()` stopped to ask: 04.
- **R8** Two tasks in one request: name both files; send each in a new chat with its file.
- **R10** Choosing or narrowing models, or a model's settings: 08. Writing any other Run file
  section: 02.
- **R11** Asking for a graph, or writing an Analyst note: 09. Explaining a Report's graph: 05.
- **R12** Using a model after the run, or a prediction file: 10.
- **R13** A run with no Target, or comparing two runs: 11.
- **R14** Writing `effects.what_if`: 02. Reading a what if in an effects run's Report: 06.
- **R15** A Report's interval coverage: 05. A prediction file's interval or set: 10.
- **R16** Drift or unusual rows in an explore run's Report: 05; in a describe run's: 11.
- **R17** Anything of an experiment run: 12; of a forecast run: 13.
- **R18** Capability in a Run file's `suite.add`: 02. Reading capability, such as Cpk: 05.

## Always

- **R9** Paste column names, Run file sections, Report sentences and refusal messages. For a
  column's type, paste its row of the Types form (`table:types-form` in prepare's Report),
  never rows of data, nor example values that must not leave your computer.
- **A1** Copilot writes only Run file edits, Cleaning scripts and notebook cells calling the
  Toolbox's public names, never the Toolbox's own code.
- **A2** Copilot never computes or invents a number: it quotes the Report's numbers or
  yours. Check each against the Report.

## Steps

1. **Find.** Goal: the file for your request. Action: find your words in the Index. Done when
   one row fits (go to step 3), two do (step 2) or none (step 5).
2. **Break the tie.** Goal: one file. Action: apply the Rules, R1 first. Done when one file
   is left, or two for two tasks (R8); go to step 3.
3. **Load.** Goal: the file loaded. Action: attach or paste it in a new chat. Done when
   Copilot has it; go to step 4.
4. **Ask.** Goal: your request answered. Action: send it, with what R9 says to paste. Done
   when Copilot replies.
5. **No row fits.** Goal: a file chosen. Action: pick the file in The files whose task is
   yours; if none is, these files don't cover it. Done when one is picked; go to step 3.

## Output

Asked which files to load, Copilot names each by its full name, one per line, and nothing
else; if no row fits, the closest in The files.

## Self-check

- **C1** Each file named is in The files, by its full name.
- **C2** One file per task (R8).
- **C3** Refusals and Python errors went where R1 says.
- **C4** Nothing pasted holds rows of data (R9).

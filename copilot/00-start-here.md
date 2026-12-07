# Copilot files for EDA Helper 0.1.0: start here

**Follow the steps below in order, as written, and add nothing to them.** You follow the
Steps: find your words in the Index, load the one file it names into a new chat, then send
your request. Copilot, given this file, follows the Output when asked which files to load.

## Terms

- **Toolbox**: EDA Helper, the folder of Python `eda_helper/`, which reads a table of data,
  runs the routine analysis on it and writes a Report.
- **Copilot file**: one of the twelve files in this folder; each teaches Copilot one task.
- **Study**: the folder for one business problem, holding your data and every run.
- **Workflow**: an ordered list of steps to one end goal: prepare, explore, effects, periods
  or describe. A **run** is one run of a Workflow, started in a notebook.
- **Raw data**: your data as it left the database, every value a string, in CSV files or zips
  of them.
- **Run file**: `run.json` in a run's folder, which says what the run reads and does: its
  **Targets** (columns it explains), the **Predictors** offered for each, its **Grouping
  columns** (each value analysed apart) and how its **Split** divides the rows.
- **Dashboard**: a page, opened in a browser, that edits a Run file and draws a Causal graph.
- **Cleaning script**: a short Python file you write to fix your Raw data before prepare
  reads its types.
- **Proposal**: a change the Toolbox offers, with its evidence; your **Decision** answers it.
- **Report**: the page a run writes once it is done; each claim cites an **Artifact**, a file
  with an id such as `table:types-form`.
- **Causal graph**: a drawing of which business quantities you believe affect which, each a
  **Node**; an effects run reads it.
- **Refusal**: the Toolbox's message, `Refused: ...` on the last line of a stopped cell. A
  **Warning**, a line `Warning: ...` in a cell's output (not a Proposal's warning), stops
  nothing: the run goes on as written.
- **Take-away Dashboard**: a run's own Dashboard, one page in its folder holding its Run file,
  to edit the run on a computer whose browser runs scripts.
- **Model library**: every model the Toolbox can fit, with the Target types each takes,
  when it runs and its time and memory cost; a Run file chooses from it.
- **Model card**: the written record of one fitted model, so it can be rebuilt and used on
  new data after the run.
- **Graph request**: one graph a person asks a run's Report to draw, in its Run file's
  `graphs`, of a kind from file 09's Graph menu.
- **Analyst note**: text a person writes beside a part of a Report, shown as theirs and
  never cited as evidence.
- **Run summary**: the part of a Report saying how long each step took, the memory it used
  and a rough count of its operations.

## The files

- `00-start-here.md`: this index.
- `01-studies-and-runs.md`: making and opening a Study and a run, in a notebook.
- `02-writing-a-run-file.md`: what to write in a Run file's sections.
- `03-a-cleaning-script.md`: writing a Cleaning script.
- `04-answering-proposals.md`: reading a Proposal and writing your Decision.
- `05-reading-a-report.md`: explaining a Report from its own numbers.
- `06-the-causal-graph.md`: drawing a Causal graph and reading an effects run's Report.
- `07-fixing-a-refusal.md`: from a refusal message to the change that fixes it, and reading a
  warning.
- `08-choosing-models.md`: which models an explore run fits, their settings, and fills.
- `09-graphs-and-notes.md`: asking a Report for a graph, and writing an Analyst note.
- `10-a-run-s-models-afterwards.md`: a run's model after the run: predicting on new data,
  and its Model card.
- `11-describe-and-comparing-runs.md`: a describe run, with no Target, and comparing two
  runs.

## Index: when you would type X, load Y

| ID | You would type | Load |
|---|---|---|
| P1 | "make a Study", "start working on my files", "start a run", "open my run", "carry on", "apply my edit", "run.edit.json", "the example Study", "as a CSV file", "where is the Statistics guide", "on another computer", "the take-away Dashboard" | 01 |
| P2 | "make X the Target", "offer the Predictors", "my hypothesis", "a Grouping column", "the run reads", "the Split", "X divided by Y", "a new column from two columns", a Run file section such as `objective` | 02 |
| P3 | "clean my Raw data", "leave out test rows", "-999 means unknown", "strip the $", "one column holds two values", "before the types are read" | 03 |
| P4 | a Proposal's id, such as `type:order_date`, "accept", "reject", "change the type", "accept_all", "the Run plan", "waits for your Decision" | 04 |
| P5 | "what does the Report say", "summarise it for my manager", a number from a Report (a median, a mean, "how much bigger", "as a percentage"), a Report's sentences, an Artifact id, "how long the run took", the Run summary | 05 |
| P6 | "Causal graph", "Node", "draw how X leads to Y", "the effects run's Report", "if the drawn graph is right" | 06 |
| P7 | a refusal, a Python error from a cell, "the cell stopped with", any other `Warning:` line in a cell's output | 07 |
| P8 | "fit only", "fewer models", "too slow", a number of trees, "the leaderboard", "fill the blanks", the Model library, a `Warning: suite...` line | 08 |
| P9 | "add a graph of", "plot X by Y", the Graph menu, "write an Analyst note", `notes.md` | 09 |
| P10 | "use the model on new data", "predict", `run.model`, a prediction file, a Model card | 10 |
| P11 | "what is in my data", "no Target yet", "a describe run", "compare with my last run", `compare_with` | 11 |

## Rules: when two lines seem to fit

- **R1** A refusal or a Python error pasted from a cell: 07, whatever it names.
- **R2** A change to the Raw data before prepare reads its types, or that no Proposal offers,
  such as rows to leave out: 03. Answering a Proposal prepare already made: 04.
- **R3** Writing a Cleaning script's code: 03. Only naming it in a Run file's
  `cleaning_scripts`: 02.
- **R4** A new column made from other columns (a ratio, a difference, a sum, a product): 02,
  in the prepare run's Run file.
- **R5** Drawing or saving a Causal graph: 06. Naming a saved graph in a Run file: 02.
- **R6** Explaining an effects run's Report: 06. Any other Report: 05.
- **R7** Starting or opening a run, or calling `run.go()`: 01. What `run.go()` stopped to ask:
  04.
- **R8** Two tasks in one request: name both files, and send each task in a new chat with its
  own file.
- **R10** Choosing or narrowing models, or a model's settings: 08. Writing any other Run file
  section: 02.
- **R11** Asking for a graph, or writing an Analyst note: 09. Explaining a graph already in the
  Report: 05.
- **R12** Using a model after the run, or a prediction file: 10.
- **R13** A run with no Target, or comparing two runs: 11.

## What to give Copilot

- **R9** Paste column names, Run file sections, Report sentences and refusal messages. For a
  column's type, paste its row of the Types form, the table prepare's Report shows (its
  Artifact `table:types-form`), never rows of your data. Its examples are up to five of the
  column's own values: leave out any that must not leave your computer.

## Always

- **A1** Copilot is told to write only Run file edits, Cleaning scripts and notebook cells
  that call the Toolbox's public names; never the Toolbox's own code.
- **A2** Copilot is told never to compute or invent a number, but to quote the Report's
  numbers and Artifact ids, or yours. Check each number it gives against the Report.

## Steps

1. **Find.** Goal: the file for your request. Action: find your words in the Index. Done when
   you have read it: if one row fits, go to step 3; if two fit, go to step 2; if none fits,
   go to step 5.
2. **Break the tie.** Goal: one file. Action: apply the Rules, R1 first. Done when one file
   is left, or two for two tasks (R8); go to step 3.
3. **Load.** Goal: the file in a new chat. Action: open a new Copilot chat and attach or paste
   the file as your first message. Done when Copilot has it; go to step 4.
4. **Ask.** Goal: your request answered. Action: send your request, with what R9 says to
   paste. Done when Copilot replies.
5. **No row fits.** Goal: a file chosen. Action: read The files, and pick the one whose task
   is yours; if none is, these files don't cover it. Done when you have picked; go to step 3.

## Output

When Copilot is asked which files to load, it replies with each file's full name, such as
`02-writing-a-run-file.md`, one per line, and nothing else; if no row fits, it names the file
from The files whose task is closest.

## Self-check

- **C1** Each file named is in The files, by its full name.
- **C2** One file per task; two only when the request holds two tasks (R8).
- **C3** A refusal or a Python error was sent to 07 (R1).
- **C4** Nothing pasted holds rows of data (R9).

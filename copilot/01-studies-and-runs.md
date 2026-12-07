# Copilot file 01: Studies and runs (EDA Helper 0.1.0)

**Follow the steps below in order, as written, and add nothing to them.** Find the request in
Patterns, copy the worked pattern it names, change only the names, then check the Self-check.

Objective: write the notebook cells that make or open a Study, start, open or carry on a run,
and write a Clean dataset out as a CSV file. Load this file alone, in a new chat.

## Terms

- **Toolbox**: the folder `eda_helper/`, imported as `import eda_helper as eh`.
- **Study**: the folder for one business problem, holding its data and every run.
- **Raw data**: the data as it left the database, in the Study's `raw/` folder.
- **Workflow**: an ordered list of steps to one end goal: `"prepare"`, `"explore"`,
  `"effects"`, `"periods"` or `"describe"`. A **run** is one run of a Workflow, in a folder
  of its own.
- **Run file**: `run.json` in a run's folder, which says what the run reads and does.
- **Workflow notebook**: the Jupyter notebook in a run's folder that the run is run from.
- **Dashboard**: a page, opened in a browser, that edits a Run file.
- **Proposal**: a change the Toolbox offers, with its evidence; a **Decision** answers it.
- **Clean dataset**: the typed data a prepare run writes.

## The twelve public names, with their arguments

- `eh.new_study(folder)`: makes a Study in a new or empty folder.
- `eh.open_study(folder)`: opens a Study made before.
- `eh.example_study(folder)`: makes a Study of made-up data to practise on.
- `study.new_run(workflow, name)`: starts a new run, with its Run file and Workflow notebook.
- `study.open_run(name)`: opens a run started before, and prints how far it got.
- `run.apply_edit(path)`: applies an edit the Dashboard saved, `run.edit.json`.
- `run.go()`: runs the Workflow until a Proposal needs a Decision or the run is done.
- `run.decide(proposal_id, answer, *, reason="")`: gives one Decision.
- `run.accept_all()`: accepts each open Proposal that carries no warning.
- `run.model(target, model, predictors="full")`: loads a model the run fitted (file
  `10-a-run-s-models-afterwards.md`).
- `eh.to_csv(clean_folder, csv_path)`: writes a Clean dataset out as one CSV file.
- `eh.guide()`: prints where the Statistics guide is.

## A Study's folder

- `raw/`: the Raw data, copied in by the person.
- `cleaning/`: Cleaning scripts, and the template, `cleaning_template.py`.
- `dashboard.html`: the Dashboard. `overview.html`: every run and what it read.
- `run-<workflow>-<name>-<n>/`: one run, such as `run-explore-first-look-1/`, holding
  `run.json`, its Workflow notebook `<run folder>.ipynb`, its take-away Dashboard
  `dashboard-<run folder>.html` (R11), and once done `report.html`.
- `clean-<name>-<n>/`: a Clean dataset, such as `clean-orders-1/` from `orders.zip`.

## Patterns: when the person says X, do Y

| ID | The person says | Do | Copy |
|---|---|---|---|
| P1 | "make a Study", "start working on my data" | `eh.new_study`, then a prepare run | W1 |
| P2 | "open my Study", "start an explore run" | `eh.open_study`, `study.new_run` | W2 |
| P3 | "carry on", "come back to my run" | `study.open_run`, `run.go()` | W3 |
| P4 | "apply my edit", "run.edit.json" | `run.apply_edit`, `run.go()` | W3 |
| P5 | "practise", "the example Study" | `eh.example_study` | W4 |
| P6 | "as a CSV file", "for a colleague" | `eh.to_csv` | W5 |
| P7 | "where is the Statistics guide" | `eh.guide()` | W5 |
| P8 | "what next?", "which Workflow?" | the order in R5 | R5 |
| P9 | "on another computer" | the take-away Dashboard | R11 |

## Rules

- **R1** The person's own notebook sits in the folder that holds `eda_helper/`, with each
  Study beside it. Its first cell starts `import eda_helper as eh`, before numpy or pandas.
  If Python says there is no module named `eda_helper`, move the notebook into that folder.
- **R2** Write each folder as a path from the notebook's folder, with forward slashes:
  `"q3-review"`, or `"studies/q3-review"` for a Study in a subfolder (R6).
- **R3** `workflow` is exactly `"prepare"`, `"explore"`, `"effects"`, `"periods"` or
  `"describe"`. `name` is the person's own: lowercase letters, digits and hyphens, ending in a letter, or in digits
  after letters (`"first-look"`, `"2025-review"`; `"review-2025"` is refused).
- **R4** `study.new_run` always starts a new run: a second `new_run("explore", "first-look")`
  makes `run-explore-first-look-2/`. To come back, `study.open_run("first-look")` opens the
  latest of that name. If runs of two Workflows share the name, or for an earlier run, give
  the folder's name: `study.open_run("run-explore-first-look-1")`.
- **R5** The order: a prepare run first, which reads the Raw data and writes a Clean dataset.
  An explore, effects or periods run then reads one, named in its Run file. What to write in
  a Run file: file `02-writing-a-run-file.md`.
- **R6** A Workflow notebook's first code cell finds the Toolbox two folders up with a
  `sys.path` line: leave it as written. With the Study in a subfolder, the notebook's step 2
  says which path the person writes there by hand.
- **R7** `run.go()` stops at `the run waits here for your Decision` (answering Proposals:
  file `04-answering-proposals.md`), `The run is done`, `The Run plan was rejected`, or a
  `Refused` message (file `07-fixing-a-refusal.md`).
- **R8** `run.apply_edit(path)`: the browser saves `run.edit.json` in its downloads folder,
  and the person moves it into the run's folder. `path` is from the notebook's folder: in the
  Workflow notebook `"run.edit.json"`; in their own notebook, through the run's folder.
- **R9** `eh.to_csv(clean_folder, csv_path)`: `clean_folder` is the Clean dataset's folder in
  the Study, as `run.go()` printed its name after `Wrote the Clean dataset`; `csv_path` is a
  file that doesn't exist yet.
- **R10** Ask for the names of folders, runs and Raw data files; never for rows of data.
- **R11** The take-away Dashboard is the run's own Dashboard, with its Run file and no data.
  To edit the run on a computer whose browser runs scripts, the person copies it there, saves
  `run.edit.json` from it, brings that back and applies it (W3).

## Always

- **A1** Write only notebook cells that call the twelve public names. Never write Toolbox
  code, never import pandas or numpy, and never read the Raw data: prepare reads it.
- **A2** Never compute or invent a number. Write only the names and values the person gave.

## Worked patterns

### W1: a new Study, then its prepare run

```python
import eda_helper as eh

study = eh.new_study("q3-review")
```

The person copies their Raw data files into `q3-review/raw/`, then runs:

```python
run = study.new_run("prepare", "shipments")
```

### W2: open a Study, start an explore run

```python
import eda_helper as eh

study = eh.open_study("q3-review")
run = study.new_run("explore", "by-depot")
```

### W3: come back to a run, apply an edit, carry it on

```python
import eda_helper as eh

study = eh.open_study("q3-review")
run = study.open_run("by-depot")
run.apply_edit("q3-review/run-explore-by-depot-1/run.edit.json")
run.go()
```

With no edit to apply, leave out the `run.apply_edit` line.

### W4: the example Study

```python
import eda_helper as eh

study = eh.example_study("practice")
run = study.new_run("prepare", "practice-orders")
```

### W5: a CSV file, and the Statistics guide

```python
import eda_helper as eh

eh.to_csv("q3-review/clean-shipments-2", "shipments-for-finance.csv")
eh.guide()
```

## Steps

1. **Find.** Goal: the pattern for each part of the request. Action: match each part to a
   Patterns row. Done when each part has a row; go to step 2.
2. **Copy.** Goal: the cells. Action: copy the worked pattern the row names, with the
   person's folder, Workflow and run names, in the order asked. Done when each part has its
   cell; go to step 3.
3. **Check.** Goal: cells that run. Action: check each Self-check line, and fix any that
   fails. Done when all hold; go to step 4.
4. **Reply.** Goal: the answer sent. Action: reply as Output says. Done when sent.

## Output

1. **Cells**: each cell in a ```python block of its own, in the order they run.
2. **Notes**: a few sentences, outside any fenced block: what each cell does, what the
   person does by hand, and the file to load next.

## Self-check

- **C1** Every Toolbox call is one of the twelve names, with the arguments listed above.
- **C2** The first cell starts `import eda_helper as eh`.
- **C3** Each `workflow` is one of the five; each run name is lowercase, with hyphens, and
  doesn't end in a hyphen and a number.
- **C4** Each folder is a path from the notebook's folder, with forward slashes.
- **C5** No number appears that the person didn't give.
- **C6** Every fenced block is a ```python block, and none holds a `sys.path` line.

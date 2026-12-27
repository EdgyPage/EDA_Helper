# Copilot file 01: Studies and runs (EDA Helper 0.5.0)

**Follow the steps in order, as written, and add nothing to them.**

Write notebook cells. Load this file alone in a new chat.

## Terms

- **Toolbox**: the folder `eda_helper/`, imported as `import eda_helper as eh`.
- **Study**: one business problem's folder: its data and every run.
- **Raw data**: the data as it left the database, in the Study's `raw/` folder.
- **Workflow**: ordered steps toward one goal (R3). Each **run** has its own folder.
- **Run file**: `run.json` in a run's folder, which says what the run reads and does.
- **Workflow notebook**: the Jupyter notebook that the run is run from.
- **Report**: a run's findings and evidence.
- **Topic**: the part of a Report answering one question with evidence.
- **Dashboard**: a page, opened in a browser, that edits a Run file.
- **Proposal**: a change the Toolbox offers, with its evidence; a **Decision** answers it.
- **Clean dataset**: the typed data a prepare run writes.

## Public names and their arguments

- `eh.new_study(folder)`: makes a Study in a new or empty folder.
- `eh.open_study(folder)`: opens an existing Study.
- `eh.example_study(folder)`: makes a practice Study with made-up data.
- `study.new_run(workflow, name)`: creates a run, Run file and Workflow notebook.
- `study.open_run(name)`: reopens a run; prints its progress and where it resumes.
- `run.apply_edit(path)`: applies the Dashboard edit `run.edit.json`.
- `run.go()`: runs until a Decision is needed or the run ends.
- `run.snapshot_report(name)`: saves the published Report, notes and evidence.
- `run.export_topics(destination)`: copies published Topics. Check the Run file's `report.export_topics` list of keys (e.g. `["eda"]`). Use `null` only for all. Open the returned `overview.html`. Review notes and evidence before sharing the whole folder.
- `run.copy_with_notes(destination)`: a copy; file 25.
- `run.rebuild_report()`: writes a separate Report from compatible saved results and current notes.
- `run.build_scripts(model)`: its scripts; file 25.
- `run.decide(proposal_id, answer, *, reason="")`: gives one Decision.
- `run.accept_all()`: accepts each open Proposal with no warning.
- `run.model(target, model, predictors="full")`: loads a model the run fitted (file `10-a-run-s-models-afterwards.md`).
- `eh.to_csv(clean_folder, csv_path)`: writes a Clean dataset as one CSV file.
- `eh.guide()`: prints where the Statistics guide is.

## A Study's folder

- `raw/`: the Raw data, copied in by the person.
- `cleaning/`: Cleaning scripts, and the template, `cleaning_template.py`.
- `dashboard.html`: the Dashboard. `overview.html`: every run and what it read.
- `run-<workflow>-<name>-<n>/`: one run, such as `run-explore-first-look-1/`, holding `run.json`, its Workflow notebook `<run folder>.ipynb`, its take-away Dashboard `dashboard-<run folder>.html` (R11) and Report `overview.html` (older runs: `report.html`).
- `clean-<name>-<n>/`: a Clean dataset, such as `clean-orders-1/` from `orders.zip`.

## Patterns: when the person says X, do Y

| ID | The person says | Do | Copy |
|---|---|---|---|
| P1 | "make a Study", "start working on my data" | `eh.new_study`, then a prepare run | W1 |
| P2 | "open my Study", "start an explore run" | `eh.open_study`, `study.new_run` | W2 |
| P3 | "carry on", "come back to my run", "I changed `suite`" | `study.open_run`, `run.go()` | W3 |
| P4 | "apply my edit", "run.edit.json" | `run.apply_edit`, `run.go()` | W3 |
| P5 | "practise", "the example Study" | `eh.example_study` | W4 |
| P6 | "as a CSV file", "for a colleague" | `eh.to_csv` | R9 |
| P7 | "where is the Statistics guide" | `eh.guide()` | W4 |
| P8 | "what next?", "which Workflow?" | the order in R5 | R5 |
| P9 | "on another computer" | the take-away Dashboard | R11 |
| P10 | "keep this Report" | snapshot the published Report | W3 |
| P11 | "rebuild this Report" | rebuild only on request, including older report.html | W3 |
| P12 | "share Topics" | export selected Topics | W3 |

## Rules

- **R1** Keep the person's notebook beside `eda_helper/` and the Studies. Start with
  `import eda_helper as eh` before numpy or pandas. If Python cannot find `eda_helper`, move the notebook there.
- **R2** Use forward slashes from the notebook's folder, as in `"q3-review"` or `"studies/q3-review"` (R6).
- **R3** `workflow` is exactly `"prepare"`, `"explore"`, `"effects"`, `"periods"`,
  `"describe"`, `"experiment"` or `"forecast"`. `name` is the person's own: lowercase
  letters, digits and hyphens, ending in a letter, or in digits after letters (`"first-look"`, `"2025-review"`; `"review-2025"` is refused).
- **R4** Repeating `study.new_run("explore", "first-look")` makes `run-explore-first-look-2/`.
  `study.open_run("first-look")` opens the latest. For an earlier run or a name shared across Workflows, use `study.open_run("run-explore-first-look-1")`.
- **R5** The order: a prepare run first, which reads the Raw data and writes a Clean dataset.
  An explore, effects or periods run then reads one, named in its Run file. Writing a Run
  file: `02-writing-a-run-file.md`; its models and search: `08-choosing-models.md`.
- **R6** A Workflow notebook's first code cell finds the Toolbox two folders up with a
  `sys.path` line: leave it as written. With the Study in a subfolder, the notebook's step 2
  says which path the person writes there by hand.
- **R7** `run.go()` stops at `the run waits here for your Decision` (answering Proposals:
  file `04-answering-proposals.md`), `The run is done`, `The Run plan was rejected`, or a
  `Refused` message (file `07-fixing-a-refusal.md`).
- **R8** Move the downloaded `run.edit.json` into the run's folder. For `run.apply_edit(path)`,
  use `"run.edit.json"` in the Workflow notebook. Include the path to the run's folder in the person's notebook.
- **R9** For `eh.to_csv`, also load `21-a-clean-dataset-as-a-csv-file.md`.
- **R10** Ask for the names of folders, runs and Raw data files; never for rows of data.
- **R11** Copy the take-away Dashboard (Run file, no data) to a computer whose browser
  runs scripts. Edit there, save `run.edit.json`, bring it back and apply it (W3).
- **R12** After a change to a finished explore run's models or search, `run.go()` makes the
  Run plan again, then goes on from the models step, keeping finished steps before it. If that
  plan changes a Proposal you decided on, it waits for a Decision again.

## Always

- **A1** Use only the listed public names for Toolbox calls. Never write Toolbox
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

Keep `run.apply_edit` only for pending edits, including a P12 selection.
For P10/P11/P12 replace `run.go()` as below. Open the printed path in a browser.

- P10 uses `print(run.snapshot_report("baseline"))` with the person's new name.
- P11 uses `print(run.rebuild_report())`.
- P12 uses `print(run.export_topics("team"))` with a new folder.

### W4: the example Study

```python
import eda_helper as eh

study = eh.example_study("practice")
run = study.new_run("prepare", "practice-orders")
```

## Steps

1. **Find the patterns.** Match each request to a row. Once all match, go to 2.
2. **Write the cells.** Copy each pattern in order using the person's names. When each
   request has a cell, go to 3.
3. **Check the cells.** Fix any failed Self-check. When all pass, go to 4.
4. **Reply.** Follow Output.

## Output

1. **Cells**: each cell in a ```python block of its own, in the order they run.
2. **Notes**: a few sentences, outside any fenced block: what each cell does, what the
   person does by hand, and the file to load next.

## Self-check

- **C1** Every Toolbox call uses a public name and its arguments as listed above.
- **C2** The first cell starts `import eda_helper as eh`.
- **C3** Each `workflow` and run name follows R3.
- **C4** Each folder is a path from the notebook's folder, with forward slashes.
- **C5** No number the person didn't give.
- **C6** Every fenced block is a ```python block, and none holds a `sys.path` line.

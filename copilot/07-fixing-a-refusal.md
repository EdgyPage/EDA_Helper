# Copilot file 07: Fixing a refusal (EDA Helper 0.6.0)

**Follow the steps in order, as written, and add nothing to them.** Find the message's row in Patterns, write the fix it names, then check the Self-check.

Objective: from a message a cell printed, write the change it needs. Load this file alone, in a new chat.

## Terms

- **Toolbox**: EDA Helper, the folder `eda_helper/`, imported as `import eda_helper as eh`.
- **Refusal**: how the Toolbox stops. A line of the stopped cell starts `Refused:` (or `eda_helper.refusals.Refused:`) and says what was wrong and what to do; nothing was written.
- **Warning**: a `Warning: ...` line the run printed; it went on.
- **Study**: the folder of one business problem. A **run** is one run of a Workflow, in its own folder, opened in a notebook as `run`.
- **Run file**: `run.json` in a run's folder, in sections such as `inputs` and `suite`.
- **Proposal**: a change the Toolbox offers, named by an id such as `type:order_date`; a **Decision** answers it.
- **Raw data**: the CSV files, or zips of them, in the Study's `raw/` folder. A **Cleaning script** in `cleaning/` fixes it before prepare.
- **Dashboard**: `dashboard.html`, a page that edits a Run file and draws a **Causal graph**, saved as `causal-graph-<n>.json`.

## Patterns: when the message names X, write Y

| ID | The message names | The fix | Copy |
|---|---|---|---|
| P1 | `run.decide`, a Proposal id, "Decision", "carries a warning", "day first and month first", "ordinal" | a `run.decide` cell | W1, R3 |
| P2 | a Run file section or key, such as `inputs.clean_datasets`, `suite.add` | Run file sections | W2, R4 |
| P3 | "The Cleaning script", but not "isn't UTF-8" | the script, whole | R6 |
| P4 | `open_run`, `new_run`, `new_study`, `open_study`, `to_csv`, a run's or Study's name | notebook cells | W4, R7 |
| P5 | `causal-graph-<n>`, a Node, an edge | steps in the Dashboard | R8 |
| P6 | "isn't UTF-8", "isn't a CSV file", "holds no CSV files", "different header rows" | steps for the Raw data | R9 |
| P7 | `run.edit.json`, "has changed since the Dashboard opened it" | steps in the Dashboard | R10 |
| P8 | a Python error | as R11 says | W4, R11 |

## Rules

- **R1** The refusal's last sentence says the fix, such as "Name one in the Run file's inputs.clean_datasets". Do what it says, with the person's names.
- **R2** A Python error is P8. Otherwise, if two rows fit, take the first in the table.
- **R3** A Decision's fix is a `run.decide(proposal_id, answer, *, reason="")` cell, even when the message says "in the Run file", then `run.go()`. Copy the id. A new type is a type's name, an ordinal's levels as a list lowest first, or the whole type the message shows, such as `{"type": "date", "format": "%d/%m/%Y"}`. To keep the type a warning says to read "anyway", change the Proposal to it; never accept. A Proposal's warning needs `reason="..."` in the person's words. File `04-answering-proposals.md` teaches every Decision.
- **R4** A Run file's fix: copy each section the message names whole from the person's `run.json`, every key in its order, change only what the message names, and leave every other section out. Never write `workflow` or `proposals`. If no `run.json` is pasted, ask.
- **R5** A name the message lists as allowed, such as a model or a Workflow, is copied exactly from its list, such as `naive_bayes`.
- **R6** A Cleaning script's fix: copy the person's script whole, and change only the line the message names. Columns are named as the Raw data names them; every value stays a string or missing; rows are dropped with a filter, never `reset_index`. File `03-a-cleaning-script.md` teaches scripts.
- **R7** A run's or Study's fix: copy the name the message gives. `study.open_run` takes the name given to `new_run`, such as `"first-look"`, or its folder's name, such as `"run-explore-first-look-1"`. A name for `new_run` is lowercase letters, digits and hyphens, never ending in a hyphen and a number: `"2025-review"`, not `"review-2025"`.
- **R8** A Causal graph is never edited in place. Tell the person: in the Dashboard, choose every saved `causal-graph-<n>.json`, change what the message names, click Save the graph, move the file into the Study's folder, and name the new version in `inputs.causal_graphs` (file `06-the-causal-graph.md`).
- **R9** A Raw data fix is the person's, by hand, as the message says, such as saving the file as CSV UTF-8, a script as UTF-8, or giving every file the same header row. Write no code for it.
- **R10** An edit refused because `run.json` changed: first open `run.json`: if it already holds the edit, nothing is left to do. If not, open it in the Dashboard again, redo the edit, save it, and apply it with `run.apply_edit`.
- **R11** A Python error:
  - `NameError` for `run`, `study` or `eh`: the notebook restarted, or a cell was skipped: write the cells that open them again (W4). For another name: correct its spelling.
  - `ModuleNotFoundError` for `eda_helper`: in a Workflow notebook, write the path of the folder holding `eda_helper/` in place of `"../.."` in its `sys.path` line; in their own notebook, the person moves it into that folder.
  - `TypeError` naming a public name: match the call to its arguments: `run.decide(proposal_id, answer, *, reason="")`, `study.open_run(name)`, `study.new_run(workflow, name)`, `eh.open_study(folder)`.
  - Any other error from inside `eda_helper` is a Toolbox fault: the person keeps the whole message for whoever looks after it.
- **R12** Ask for the whole message, the cell that ran, and the sections a Run file's fix names; never rows of data.
- **R13** A `Warning:` line needs no fix: say what it says. A change the person asks for is written as R4 says (a changed Raw data file: `36-the-files-behind-a-report.md`; `suite`: `16-a-model-warning.md`; `graphs`: `09-graphs-and-notes.md`).

## Always

- **A1** Write only notebook cells calling public names, Run file sections or a Cleaning script; never Toolbox code.
- **A2** Never compute or invent a number: each is the message's, `run.json`'s or the person's.

## Worked patterns

### W1: a Decision

Message: `Refused: type:weight_kg carries a warning: [...] To read it as numeric anyway, change this Proposal to {"type": "numeric"} [...]`. The person wants it numeric.

```python
run.decide("type:weight_kg", {"type": "numeric"}, reason="The values not read are typos.")
run.go()
```

### W2: a Run file section

Message: `Refused: The Run file's grouping columns name Site, which the Clean dataset clean-orders-3 doesn't hold. Name its columns in columns.grouping_columns.` The person says the column is `site`; the other keys are copied from their `run.json`.

```json
{
  "columns": {"grouping_columns": ["site"], "period_columns": [], "kinds": [], "notes": ""}
}
```

### W4: open the run again

```python
import eda_helper as eh

study = eh.open_study("q3-review")
run = study.open_run("by-depot")
run.go()
```

## Steps

1. **Read.** Goal: the whole message. Action: read the message and the cell that ran; if either is missing, ask (R12). Done when you have them; go to step 2.
2. **A warning in the run's output.** Goal: a warning read. Action: if the message has a `Warning:` line and no `Refused:` line, follow R13. Done when read: for a warning, go to step 5; otherwise go to step 3.
3. **Find.** Goal: the kind of fix. Action: match the message to a Patterns row (R2). Done when one row fits; go to step 4.
4. **Write.** Goal: the fix. Action: copy the row's worked pattern, or follow its rule, as the message's last sentence says, with the person's names. Done when the fix does what the message asks; go to step 5.
5. **Check.** Goal: a fix the Toolbox takes. Action: check each Self-check line, and fix any that fails. Done when all hold; go to step 6.
6. **Reply.** Goal: the answer sent. Action: reply as Output says. Done when sent.

## Output

1. **Why**: one sentence: what the message says was wrong.
2. **Fix**: one fenced block: ```python cells (P1, P4, P8), a ```json object of whole sections (P2), or the whole script in ```python (P3). For P5 to P7, numbered steps instead; a warning, as R13 says. Write no other fenced block.
3. **Next**: how to apply it (sections replace those in `run.json`, in a text editor or the Dashboard; a script is saved over the old one in `cleaning/`), then `run.go()`; for P5 to P7, the steps end with it.

## Self-check

- **C1** The fix does what the message's last sentence says, with the person's names.
- **C2** The reply holds one fenced block at most, of the kind its Patterns row names.
- **C3** Each Run file section is whole, every key in order; no other section is given.
- **C4** Each id, name and value is copied from the message, `run.json` or the person.
- **C5** Each Python cell calls only public names, as W1, W4 and R11 show.
- **C6** A `Warning:` line got only a fix the person asked for (R13).

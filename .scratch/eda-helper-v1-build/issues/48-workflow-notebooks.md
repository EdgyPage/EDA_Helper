# The Workflow notebooks

Type: task
Status: resolved
Blocked by: 09, 37, 40, 41

Gap G1 (shipped `.ipynb` files or notebooks written by `new_run`) must be answered first; ticket
01 registered its file or files.

## What to build

One Workflow notebook per Workflow, whose code cells are exactly the public calls: the first cell
runs `apply_edit(path)` when there is a Dashboard edit and prints how far the run got; then
`go()`, `decide(...)` or `accept_all()`, and for prepare the route to `to_csv()` that gap G3
decides. Text cells are written to `docs/agents/instruction-rules.md`: steps with a goal, an
action and a transition, explicit if/then rules ("If `go()` stops at a Decision, …"), the
glossary's words defined where first used, and a final self-check. Code a user copies names only
public names imported from `eda_helper`.

## Files

- `eda_helper/notebooks.py` (G1: the code that writes each run's notebook)
- `eda_helper/study.py`: only the call in `new_run` that writes the run's notebook (see
  ticket 32's "Order with ticket 48")
- `tests/toolbox/test_workflow_notebooks.py`

## Implements

v1-16 Q101 (each Workflow notebook's cells are exactly these calls); v1-19 Q58 (the first cell
runs `apply_edit`); v1-14 Q97 (the first cell prints how far it got); the v1 map's "One Run file
per run, two ways to edit it"; the standards' instruction rules and type-hint rules for code a
user copies.

## Done when

- Tests hold: each notebook's code cells call only public names; each runs end to end on
  `example_study()`'s data with `accept_all` (prepare, then explore), in a fresh kernel-free run of
  its cells; the text cells keep the instruction rules' shape (a self-check closes each).
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The notebooks are what a user
  sees: the beginner reader reads them.

## Answer

Done, 2026-12-04, with `tdd`: `tests/toolbox/test_workflow_notebooks.py` (34 tests) was
written first, then `eda_helper/notebooks.py` and `new_run`'s call made it pass. periods'
steps (42) landed during this ticket (`95910ab`); its notebook is drawn from `workflows.py`'s
periods table like the others.

- **`notebooks.notebook_text(workflow, run_folder_name, study_name)`** returns the `.ipynb`
  text (nbformat 4.4, the standard library's `json`, no outputs, written from
  `workflows.WORKFLOWS`). The stub's second argument is now the run's folder's name, and a
  third, the Study's folder name, was added: only `study.py` calls it.
- **`new_run`** writes `<run folder>/<run folder>.ipynb`, such as
  `run-explore-first-look-1/run-explore-first-look-1.ipynb`, and its docstring and printed
  line now say where the notebook is (32's note).
- **The cells.** Text: the words it uses (each glossary word the notebook uses, defined
  before first use, a test holding it against `CONTEXT.md`); the Workflow's steps as
  `run.go()` prints them, ◆ on each Decision, and its end goal; what the run writes (the
  output contract); then steps 1 to 6 (7 for prepare), each with Goal, Action, Done when and
  if/then rules; a self-check closes it. Code, five cells for prepare, four for the others:
  1. step 2: `import sys; sys.path.insert(0, "../..")`, `import eda_helper as eh`,
     `study = eh.open_study("../../<study>")`, `run = study.open_run("<run folder>")` (which
     prints how far it got), and `# run.apply_edit("run.edit.json")`, written commented out:
     the person deletes the `# ` when they have moved a Dashboard edit into the run's folder,
     and puts it back once `Applied.` prints (re-applying is refused by the base hash);
  2. `run.go()`; 3. `run.accept_all()`; 4. `run.decide("<proposal id>", "<answer>",
     reason="<why, in your own words>")`, with three examples in its text;
  5. prepare only (G3): `eh.to_csv("../<clean dataset>", "<clean dataset>.csv")`.
- **Tests:** valid notebook JSON; `new_run` writes it and says where; every call in every code
  cell is a public name with arguments its signature takes, checked by ticket 49's own
  `copilot_eval` functions, the `sys.path` line the one exception and only in the first
  cell; the first cell, run in the run's folder, opens the run and prints its progress for
  all four Workflows, and the overview still names the Study; the instruction rules' shape;
  each glossary word defined at first use; no banned wording (`is_effects` for effects) and
  no local path; and, on `example_study()`, the prepare notebook (with a Dashboard edit
  applied from its first cell, `accept_all`, and `decide` for the warned day-first date)
  then the explore notebook run to their Reports, prepare's CSV written, every printed
  phrase the text quotes seen printed. The offline policy refuses `exec`, so the cells'
  statements are read with `ast` and each call made directly through
  `copilot_eval.PUBLIC_CALLS`, arguments by `ast.literal_eval`, placeholders filled in as the
  person would. explore's Report is stubbed there (45 in flight), and bootstraps draw 20
  resamples. The walk takes about 30 s.

### Readings this ticket took (confirm or correct)

- **The `sys.path` line (for the user).** Jupyter runs a notebook in its own folder, the
  run's, two below the folder holding `eda_helper/` in the README's layout (Study beside the
  Toolbox), so `import eda_helper` fails there without it. SQL-Composer's notebooks carry the
  same kind of line. It is the notebooks' only code beyond the eleven public names, and the
  text's if/then says what to write when the Toolbox sits elsewhere. The other way: drop
  the line, and the README (52) tells the person to put `eda_helper/` where every folder's
  Python finds it.
- **The Study by its name, `"../../<study>"`, not `".."`.** `open_study` keeps the folder as
  given, and the overview's title and refusals print `folder.name`, which is `..` for `".."`.
  The Study can be moved but not renamed without editing the first cell.
- **`apply_edit` commented out**, not behind an `if`, which would need a call beyond the
  public names; and the Dashboard's edit is moved into the run's folder, so the path is
  `run.edit.json`.
- **The notebook's file name** is the run's folder's, so Jupyter's tabs tell runs apart.
- **What the run waits on** (07's and 32's note): `open_run` prints the step `go()` carries
  on at; step 3's `run.go()` reprints the open Proposals without running anything again.

## Comments

- **Files beyond `## Files`:** `tests/toolbox/test_study.py` (32's, resolved), one assertion:
  a new run's folder now holds its notebook beside `run.json`.

**Code review** (2026-12-04, `code-review` with the change uncommitted against `eb3e4be`;
`review-standards` and `review-spec` on Sonnet).

Standards, fixed: "suggests" (the glossary avoids "suggestion") is now "offers"; the
Workflow's step list and the notebook's steps both numbered as "step" is now the list
`run.go()` prints (`Step 3 of 7: ...`), with a sentence telling them apart; `_cells_of`
built the Workflow text and self-check twice, now once; the test's notebook read three
times is `written_notebook`; the test's `REASON` beside `notebooks.REASON` is
`GIVEN_REASON`; two test docstrings named the wrong step numbers.
Standards, answered: the step numbers written in each step's text (a reorder edits several
strings): the steps are fixed by Q101, and the tests hold the numbering and the
"go to step" targets' headings; `dict[str, object]` for parsed notebook JSON in the test:
the hint rules allow no `Any`.

Spec, fixed: the docstring's "so the Study can be moved" now says "though not renamed".
Spec, answered: `apply_edit` commented out, the `sys.path` line, the cells run through
`ast` rather than `exec`, explore's stub Report: see the readings above; effects' and
periods' notebooks are held by every test but the walk to the Report, which the ticket
asks of prepare and explore; `QUOTED_PRINTS` and the placeholders are constants because
the text quotes them and the tests hold the text to what the Toolbox prints, not test hooks;
`run.edit.json` is the Dashboard's own name (`dashboard.html`'s help text).

**Beginner reader** (2026-12-04, Opus, on the four notebooks' text). Thirteen stops, three
literal-reading gaps, four overclaims; done:
- effects' step 1 now says how to draw a graph: Nodes left to right, datasets attached, and
  move `causal-graph-<n>.json` from downloads into the Study's folder;
- periods' After-it no longer reuses `columns.period_columns` for the Period column;
- the reject example skipped step 2: now step 1, step 2, then step 3;
- effects' Target is "a column of the last Node, the one each Causal graph ends at";
- step 1 says to leave every other key of `run.json` as it is;
- the Cleaning script's definition names `cleaning_template.py` and its steps;
- the first cell's comment says the Study is opened by its name from two folders up;
- "your own notebook" is now "the notebook you made the Study in", the example name
  `first-explore`;
- Grouping column defined after Segment, as "each value makes one Segment";
- each Workflow's example question now fits its Targets, and periods says its Periods are
  tested on each Target;
- "written as the Proposal's change is" now "in the same shape as the change step 3 printed
  after `proposes`"; the reject reason reworded;
- the effects After-it says the search's graph is a Proposal, and how to use it;
- step 2's branch for `run.edit.json changes nothing in the Run file`; periods' self-check
  checks the Derived set;
- overclaims: a Lead "may not measure"; "until a Decision accepts or changes a Proposal".
Left: "without looking at any Target" in prepare's step title, effects' "how it affects the
Target in total" without "if the drawn graph is right", and "Check each graph against the
data" (titles are `workflows.py`'s; see below).

**For other tickets:**
- **09 (workflows):** effects' step titles "Fit one model per Node for how it affects the
  Target in total" and "Check each graph against the data" read as causal and confirming
  claims in the notebook, outside "If the drawn graph is right"; prepare's "without
  looking at any Target" puzzles a reader whose prepare Run file names none.
- **32 (the Study):** `open_study` could resolve its folder, so `open_study("..")` names
  the Study in the overview and refusals; the notebook could then open `".."` and the Study
  be renamed.
- **45 (explore's Report):** once `explore_report` lands, drop `explore_with_a_stub_report`'s
  stub Report in `tests/toolbox/test_workflow_notebooks.py` (keep the fewer resamples).
- **49 (Copilot evaluation):** the notebooks' first cell holds `import sys` and
  `sys.path.insert(0, "../..")`, which `notebook_code_problems` refuses; a task asking
  Copilot for a whole notebook must expect it or leave the first cell out.
- **52 (README tutorial):** say the Study sits beside `eda_helper/` (or the notebook's
  `sys.path` line names where it is), and walk the Workflow notebook's steps, moving
  `run.edit.json` from downloads into the run's folder.

- **From build 45 (explore Report, `fc08295`):**
  once `explore_report` lands, drop `explore_with_a_stub_report`'s
  stub Report in `tests/toolbox/test_workflow_notebooks.py` (keep the fewer resamples).

- **From build 52 (README tutorial, `fb9e992`):**
  the step 2 cell's comment "The Study is then opened by its
  name, from that folder." reads as if `sys.path.insert` changes the folder; the README quotes
  the cell as it is and explains it.

- **Done in the fix wave (`8e0054e`):** the notebook's step 2 comment no longer reads as if `sys.path.insert` changes the folder (the README's two copies too); the stub Report in its test dropped.

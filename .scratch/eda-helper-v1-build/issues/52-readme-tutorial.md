# The README tutorial

Type: task
Status: resolved
Blocked by: 22, 44, 45, 48

## What to build

The README `main` ships, written into the template ticket v1-05 set up for the export: a tutorial
over `eh.example_study()` that walks the Raw data, prepare (its Proposals, `accept_all`, a
Decision changed by hand, the export), explore (the Run plan, `go()`, the Report), and where the
Dashboard and the Statistics guide (`eh.guide()`) fit. Written to
`docs/agents/instruction-rules.md`: steps with a goal, an action and a transition, explicit
if/then rules, an output contract for each step, more than one example, the glossary's words
defined where first used, and a final self-check. Its code names only public names. What `main`
ships besides is named once: the Toolbox folder, the Statistics guide, the Copilot files,
`CHANGES.md`, the license (MIT No Attribution) and `requirements.txt`.

## Files

- the README template file ticket v1-05 names
- `tests/repo/test_readme.py`

## Implements

v1-30 Q124 (a tutorial over a synthetic Study the Toolbox generates, walking Raw data, prepare,
explore and the Report; instruction rules; the beginner reader reads it); v1-05 and its Q41
comment (README from a template; MIT No Attribution); the v1 map's ported rules.

## Done when

- A test runs the README's code blocks in order, on a temporary folder, and they finish; another
  holds that they call only public names.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The README is what a user sees:
  the beginner reader reads it (v1-30 Q124).

## Answer

Done, 2026-12-04, with `tdd`: `tests/repo/test_readme.py` (14 tests) was written first and
went red on the old template (its blocks were indented, its steps had no output contract),
then `docs/main-readme.md` was rewritten as the tutorial until it passed.

- **The README** (`docs/main-readme.md`, `<!-- VERSION -->` kept once): what the download
  holds, named in one list (the Toolbox, the Statistics guide, the Copilot files,
  `CHANGES.md`, `LICENSE` (MIT No Attribution), `requirements.txt`); setting up (paste the
  folder, a `first-steps.ipynb` beside it, the library check); how the folders sit (01 R1's
  layout: the person's notebook in the folder that holds `eda_helper/`, each Study beside it,
  drawn as a tree); then 23 steps, each with Goal, Action, You get, Done when and its next
  step, and if/then lines: `eh.example_study("practice")`; prepare (`new_run`, the Split
  written into `run.json`, the Workflow notebook's step 2 cell as written, `go`,
  `accept_all`, `decide` for the warned day-first `billing_date` with two more examples, `go`
  at each stop, `eh.to_csv`, reading the Report and the Data packet); explore (the Dashboard's
  fields by their labels, saving `run.edit.json` and moving it from downloads into the run's
  folder (48's hand-on), the step 2 cell with `apply_edit` uncommented, the Run plan, the
  pruning, the Report, the Leads, the Proposals left open); `eh.guide()`; `eh.new_study`;
  periods and effects in brief; and a closing self-check. Each glossary word is bolded and
  defined where first used, and the words the glossary avoids are kept out.
- **The walk.** The test follows every block in order in a temporary folder: Python blocks
  are read with `ast` and each call made through `copilot_eval.PUBLIC_CALLS` (the offline
  policy refuses `exec`), in the folder Jupyter would run that notebook in; JSON blocks are
  written into `run.json` as a text editor would, or saved as the Dashboard's `run.edit.json`
  when the next block applies an edit; a block marked "run again at each stop" runs with
  `accept_all` between stops until the run is done. Bootstraps draw 20 resamples. The walk
  takes about 2.5 minutes.
- **The other tests:** every phrase the README quotes was printed; each Report has the
  headings the README names; the Proposals left open are the three model Proposals it names,
  prepare is fully decided and the Confirmation part was opened once; the pruning and the
  `harbour` Lead it describes are the ones made; every file name is one the walk or the
  download holds (periods' and effects' names, not walked, listed apart); every call, in a
  block or inline, names only public names with arguments their signatures take; each
  Workflow notebook block is one of its notebook's cells; every Run file key is one
  `run_file.SECTION_KEYS` holds; the instruction rules' shape; each glossary word defined at
  first use; no banned wording and no local path; what `main` ships named in one list.

### Readings this ticket took (confirm or correct)

- **The seed.** Step 6 writes `"seed": 2024` into the Split, so every number the README
  names (15 Proposals, 14 accepted in bulk, the pruning, the Leads) is the same on every
  computer.
- **The `sys.path` line.** The README teaches the Workflow notebook's first cell as 48 wrote
  it, `sys.path.insert(0, "../..")`, and explains it: Jupyter runs the cell in the run's
  folder, two below the folder that holds `eda_helper/`. **If the user drops that line, the
  README changes:** steps 7 and 16 and the layout section would instead tell the person to put
  `eda_helper/` where every folder's Python finds it, and the test's `PATH_LINES` goes.
- **The model Proposals are left open** (step 21), since answering one opens the Confirmation
  part a second time (see "For the user").

## Comments

- **From build 48 (notebooks, `9235781`):**
  say the Study sits beside `eda_helper/` (or the notebook's
  `sys.path` line names where it is), and walk the Workflow notebook's steps, moving
  `run.edit.json` from downloads into the run's folder.

- **From build 50 (Copilot files 00-03, `2c7ba9f`):**
  01 R1 teaches that the person's notebook sits in the folder that
  holds `eda_helper/`, with each Study beside it; teach the same layout.


- **New file outside Files:** `.scratch/eda-helper-v1-build/reports/52-beginner-reader.md`,
  the report the Definition of done links.

**Code review** (2026-12-04, the change uncommitted against `4004b6d`; `review-standards` and
`review-spec` on Sonnet).

Standards, fixed: the words the glossary avoids ("a first analysis", "workspace", "cleaning"
for Preparation) are gone; the test's stop limit is `MOST_STOPS`; the edit check is
`edit_is_applied_next`; the one `path_named` finds a file in the work folder; `code_checked`
is `problems_in_code`; the notebook-cell test names its edited first cell.
Standards, answered: `work` passed beside `Notebook` (kept apart: the work folder is the
walk's, a notebook's folder is its own); the README's quoted prints, headings and ids
mirrored as test constants (that is the check: the test holds the README to what the Toolbox
prints, so a change to either fails it); `test_the_tutorial_s_...` is how the repo's tests
write a possessive.

Spec: met. Answered: periods and effects in brief are not walked (their file names are listed
apart, their Run file keys checked); the README's length follows the instruction rules' parts
for each of its 23 steps; pinning the pruning and the Lead is what "every call and file name
must match" asks, and the seed keeps them fixed; the `sys.path` line is the brief's and its
notebook's.

**Beginner reader** (Opus): `.scratch/eda-helper-v1-build/reports/52-beginner-reader.md`.
Its two stuck points, the Dashboard's fields and step 21 opening the Confirmation part again,
are fixed; so are the three numberings, the placeholders a literal reader would get wrong, the
`harbour` overclaim and `open_run("orders")`. The rest are answered there.

**For other tickets**

- **41 (explore steps):** the models step's Proposals (`model:<target>:<row>`) wait for no
  Decision, so they are still open when the run is done, and answering one runs steps 6 to 8
  again and opens the Confirmation part a second time (the runner warns). `model_proposals_of`
  also ignores `suite.add`, so a model named there is still proposed. Make the models step a
  ◆ step, or skip a model `suite.add` names; the README's step 21 then changes.
- **45 (explore's Report):** after a second opening each Primary claim still reads "On the
  Confirmation part, opened once"; the Summary's "13 answer the Objective (the declared
  hypotheses ...)" with one hypothesis calls Confirmation scores answers; a site claim leans
  on Welch's ANOVA (p = 7.3e-22) where Kruskal-Wallis gives p = 0.17.
- **48 (Workflow notebooks):** the step 2 cell's comment "The Study is then opened by its
  name, from that folder." reads as if `sys.path.insert` changes the folder; the README quotes
  the cell as it is and explains it.

**For the user**

- **The models step leaves Proposals open after the run is done** (41 above). The tutorial
  tells the person to leave them open; should step 6 wait for a Decision instead?
- **The `sys.path` line:** keep it (the README teaches it), or drop it and have the README
  say where to put `eda_helper/` (see Readings).

- **From end to end and memory:**
  its effects paragraph walks staffing → orders on the example. The estimate
  rests on some site's staff (the warning now says so). Its periods paragraph promises a
  Derived set the example never offers.

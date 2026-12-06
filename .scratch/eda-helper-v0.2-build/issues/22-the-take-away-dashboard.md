# The take-away Dashboard

Type: task
Status: resolved
Blocked by: 11, 14, G10

## What to build

D42 and D18 Q12: the run's Dashboard with its inputs inside, to carry to a computer whose
browser runs scripts (the user: assume the browser can't run scripts in place).

- **Its form** (D42 Q23): one self-contained `dashboard-<run>.html` in the run folder, the
  run's inputs embedded as JSON; the pickers stay for anything not embedded. Written by
  `new_run`, `apply_edit` and `go()` each time it stops at a Decision or finishes, replacing the
  last one (D18 Q12), so it always matches the Run file. No new public name.
- **What it carries** (D42 Q24): the Run file; column names and confirmed types; the Run plan's
  counts; each Proposal's sentence and numbers; the Causal graphs; the Data packet tables the
  Dashboard reads, leaving out any table that holds row values. Never a data row, the Types
  form's example values, or a level name not already in the Run file.
- **Coming back** (D42 Q25): the page saves one `run.edit.json` holding every edit, the Causal
  graphs included; `run.apply_edit(path)` prints what will change section by section, refuses
  an edit made from a Run file whose hash has since changed (naming the run and saying to make
  a new one), and writes each Causal graph as the Study's next version.

## Files

- `eda_helper/dashboard.py`, `eda_helper/dashboard.html` (regenerated)
- `eda_helper/run.py`, `eda_helper/study.py`, `eda_helper/run_file.py` (the edit holding
  Causal graphs)
- `tests/toolbox/test_dashboard.py`, `test_run.py`, `test_study.py`, `test_run_file.py`

## Implements

D42 Q23, Q24, Q25 and its Comments; D18 Q12.

## Done when

- A test builds the page from the example Study and refuses one that holds any Raw value not in
  its Run file (D42 Q24).
- An edit made in the page, Causal graph included, applies; one made from a changed Run file is
  refused with the run's name.
- The page passes the page checks and loads nothing from outside its file.
- `apply_edit`'s printout, the refusal and the page's words: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

**From 11** (2026-12-05): a digits-only key (a column named `2024` in `columns.fills`, a model
named by digits in `suite.settings`) is moved first by JavaScript's object key order, so the
Dashboard's hash of such a Run file differs from the Toolbox's and its edit is refused as
changed. Keep the keys' order in the Dashboard's script (pairs, or a `Map`), with a test that
a Run file holding such a key hashes the same in both.

**Tests phase** (2026-12-05): through `Study.new_run`, `Run.go`, `Run.apply_edit` and `run_file.read_edit`, reading the one `dashboard-*.html` in a run folder and its `<script type="application/json" id="run-inputs">` (`run_file`, plus the columns, types, Causal graphs and `table:run-plan` counts anywhere in it): `test_dashboard.py`'s take-away section (the example Study's prepare run at new_run, first stop and end, and an explore run at its Run plan, held to no Raw value outside the Run file and the Toolbox's own page; the page checks; `NODE_DIGITS_KEY_HASH`, which passes in Python already: confirm the fixed script prints it in Node), `test_run.py`'s take-away section (go, apply_edit, an edit's `causal_graphs` written as next versions, a refused graph writing nothing, the changed-base refusal naming the run), `test_study.py`'s new_run test and `test_run_file.py`'s two `causal_graphs` tests.

**Implement phase** (2026-12-05): `run.write_take_away` writes `dashboard-<run>.html` (the Toolbox's committed `dashboard.html` with a `run-inputs` JSON script inserted before its own script: the Run file key for key, each Clean dataset's column names and types, the Study's Causal graphs by version, and `table:run-plan`'s CSV text) from `new_run`, `go` (stopped or finished) and `apply_edit`; it lives in `run.py`, not `dashboard.py`, since `dashboard.py` imports `run` (moving `RUN_FOLDER_PATTERN` to `workflows.py` would let it move). The page opens the embedded inputs as if picked; in a take-away, "Save the graph" keeps the graph for `run.edit.json` (`causal_graphs`, written only when non-empty) instead of downloading it; its hash reads whole-number keys marked so they keep their place (confirmed in Node 22: it prints `NODE_DIGITS_KEY_HASH`, and a JS-saved edit with a "2024" fill applied in Python). `run_file.causal_graphs_of_edit` reads the graphs; `apply_edit` reads each through `graph.read_causal_graph` from a temporary folder (graph.py's values reader is private), refuses before writing anything, and leaves out a graph the Study already holds, so an edit applied twice writes it once (my choice). The changed-base refusal keeps its quoted words and adds the run's name. `test_dashboard.py`'s CSV reading moved from `pd.read_csv`, which the offline scan flags, to `csv`. Left for the maintainer: `test_workflow_notebooks.py:172` lists the run folder without the take-away.


**Fix phase** (2026-12-05): `test_workflow_notebooks.py::test_new_run_writes_the_notebook_in_the_run_s_folder_and_says_where` fails because `new_run` now writes the take-away too, as this ticket asks; its expected listing should add `"dashboard-run-explore-first-look-1.html"` first. That file is outside Files and outside the routine edits, so the change is left for the maintainer.

**Review fixes** (2026-12-05): `_take_away_inputs_of` reads each Clean dataset through `cache.is_column_folder`, `cache.read_column_index` and `run_plan.column_types_of`, and the Run file through `run_file.read_run_file` (its fixed order hashes as `hash_of` does, so the "key for key" read is gone); `run._causal_graph_files` finds the Study's Causal graph files in version order for both the take-away and `apply_edit`, with `_version_number` the one parse of a version's number; `_new_causal_graphs` is `_graphs_of_edit`, returning `_EditGraphs` (`new`, `already_held`) in place of the `graphs, held` pair; `apply_edit` tests `changes` once after its printout, `_edit_text` says "changes nothing" itself, and an edit only of graphs the Study holds already writes nothing; the page's `heldForEdit` is `keptForEdit`, as its message says. `test_study.py`'s listing names the take-away again in place of filtering it out.
Rows for the one-function table: "The Study's Causal graph files, in version order" | `run._causal_graph_files`.
Declined: (1) a graph reader that takes values (Standards a4) belongs in `graph.py`, outside Files, so `_graphs_of_edit` still reads each through a temporary file; left for the maintainer. (2) Moving the page splice (`PAGE_SCRIPT_START`) into `dashboard.py`: `dashboard.py` imports `run` for `RUN_FOLDER_PATTERN`, so `run` can't import it back; moving that pattern to `workflows.py` (outside Files) would let `write_take_away` move, and the take-away tests fail if the splice ever finds no script. (3) The page's Run file round trip in `openTakeAway`: `openRunFile` takes a file's text as a picked file gives it, and the tests read the embedded `run_file` as an object, so the embedded object is written back to that text once, its whole-number keys in place. (4) The leave-out of a graph the Study holds already stays, for the user to confirm, as the Implement phase noted. (5) The beginner reader's report, the `--full` run and `.scratch/drift.md` are the Definition of done's later steps, not this phase's.

**Beginner reader** (opus, 2026-12-05): [22-beginner-reader.md](../reports/22-beginner-reader.md)
(saved with its paths written relative to the repo). Changed from it: `new_run`'s printout
says "the run's own Dashboard" (stop 1); the graph printout says "as the Study's next
version(s)" and "the Study already holds as causal-graph-n" (stops 4, 5); a refused graph is
named as "graph k of the n kept in the Dashboard, named here as the version it would be"
(stop 6); the changed-base refusal drops "the run run-..." (stop 7); the page's kept-graph
message says "(under Save the edit, below)" and "name the version it gives" (stop 3), the
Artifact message "when you carry the run's folder with it" (stop 8), the take-away message
"the Study's Clean datasets' columns and Causal graphs" and "back to the Study's computer"
(stop 9); `apply_edit`'s "Applied." hint adds "(inputs.causal_graphs in run.json)" (stop 10).
Left for the user: the plain Dashboard's instructions on the take-away page (stop 2), the
version box the take-away raises (stop 3), no closing line when an edit only brings graphs
the Study holds (stop 5), the hint missing when the edit also changes the Run file (stop 10),
"Take-away Dashboard" in `CONTEXT.md` against "the run's own Dashboard" (stop 11), and "the
run writes it again each time its Run file changes", which `decide` and `accept_all` don't
do. Routine: `eda_helper/dashboard.html` regenerated.

**Maintainer** (2026-12-05): updated `test_workflow_notebooks.py`'s folder listing for the
take-away `new_run` now writes, which the fix phase left (an expectation the ticket's behaviour
makes wrong). `decide` and `accept_all` now write the take-away too, so a page opened after a
Decision isn't refused as made from a changed Run file; the three sentences that said "each
time its Run file changes" now say "each time the Toolbox changes its Run file" (a hand edit to
`run.json` isn't caught until the next call). Test:
`test_decide_and_accept_all_write_the_take_away_dashboard_again`.

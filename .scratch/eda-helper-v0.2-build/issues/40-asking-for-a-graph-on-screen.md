# Asking for a graph on screen

Type: task
Status: resolved
Blocked by: 36, 37, G8

## What to build

D16 Q5 to Q7 with its Comments (the prototype on `prototype/12-16-dashboard-panels`, found
usable by the user): a "Graphs you asked for" panel in the Workflows G8 names.

- **Picking** (D16 Q5): "From columns" or "From a run table"; then Y, X and a group (categories
  only); only the Graph menu kinds that fit stay offered, each with a small fixed sketch, not
  drawn from data; groups over 8 levels show "top 7 plus Other"; Training and Validation by
  default, or one of them; Confirmation isn't offered.
- **Saving** (D16 Q5, Comments): "Add" writes the request into `graphs` and lists it with its
  id; past 50 it still adds, with a warning that the run shows the first 50 and lists the rest.
- **Ids and duplicates** (D16 Q6, Comments): the page computes each id from the rule data in
  `rules.json` (ticket 33), held to Python by the parity test; a duplicate is a warning and the
  page keeps one; removing a request leaves a line saying any note under its id stays in
  `notes.md` but no longer shows.
- **Run tables offered** (D16 Q7): only the Data packet tables the Graph menu draws from (model
  scores, calibration bins, effect estimates, Segment gaps, the Run summary), by title, and only
  those the packet already holds; a first page, made before `go()`, offers columns only.

## Files

- `eda_helper/dashboard.py`, `eda_helper/dashboard.html` (regenerated)
- `tests/toolbox/test_dashboard.py`

## Implements

D16 Q5, Q6, Q7 and Comments.

## Done when

- Every request the page writes passes the Python check, and its id equals Python's (parity).
- Only fitting kinds are offered for each column pair on the example.
- The page never refuses; the page checks pass and it loads nothing from outside its file.
- The panel: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

**Tests phase** (2026-12-06): `tests/toolbox/test_dashboard.py`'s "Graphs you asked for" section pins the page through `dashboard.dashboard_page()`'s embedded data and script (the `graphs` panel titled "Graphs you asked for", field kind `graph_requests`; `page_data()["graph_requests"]` with `sources`, `parts` (no Confirmation), `sketches` per menu kind, `menu_types` per column-index type, and the panel's `sentences` `kept_once`, `past_most`, `note_stays`, `top_and_other`; one `function kindsThatFit(` and one `function graphRequestIdOf(` reading `request_id`, no `graph:` literal), with Node-printed constants (`PAGE_KINDS_THAT_FIT` over every column pair of the example, `PAGE_REQUEST_IDS`, `PAGE_WRITTEN_GRAPHS`) held to `graph_menu.request_of`/`request_problems` and the Run file check; and the take-away's `run_tables` (id and title of each Data packet table a menu kind draws from, none before `go()`, no rows) through `run.write_take_away`, which needs `run.py`'s `_take_away_inputs_of` to carry them: outside this ticket's Files, for the maintainer.

**Implement phase** (2026-12-06): `dashboard.py` replaces the `graphs` rows editor with a `graph_requests` field (panel "Graphs you asked for", `GRAPH_REQUESTS_SCRIPT`, `graph_requests_data()`): source radios (a run table only where the take-away's `inputs.run_tables` holds one), y/x/group selects from the Clean datasets read, group only for a kind that takes one (with the top-7-plus-Other line), fitting kinds as radios with a fixed SVG sketch each, the three part choices, and Add, which keeps a duplicate id once with a warning and adds past 50 with one; removing says the note stays in `notes.md`. Choices left open: the first fitting kind is picked by default; the panel's warnings stay until the next Add or Remove; `menu_types` reads `graph_menu._menu_type_of` (private, outside Files: making it public is for the maintainer). I updated `test_combinations_and_cleaning_scripts_are_edited_whole` (graphs is no longer a `rows` field) and wrapped four long lines ticket 37 left in `dashboard.py`, which ruff flagged. The take-away test still fails until `run.py`'s `_take_away_inputs_of` carries `run_tables` (outside Files).

**Review fixes** (2026-12-06):
- Standards (a)2, (a)3 and the baseline Duplicated Code and Mysterious Name smells: fixed in `GRAPH_REQUESTS_SCRIPT`. `keptKind` is now `keepKindAmong`, which only sets `pick.kind` and returns nothing. `pickedFrom` is split into `tableOffer` and `columnsOffer`, and `offerOf` picks between them. The `columnWords` and `answerLabel` helpers replace the repeated column label and radio label. In `drawPicker`, `from` is now `offer` and `kindsShown` is now `kindRadios`. `dashboard.html` is regenerated.
- Standards (a)1, `graph_menu._menu_type_of` called from `dashboard.py`: not fixed here. Making it public (`menu_type_of`) is an edit to `graph_menu.py`, which is outside this ticket's Files, so it goes to the maintainer.
- Standards (a)4, the unrelated reflowing: declined. ruff's line length needed those wraps of ticket 37's long lines (Spec (b) says the same), and unwrapping them would fail the lint.
- Standards (b), the `pick` data clump, the `[value, words]` options and the repeated `pick.source === 'table'` switch: declined. The option pairs come from the embedded Python data, the switch is now one branch in `offerOf` plus one in `pickedRequest`, and the reviewer also called these small.
- Spec (a), `run.py`'s `_take_away_inputs_of` not carrying `run_tables`: this is still the maintainer's edit, outside Files. `test_a_take_away_offers_only_the_run_tables_the_graph_menu_draws_from_that_it_holds` fails until it is made.
- Spec (a), the beginner reader and the page checks: these belong to the done phase, not to review fixes. `tests/toolbox/test_dashboard.py` passes apart from the `run.py` test above.
- Spec (c), Node parity: checked by hand in Node 22.3. I ran the page's own `kindsThatFit`, `idNameOf` and `graphRequestIdOf` on the rule data, and they print exactly `PAGE_KINDS_THAT_FIT` and `PAGE_REQUEST_IDS`. Per the tests phase's design, the tests pin those constants against Python and do not run Node.

**Beginner reader** (2026-12-06): [report](../reports/40-beginner-reader.md) (its worktree's absolute path written relative to the repo). Fixed in `dashboard.py`: the y and x selects read "The column it draws (y)" and "Drawn against (x), if any", and where no kind fits the panel adds which column goes in y and which in x (1); the kind and part radios sit under the legends "Kind of graph" and "Parts of the Split drawn", with the Confirmation sentence back (2); the run-table note names the take-away Dashboard (3); the field help says Add puts the request in the Run file this page exports, under the id the Report names its graph and its note by (4, and the first claim); the legend matches the panel's title, "Graphs you asked for" (5); removing a request with no id says just that, and an id-less row says which check and where its findings show (6); `note_stays` says the run folder's notes.md (7); the columns note names the Clean datasets' columns panel (8); the module docstring and the `graph_requests_data` docstring are reworded (13, 14, 15). `dashboard.html` is regenerated. For the user: 1's `no_kind_fits` wording ("this request", in `rules.json`), 9 (the default first column and kind), 10 (kind purposes in `rules.json`), 11 (the id's shape, `graph_menu`), 12 (why only two run tables), 16 (warnings kept until the next Add or Remove), the Effects dot plot purpose's causal wording, and 3's take-away note until `run.py` carries `run_tables`.
- **Maintainer, unblocking:** `graph_menu.run_tables_in` lists each Data packet table a menu kind draws from, with a title naming the kind and the rest of its id ("Calibration curve table: late-logit"), and `run.py`'s `_take_away_inputs_of` carries it as `run_tables`. `graph_menu._menu_type_of` is public as `menu_type_of`, which `dashboard.py` reads. The take-away test passes.

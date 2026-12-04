# The Copilot evaluation

Type: task
Status: resolved
Blocked by: 05, 21, 33

## What to build

The copilot-proxy evaluation, ported lean from SQL-Composer (`../SQL-Composer/tools/copilot_eval.py`,
`copilot_eval_tasks.py`, `../SQL-Composer/docs/copilot-eval.md`) and adapted to EDA Helper: tasks
per Copilot file, split dev and held-out, answered by the `copilot-proxy` agent on Haiku, with
SQL-Composer's memo and ledger. Three arms: C (the task's file loaded), R (routing from file 00)
and A0 (nothing loaded, a baseline). Scoring by kind: a Run file edit passes ticket 05's Run file
check; a Cleaning script runs on synthetic Raw data in a sandbox and returns its Lineage record
(ticket 33); notebook code calls public names only; a Report explanation passes when every number
it gives is in the Report, it uses no banned wording (ticket 21) and it cites an Artifact id. It
reaches no network. Required before an export when `copilot/`, a public name or the Run file's
shape changed since the last export; otherwise on demand; it passes when the held-out pass rate
doesn't fall below the last export's. The drift kind `copilot` is added to the drift reviewer.
Tasks are kept one task file per Copilot file (so tickets 50 and 51, which write them beside
their Copilot files, never share one); this ticket writes the harness, the scoring, the layout
and a sample task per kind.

## Files

- `tools/copilot_eval.py` (the harness and scoring), and the task folder with its sample tasks
- `docs/copilot-eval.md`
- `.claude/hooks/drift-reviewer.md` (the `copilot` drift kind only; if this session is refused
  edits under `.claude/`, write the change to the ticket's Comments for the user to copy)
- `tests/repo/test_copilot_eval.py`

## Implements

v1-28 Q115 (the lean port: tasks, dev and held-out, Haiku, memo and ledger, arms C, R, A0,
scoring by kind), Q116 (when it is required, what passing is, the `copilot` drift kind); the v1
map's ported rules (the copilot-proxy simulation); `CLAUDE.md` (the Copilot proxy agent).

## Done when

- Tests hold each scorer on a passing and a failing planted answer per kind, that the harness
  makes no network call (the test-run trap), and that the export check fires when `copilot/`
  changed since the last export.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`.

## Answer

Done, 2026-12-04, with `tdd`: the 40 tests in `tests/repo/test_copilot_eval.py` were written
first and seen red (no `copilot_eval`), then each slice green; a scorer crash the trial round
found got its failing case first.

- **Layout.** `tools/copilot_tasks/<copilot file stem>.toml`, one per Copilot file (outside
  `copilot/`, which the export ships whole). Each `[[task]]` has `id` (`T` + the file's two
  digits + two of its own), `split` (`dev`/`held_out`), `kind`, `prompt`, `good_answer`, and its
  kind's keys (`copilot_eval.Task` lists them). Samples, one per kind, all dev: `T0001` routing,
  `T0101` notebook code, `T0201` Run file edit, `T0301` Cleaning script, `T0501` Report
  explanation. A test runs every task's good answer through its scorer, so a task the Toolbox
  outgrows fails the suite.
- **Harness, `tools/copilot_eval.py`.** `plan`, `batch`, `collect`, `score`, `record`,
  `export-check`, `export-record`. Arms C (the task's file and its `loads_with`), R (file 00,
  asked which files to load) and A0 (nothing; no routing tasks). `batch` writes one message file
  per proxy (at most 8 tasks loading the same files) and prints
  `copilot-proxy | <model> | Read <message.md>, then write your reply to <answers.md>.`
  Memo, ledger, results and export rates are under `.eval-local/copilot/`, which writes its own
  `.gitignore` (`*`), so nothing is tracked without touching the top `.gitignore`.
- **Scoring by kind.** Run file edit: the reply's sections replace the starting Run file's and
  `run_file.read_edit` must take the edit (its refusal is the note), then each `expect` path
  holds. Cleaning script: a static read refuses to run anything outside pandas/numpy and plain
  modules, file readers and writers (by name or attribute), `open`/`eval`-like builtins,
  dunders, or any offline-policy finding; then `cleaning.cleaning_script_records` runs it on the
  task's synthetic Raw data in a temporary folder, and its Lineage record (and, with
  `compare_rows`, its rows) must match the good answer's. Notebook code: read, never run; only
  `eda_helper`'s eleven public names, each call bound to its signature, plus `expect_calls` and
  `expect_strings`. Report explanation: every number in the Report, no banned wording
  (`wording.banned_phrases_in`, `data_names` left out), at least one cited Artifact id and only
  ids the Report holds. Routing (and every task in arm R): the files named are exactly the
  task's. The `Used:` line is left out before scoring.
- **Before an export (Q116).** `export_problems(dev_tree, main_tree)` compares `copilot/`, the
  public names (signatures read from the text of `__init__.py`, `study.py`, `run.py`) and the
  Run file's shape (`run_file.py`'s constants, Proposal and Decision fields) between the trees.
  If none changed, or dev has no Copilot files, it lets the export go. Otherwise arms C and R
  each need a held-out round over every file scored on dev as it is now (`stamp_of`: Copilot
  files, task files, public names, Run file shape), with a pass rate no lower than the one
  `record_export` kept at the last export.
- **Drift kind `copilot`** already existed (v1 planning); it now also covers a task in
  `tools/copilot_tasks/` the diff made untrue.
- **How 50 and 51 run it:** write the file's tasks first (held-out ones before tuning), then
  `copilot_eval.py batch C --split held_out --file NN --model haiku --round <name>` and the same
  with `R`, spawn each printed line as a `copilot-proxy` agent on haiku, then `collect`, `score`
  and `record` (`docs/copilot-eval.md`, steps 1-6); link the `score` output from the ticket.

## Comments

**Trial round** (2026-12-04): arm A0, dev, the four non-routing samples, one `copilot-proxy` on
haiku (15,184 tokens, 14 s; ledger row kept locally). 0 of 4 pass, as a baseline with no
Copilot file should: it guessed `start_run`, put Predictors in `combinations`, read the CSV
itself in the Cleaning script (not run), and cited no Artifact id. Its T0101 reply crashed the
scorer (`from eda_helper import start_run` then calling it); fixed with a test.

**The audit hook, for the user to decide.** SQL-Composer also runs a Cleaning script under
`sys.addaudithook`, refusing a process, a socket and a file written outside its folder. The
code audit refuses that call without a reviewed entry, so this ticket ships without it: the
sandbox is the static read plus a temporary folder. To add it back, the entry would be, in
`tools/code_audit.py`'s `AUDITED`:
`Audited("tools/copilot_eval.py", "hook", "sys.addaudithook", "the Copilot evaluation's guard while a Cleaning script a model wrote runs: refuses a process, a socket and a file written outside its temporary folder")`.

**Code review** (2026-12-04, `review-standards` and `review-spec` on Sonnet, fixed point
`a9b9587`, the change uncommitted).

Spec, fixed: the static read let `from pandas import read_csv`, numpy's readers and
`df.eval`/`query` through: names and attributes are now both checked against readers and
writers, with tests. Answered: the export isn't wired (`export_main.py` isn't this ticket's
file): the docs and docstrings say so, `export-check`/`export-record` run it by hand, and 55
gets the hand-on; the samples sit in 50's and 51's task files on purpose, as each file's first
task; all samples are dev, the held-out form shown in the doc; `stamp_of` includes the task
files, so an edited task needs a new round (stricter than the spec, kept: a rate on other tasks
isn't the same rate).

Standards, fixed: `local_folder` made folders from read-only paths (now `local_folder_of`,
pure, and `make_local_folder`, called by the four writers); `node.module or "."`; the repeated
`asname` conditional (`name_imported_as`); `today_text` for the five dates; names (`held`,
`cited`, `now`, `last`, `exported`, `one`, `parsed`, `unsafe_part`, `record`); `main`'s
conditional prints and its blank line after "Nothing to ask"; the doc's placeholder commit,
proxy line, answers-file contract, the if/then after a `fail:` line, and the example pointer.
Answered and left: `public_name_called` returns a pair (one caller, said in its docstring);
`notebook_code_problems` kept as one walk; `text_hash` beside `claude_usage.py`'s (a one-line
hashlib, as ticket 01's R5 note covers).

**Beginner reader:** not run. Nothing here ships or is read by a user; what the proxy reads is
the request a person sends (each task's prompt and the one-line reply format), not a doc. The
Copilot files themselves are 50's and 51's, whose beginner reader reads them.

**Full suite:** `tests/repo/` 708 passed; the one failure is ruff on `eda_helper/period_tests.py`
(another ticket's file in progress).

### For other tickets

- **50 (Copilot files 00 to 03):** the task files `00-start-here.toml`, `01-studies-and-runs.toml`,
  `02-writing-a-run-file.toml` and `03-a-cleaning-script.toml` exist, each with one dev sample:
  add your tasks to them (held-out ones before tuning), keep or rewrite the samples. A Copilot
  file's numbered ids (`P3`, `R7`, `W1`) are what the proxy names on its `Used:` line. The reply
  formats the harness asks for are in `copilot_eval.REPLY_FORMATS` (a Run file edit as whole
  sections in one JSON object; a Cleaning script in one Python block; notebook cells in Python
  blocks): file 02 and 03 should teach the same shapes. Run arms C and R held-out as the Answer
  says.
- **51 (Copilot files 04 to 07):** `05-reading-a-report.toml` exists with one dev sample; create
  `04-`, `06-` and `07-...toml`. File 04's Decisions score as `notebook_code` (`decide(...)`) or
  `run_file_edit` (`decisions`); 06's effects wording as `report_explanation` with
  `is_effects = true`; 07's fixes as whichever kind the fix is. Say "If the drawn graph is
  right" exactly, as `wording` reads it.
- **55 (the v1 release):** `tools/export_main.py` should call
  `copilot_eval.export_problems(<dev tree>, <old main's tree>)` before it commits, refusing on any
  problem, and `copilot_eval.record_export(<dev root>)` after; it needs old `main`'s tree
  extracted to compare. Until then `export-check <folder>` and `export-record` run it by hand.
  The user may also want `.eval-local/` in the top `.gitignore` (the folder ignores itself
  today), and the map's Decisions line for 49.

- **From build 48 (notebooks, `9235781`):**
  the notebooks' first cell holds `import sys` and
  `sys.path.insert(0, "../..")`, which `notebook_code_problems` refuses; a task asking
  Copilot for a whole notebook must expect it or leave the first cell out.

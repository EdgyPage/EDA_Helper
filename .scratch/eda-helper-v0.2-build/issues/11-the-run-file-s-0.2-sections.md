# The Run file's 0.2 sections and the `describe` Workflow's steps

Type: task
Status: resolved
Blocked by: 03, 04, 07, D49, G5, G6, G8

## What to build

Every key 0.2 adds to the Run file, with its shape and check, written once so the tickets that
use them read the Run file and never change it (Notes: who edits `run_file.py`).

- **The keys**, each in `run_file.py`'s fixed order, in `rules.json`'s field lists, in
  `starting_run_file` with its default, and with a field in the Dashboard's panel (the
  Dashboard's tests hold every key to a field):
  - `workflow`: "describe" joins the four (D46 Q1);
  - `suite.only`: a list of model names, or "best" (D10); an unknown name stops the check,
    naming the models; a model that fits no Target, or one `suite.add` also names, is a warning
    (reading R5);
  - `suite.settings`: an object of models, each an object of settings (D11 Q9); its shape only
    here, since the vetted list joins with the Model library's rows (ticket 32 adds those
    checks);
  - `suite.leaderboard`: the top of the leaderboard a Report shows, 10, from 5 to 50 (round 9's
    Q8, D10's Comments); outside that range a warning;
  - `columns.fills`: an object of columns, each "mean", "median", "mode" or "missing_level"
    (D28 Q14 and its Comments), in an Analysis Run file only;
  - `graphs`: a list of Graph requests (D15 Q12), each `kind`, `y`, `x`, `group`, `parts` and
    `table`; the Confirmation part in `parts` is refused; in the Workflows G8 names;
  - `compare_with`: a run's name or null (D44 Q18);
  - the data quality rules as G5 settles them (prepare only);
  - `objective.confidence`, 0.95, any number from 0.80 to 0.999 running and outside it a
    warning, and a hypothesis's optional `direction`, "two-sided" (the default), "greater" or
    "less" (D49 Q9, Q13);
  - any key G6 adds.
- **Which step reads which key** (`workflows.py`): `suite.only`, `suite.settings`,
  `suite.leaderboard` and `columns.fills` only for explore's models step and after (D10, D11
  Q9, D28 Q14); `graphs` and `compare_with` by no step's fingerprint, only the Report (D15
  Q13, D44); the Workflows list the sections their Reports read beside their steps' (D16 Q5);
  `objective.confidence` by every step that judges.
- **The `describe` Workflow's steps** (D46 Q1, Q2): its steps named in order in `workflows.py`
  (distributions, missingness, associations, collinearity, row groups, weekly charts, the
  Confirmation check, the Report), each a stub in `steps_describe.py` that tickets 31 and 34
  fill without renaming; a `describe` Run file needs no Target.

## Files

- `eda_helper/run_file.py`, `eda_helper/rules.json`, `eda_helper/workflows.py`,
  `eda_helper/steps_describe.py`, `eda_helper/notebooks.py` (the `describe` notebook's text)
- `eda_helper/dashboard.py`, `eda_helper/dashboard.html` (regenerated)
- `tests/toolbox/test_run_file.py`, `test_workflows.py`, `test_dashboard.py`,
  `test_workflow_notebooks.py`

## Implements

D10 (`suite.only`); D11 Q9 (`suite.settings`' form and fingerprint); round 9's Q8 and D10's
Comments (`suite.leaderboard`); D28 Q14 and Comments (`columns.fills`); D15 Q12, Q13 and D16's
Comments (`graphs`); D44 Q18 (`compare_with`); D30 Q17 with G5 (the rules); D49 Q9, Q13
(`objective.confidence`, `direction`); D46 Q1 (`describe`); D16 Q5 (the Report's sections).

## Done when

- Each key's check refuses an unknown name or a wrong type and warns where reading R5 says,
  each message naming what is allowed; a v1 Run file still reads, every new key at its default.
- The Dashboard edits every new key, its committed page is what `dashboard.py` builds, and the
  parity tests pass.
- A `describe` run starts, and its notebook is written from its Workflow's definition.
- The refusals, warnings and the Dashboard's new fields are what a user sees: the beginner
  reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

**Seams tested (tdd).** `run_file.problems_in_run_file` and the new public
`run_file.warnings_in_run_file`: every new key's refusals and warnings, one test each, and a
Run file written before the 0.2 keys reads, checks, hashes and orders as one holding each at its
default (`LATER_KEYS`, from `rules.json`'s `later_keys`). `workflows`: five Workflows; describe's
seven steps in order, none a Decision, none reading a Target; every read a section or one key
of it, never both; which steps read `suite`, `columns.fills`, `objective.confidence`, `graphs`,
`compare_with` and `quality_rules`. `run.step_fingerprints_of`: a change to `suite.only`,
`suite.leaderboard` or `columns.fills` keeps every explore step before `models` and reruns from
it. `run.Run.go`: a describe run, with no Target, prints each step and stops at its Report's
refusal; its notebook names each step's title. The Dashboard: its check, warnings and fixed
order ported sentence for sentence; Node 22 printed the hashes of an earlier Run file and of one
with every new key set (keys out of order), every problem of a Run file breaking each new key,
the `only_in` problems of a prepare Run file and every warning, all held in
`test_dashboard.py`; the old hashes and `PAGE_RUN_FILE_TEXT` were printed again, the new keys
at their defaults. A Node smoke run with a stand-in DOM opened a Run file of each Workflow and a
pre-0.2 explore one, edited every new field (fills, a fill named twice, models named, settings
as broken and whole JSON, leaderboard, confidence, a Graph request, compare_with) and saved an
edit Python's check passes, with the leaderboard warning shown and saving still allowed.

**Choices made.**
- Keys a Workflow doesn't read (`READ_IN`, in `rules.json`): `columns.fills` and `graphs`
  outside explore, effects, periods and describe, and `quality_rules` outside prepare, are
  refused unless at their default (`only_in`), so no edit sits unread. `compare_with` is any
  Workflow's: every Report can compare (D44 Q18), and whether the run named is a finished run
  of the same Workflow is read at run time (ticket 27).
- `suite.only`'s default is null (every model the run fits by default). Its names are checked
  against `allowed_values.models` in `rules.json`, which a test holds to `suite_models.MODELS`
  until ticket 32's Model library rows; `suite.settings` is shape only, as asked.
- Warnings (R5): confidence outside 0.80 to 0.999, leaderboard outside 5 to 50, a model in both
  `suite.only` and `suite.add`, a duplicate Graph request, more than 50 (D15, D16's Comments).
  The Dashboard lists them under the problems without stopping the save.
- Reads: `workflows.run_file_sections` gives a step each section it names whole and only the
  keys it names by `section.key`; `run.py` uses it in its three places, so fingerprints follow
  keys. The Run plan reads `columns.grouping_columns`, `columns.period_columns` and
  `columns.kinds` (`RUN_PLAN_READS`), never the fills; explore's `distributions` and
  `predictors_against_targets` read `suite.add`; `models` adds `columns.fills`; effects'
  `graphs_and_units` reads `columns.fills`; periods' `dated_clean_dataset` keeps `columns` whole,
  as it fits the always-run models for its Leads. Judging steps read `objective` whole or
  `objective.confidence`. Reports read `graphs` (not prepare's, G8) and `compare_with`;
  explore's reads `suite`, prepare's `quality_rules`.
- describe's step reads are a first cut for tickets 31 and 34 to adjust.
- The Dashboard: new field kinds `pairs` (fills), `models` (suite.only), `json_object`
  (settings) and `choices` (a Graph request's parts); a field naming its Workflows shows only in
  their runs (fills); a column named twice in the fills, or settings not yet JSON, is a
  page-only problem.

**Files outside Files**, each agreed with the coordinator: `eda_helper/report_describe.py` (the
refusing `describe_report` stub, so a describe Workflow has its Report function);
`eda_helper/run.py` (dotted reads in its three places, D11 Q9); `docs/workflows.md`
(regenerated); `tests/toolbox/test_dashboard_graph_and_plan.py` (`PAGE_RUN_FILE_TEXT` printed
again), with `tests/toolbox/test_run.py` (the reads test and the fingerprint and describe-run
tests) as run.py's tests; `tests/toolbox/test_steps_explore.py`, whose resume test changed
`suite.notes` to rerun `distributions`, which now reads `suite.add` only, so it changes
`objective.notes` instead; `copilot/01-studies-and-runs.md` and
`copilot/02-writing-a-run-file.md`, since `test_copilot_files.py` holds each to name every
Workflow and (02) every section: describe joins their Workflow lists, 02 names the three new
sections and R14 says to leave `quality_rules` and `graphs` `[]` and `compare_with` `null`; to
stay under 9,000 characters, 02 loses three lines another already says (R3's "`suite` holds
`add`, `notes`", which R1's "every key it holds" covers; R11's refusal sentence; C6's "one
fenced block only") and W1's "No hypothesis" example, which W3 shows. No proxy round was run:
an export runs one. Tickets 45 (which rewrites 01's and 02's pointers) and 43 should check the
wording. The beginner reader's report is under `reports/`.

**Suites.** The fast suite after the last edit, `pytest -n 4`: 3567 passed, 1 skipped, 0
failed (3568 collected).

**Rows for the one-function table.** Gather the Run file sections and keys a step or Report
reads: `workflows.run_file_sections`. Warn on a valid Run file: `run_file.warnings_in_run_file`.

**Code review** (fixed point ceae489, `review-standards` and `review-spec` on sonnet).
- Standards, fixed: `run_file_read` renamed `run_file_sections` (a function that returns a
  value is named for it, and `read_` means a file); the row above added; an over-long docstring
  line in `run.py` rewrapped.
- Standards, answered: `study.py`'s "one of the four Workflows" and its refusal's list are
  outside this ticket's Files (left for the user, below). The three `partition(".")` splits sit
  in two layers (run_file, workflows) and each is one line. `_with_later_keys` deep-copies a
  Run file of a few KB per check, which costs nothing measurable. The describe stubs are the
  staged build the ticket asks for.
- Spec, fixed: `compare_with` was refused in prepare with no basis; it is any Workflow's now,
  and prepare's Report reads it. `MODELS`' comment said `suite.add` may name only those models;
  it names `suite.only`.
- Spec, answered: the most-graphs cap, the duplicate-request warning and the `only`/`add`
  warning are R5's, and the cap of 50 is D15's. The no-Target warning is left (below).
  `quality_rules` is read by prepare's Report only until ticket 21's `data_quality` step (G5).
  Periods keeps `columns` whole at `dated_clean_dataset` (above).

**Beginner reader**: [11-beginner-reader.md](../reports/11-beginner-reader.md). Fixed from it:
the describe Report's refusal no longer says its steps did work for a later version to build
on, and says what to do instead. Left for the user: the present tense of the help texts for
keys no step reads yet (confidence, settings, quality rules, fills, graphs, compare_with:
each ticket that reads one makes it true); `suite.settings`' example setting, `iterations`,
which ticket 32's rows name for real; "family of models" (not a glossary word); the describe
notebook's generic steps that speak of a Run plan, and its promise of a Report until ticket 34.

**Left for the user.**
- `go()` doesn't print `warnings_in_run_file`'s warnings; only the Dashboard shows them. run.py
  was agreed for dotted reads only.
- "A model that fits no Target" is a warning the Run file alone can't give (a Target's type
  comes from the data); it is left to the run, skipped with its reason (ticket 30).
- `study.py`'s `new_run` docstring and refusal still list four Workflows.
- Ticket 21 adds its `data_quality` step to `workflows.py`, outside its Files.
- A digits-only column name in `columns.fills` or model name in `suite.settings` would be
  moved first by JavaScript, so the Dashboard's hash of such a Run file would differ from the
  Toolbox's and its edit be refused as changed; no rule refuses one yet.

**For CHANGES.md.** The Run file gains `objective.confidence` (0.95), a hypothesis's
`direction` (two-sided, greater or less), `columns.fills`, `suite.only`, `suite.settings`,
`suite.leaderboard` (10), `quality_rules`, `graphs` and `compare_with`, each checked and edited
in the Dashboard, with warnings the Dashboard lists; a Run file written before them reads with
each at its default. A fifth Workflow, describe, starts with no Target; its steps and Report
come later.

## Answer

Every 0.2 key is in the Run file, once: `objective.confidence`, a hypothesis's `direction`,
`columns.fills`, `suite.only`, `suite.settings`, `suite.leaderboard`, `quality_rules`,
`graphs` and `compare_with`, each in `rules.json`'s field lists with its default
(`later_keys`), refused when its shape or name is wrong (naming what is allowed), refused in a
Workflow that doesn't read it, and warned on as R5 says (`run_file.warnings_in_run_file`); a
v1 Run file reads, hashes and orders with each at its default. Steps read keys by
`section.key`, so a change to the models' choices or the fills reruns explore from `models`,
Graph requests and `compare_with` are read only by Reports, and every judging step reads the
confidence level. describe is the fifth Workflow: seven named stubs, no Target, no Run plan,
its notebook written from its definition, and a Report that refuses until ticket 34. The
Dashboard edits every new key, ported sentence for sentence and held by Node-printed parity
values; its page and `docs/workflows.md` are regenerated. Fast suite: 3567 passed, 1 skipped.

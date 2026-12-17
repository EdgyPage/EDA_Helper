# The baseline's study command

Type: task
Status: resolved
Blocked by: 02

## What to build

The command that makes the fixed inputs every round reads
([D08](../decisions.md#d08---the-baseline-reports)). Split from the baseline's tasks, now
[07](07-baseline-tasks.md) ([D25](../decisions.md#d25---the-baseline-is-made-between-two-tickets)).

- **`review_output.py study <folder>`** makes the baseline runs in a new example Study:
  prepare (orders, then staffing, with the README's Causal graph drawn), describe on orders
  (no Target), the full explore run on order_value and late, and effects on staffing. Each at
  the Toolbox's normal settings, answering each stop as the end-to-end walks do: the explore
  run is the README tutorial's (`tests/toolbox/explore_walks.py`'s `explored_study` follows
  it); the others take the Run file edits `explore_walks.py` gives them (`name_the_orders`,
  `name_the_staffing`, `name_described_orders`, `estimate_staffing`, `staffing_graph`).
  Read those settings from one place, so `study` and the walks can't drift apart; the test
  conveniences (fewer bootstrap resamples, stub Reports) are not the baseline's.
- After the runs, `study` marks the Study into `<folder>/review/` with 01's `mark`, and writes
  `<folder>/made.json`: the commit, the date, and each run's folder.
- The git-ignored `Prototype/run_example_sweep.py`, which this replaces, imports
  `test_end_to_end`, which no longer exists; it is deleted.

## Files

- `tools/review_output.py`, `tests/repo/test_review_output.py` (`study`)
- `tests/toolbox/explore_walks.py`, only to move settings `study` reads into one place
- delete `Prototype/run_example_sweep.py` (git-ignored)

## Done when

- A test makes a small Study with `study`'s steps (not the full explore run, which CI's
  walks already cover) and finds each run's Report and the marked copy.
- The `code-review` skill has run with this ticket as its spec.
- Not a build phase's job: running `study` on the full example takes about 90 minutes. The
  maintainer runs it after this ticket, for 07.

## Answer

## Comments
- Maintainer, before the build (2026-12-17): the maintainer's attempt to make the baseline
  with the copied `Prototype/run_example_sweep.py` failed: it imports `test_end_to_end`, whose
  settings moved to `tests/toolbox/explore_walks.py`. So the ticket was split (D25): this one
  builds `study`; the maintainer runs it; 07 writes the tasks against its runs. The copied
  script is in this worktree's `Prototype/` (git-ignored) for reading; delete it here, and the
  maintainer deletes the main checkout's.
- Tests phase: `tests/repo/test_review_output.py`'s `test_study_makes_the_baseline_runs_with_the_walks_settings_marks_and_records_them` and `test_study_runs_from_the_command_line` test `review_output.study(folder, *, explore=True) -> Path` (returns `<folder>/made.json`, keys `commit`, `date` ISO, `runs` a list of run folders, each read as `Path(folder, run)`) and the `study <folder>` command; the small test runs `explore=False` on a tenth of the orders at the walks' RESAMPLES, and checks each run's Report, its marked copy under `<folder>/review/`, and that each Run file already holds the walks' edit (`name_the_orders`, `name_the_staffing`, `name_described_orders`, `estimate_staffing`). For the builder: `tools/review_study.py` (outside Files) already runs the walks' settings on the example; fold or retire it with the maintainer, and mark the small test `slow` if it runs long.
- Implement phase: `review_output.study(folder, *, explore=True)` makes the Study at `<folder>/practice/` (mark refuses a review folder inside the folder it reviews, so the Study sits beside `<folder>/review/`), runs prepare orders (`name_the_orders`), `prepared_staffing` (now taking the `go` it ends the run with; the walks keep `go_after_report_interruption`), describe and effects from `ORDERS_RUNS`' Run file edits, and the tutorial's explore run (`TUTORIAL_EXPLORE_RUN` and `tutorial_edit("objective")`, new in `explore_walks.py`, whose `write_run_file` now shares `write_sections`), each with `go_to_the_end(run, decide_the_dates)`; the commit comes from `export_main.git` (an allowed git site, so no new offline entry); `made.json`'s `runs` are every run folder, sorted. `study FOLDER` is on the CLI. Deleted `Prototype/run_example_sweep.py`. Left for the maintainer: retiring `tools/review_study.py` (outside Files), and whether the small test (about 30 s) is marked `slow`.
- Fix phase: the small `study` test read HEAD with its own `subprocess.run`, an unreviewed process site the offline scan refused; it now reads it through `tools.export_main.git`, the same allowed site `study` uses, with the assertion unchanged.
- Review fixes: `study` now runs each run through the walks' own `orders_run_walked` (prepare orders and the explore run as `OrdersRun`s, describe and effects from `ORDERS_RUNS` with `dataclasses.replace(..., fewer_resamples=False, before=None)`), so it no longer reaches into `new_run`, `edit_run_file` or `run._folder`, the four runs share one form, and the nested `made` and `go` wrappers are gone (`go` is a `partial` of `go_to_the_end` with `decide_the_dates`); `REVIEW` is now `REVIEW_FOLDER`, `WALK_FOLDERS`' comment no longer says pyproject.toml lists tests/toolbox/; `write_sections` sits above `write_run_file` and its docstring says a dict section is merged into the section already there and any other value replaces it.
- Declined, Names: `study` keeps its name: the module names each function for its subcommand (`mark`, `brief`, `score`), the ticket names the command, and the tests phase's tests call `review_output.study`.
- Declined, duplicated run list: the test's `BASELINE_BUT_EXPLORE` is the tests phase's independent expectation of the runs; reading it from the code under test would let the two agree by construction.
- Declined, sys.path and `git`'s import: the test needs `tests/toolbox` on the path when it is imported, before `study` runs, and `study` must also run from the command line; `study` imports `export_main` by the bare name `explore_walks` and `export_main` itself use (they import their neighbours bare).
- Declined, Middle Man on `prepared_staffing`'s `go`: the walks keep `go_after_report_interruption`, a test of resuming that is not the baseline's, and the parameter is what lets `study` share the walk instead of copying its prepare-and-draw steps.
- Declined, `explore=False`: the ticket's test needs a small Study without the 90-minute explore run, which CI's walks cover; `made.json`'s three keys stay a plain record for a person and 07 to read; `BASELINE_BUT_EXPLORE` is the tests phase's name.
- Answered, Spec (explore run): the tutorial's other explore-part blocks do not change what the run reads: the step-2 cell reopens the Study and applies the same `objective` block (which holds the `inputs` naming `clean-orders-1`) through `run.edit.json`, and the explore run reads `clean-orders-1` by name, not the prepare walk's CSV; the tutorial's step 4 is `accept_all` at each stop, which `go_to_the_end` does, and `decide_the_dates` finds nothing to decide on an explore run whose `accept_all` leaves nothing "Left for you". One difference stays as the ticket asked: prepare on the orders takes `name_the_orders`, which leaves `split.seed` null (the Toolbox draws and records one), where the tutorial's block sets 2024.
- Answered, Spec (`decide_the_dates` for every run): the walks' `go_after_report_interruption` stops each run before its Report to test resuming, a test convenience the ticket keeps out of the baseline; it answers every stop with the same `decide_the_dates`.

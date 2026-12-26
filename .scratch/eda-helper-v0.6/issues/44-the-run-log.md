# 44: One log of every decision a run makes

Type: task
Status: resolved
Blocked by: 19, 36, and the first part of 25

## What to build

Added 2026-12-25 by [D31](../decisions.md#d31---one-log-of-every-decision-in-a-submodule-of-its-own).

**Today** (read on `dev` at `8564af0d`): a person's Decisions are in `run.json`, how a column was made in `lineage.json`, where
a file came from in `packet/trace.json`, and what the search itself chose is spread over `profile/search-*`,
`profile/ruled-out-*`, the Model cards and each Replay script's recipe. No file says, in order, what was decided, by whom
and why.

**1. The run log,** `packet/run-log.csv`: one row for each thing decided, in the order it happened. Its columns:

- `number`, and `step`, `target`, `model` (one identifier for a model everywhere: the log, its Model card, the Leaderboard,
  its weights and its script), `column` or `dataset`, each empty where it doesn't apply;
- `action`, from the dictionary below; `by`, the person or the Toolbox; `answer`;
- `parameters`, as JSON: what a script needs to do the same again;
- `reason`, one plain sentence; `evidence`, the Artifact's id; `replaces`, the number of an earlier row this one overrules.

A person's Decision and the Toolbox's own choices stand side by side. A run that stops and goes on adds rows and never
rewrites one. No row of the data is in it, and times are in the run's record, so that the same run gives the same log.

**2. The dictionary of actions,** one module and one file in the packet, `run-log-actions.csv`: each action's name, what it
means in a sentence, who can take it, and which columns and parameters it must fill. Such as: a Proposal made, accepted,
changed or rejected; a dataset, column or row left out; a link used; a feature made; a fill, scaling, Predictor list or
setting chosen, with what it was compared with; a model fitted, refused, dropped, kept, picked; a warning given;
Confirmation opened. Writing an action that isn't in it, or without what it must fill, is refused.

**3. A submodule of its own.** The Toolbox's folder is flat today. The log, the dictionary, the Lineage and the trace move
into `eda_helper/run_log/`, with one small interface: record an action, read the log, follow a model, follow a column,
follow a file. The registry, the export and the tests that read the folder learn of a folder in it. `run.json` stays
where a person's answers are written; the log records each when a run reads it, and says so if the two differ.

**4. The recipe is read from the log.** The Replay script's builder takes a model's identifier, follows it through the log,
and makes the recipe from those rows. What it needs and can't find there is a fault in the log. So the log can't drift
from what was done: a script made from it has to match.

## Files

`eda_helper/run_log/`, `lineage.py`, `report_publish.py`, `records.py`, `run.py`, the steps that choose something,
`replay_recipe.py`, `tools/toolbox_registry.py`, `tools/export_main.py`, tests, `docs/adr/`, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: every choice the search, the gate and the rounds make has a row, checked against the Report's own tables; every
  action in the code is in the dictionary, and every one in the dictionary is used; a stopped run's log is what one
  sitting writes; no cell of the data is in it.
- Every script 25 makes is made again from the log alone, byte for byte.
- A Study from before 0.6 still opens, and its Report says that it has no log.
- Its size and time on the example Study are here.

## Comments

- 2026-12-25, maintainer. **What dev holds now, for the builder.** 19, 36 and 25's first part are merged.
  - 25's Comments, under "For ticket 44", list what a recipe holds and where each value comes from. No step saves which rows
    a model read, or the Toolbox constants a recipe uses: the log must.
  - 19 orders the Nodes and compares a model with and without each, 36 records what is known of each Predictor's time and
    which leakage checks ran, and 31 plans the search's budget. Each of those is a choice or a check with a row.
  - 32 is being finished on its own branch and changes `links.py`, `units.py` and effects' modules. Touch those only where
    a row can't be written otherwise, and move no code out of them.
- 2026-12-25, maintainer. **Kept small.** Do the move into `eda_helper/run_log/` first, with no change in what a run writes, and
  the log on top of it. The page and the Copilot file are 45's. A row says what was decided, never how long it took. Where a
  search tries hundreds of settings, one row holds the choice and names the table that holds the tries.
- The reasons a person reads are plain sentences that claim no more than their numbers show.
- 2026-12-25. **Tests phase.** `tests/toolbox/test_run_log.py` tests the seam `eda_helper.run_log` (its docstring sets the
  interface) and `replay_recipe.recipe_from_log(rows, model)`: the file, the dictionary, each choice against the Report's tables,
  following, scripts made again byte for byte, a stopped run, a changed answer, a Study from before 0.6. One more in
  `test_replay_models.py` makes every kind of model's script again. The registry's and the export's tests ask for a folder
  inside the Toolbox. `test_run_log.py`, and `test_replay_models.py` which reads it, fail at import until the
  package exists. Against an empty stand-in, every test but one failed where it first needs the log or a refusal; the one that
  passed records each action with all it must fill. What follows those points has not run against a real log.
  - What the tests ask beyond the ticket's words: `model_id` in the Leaderboard table and on the Model card; "has no run
    log" in an older Study's Report. The models step is fitted again once its Proposals are answered, so the tests hold only
    the rows no later row `replaces` to the tables.
  - Outside Files: `stopped_at` moved from `test_end_to_end_effects.py` to `explore_walks.py`, beside `Stopped`, for both to
    use; `test_one_way.py`, `test_row_loops.py`, `test_build_guide.py` and `test_colours_and_styles.py` read folders inside `eda_helper/` too.
  - **A fault in the base, not this ticket's:** `test_replay_models.py`'s walk stops in setup at `b0cc4985` with a
    `ZeroDivisionError` in `halving.search_candidates_of`. `run_plan.search_plan_artifact` counts the Bayesian network among
    the models searched, which the search leaves out (`steps_explore_search.NOT_SEARCHED`), and its stated cost is 0. It probably came
    with the merge of 31 and 25. With the network left out by a patch outside the repo, the walk ran and the new test
    reached the missing log.
  - For the builder: `tools/run_tests.py` (`_toolbox_graph`) and `tools/review_output.py` read `eda_helper/*.py` alone, so
    `near` would miss a change in `run_log/`. `test_run_log.py` needs its time measured for CI's shards once it passes.
- 2026-12-25. **Implement phase.** Steps return their rows (`StepResult.log_rows`), Checkpoints keep them, and the runner alone
  numbers and writes them. `steps_explore_run_log.py` (new) writes explore's rows from each step's own results. The recipe,
  the reasons for no script and the README are made from the log alone (`replay_recipe.replayed_model_of`).
  - Choices the ticket left open: a choice made again the same adds no row, a changed one `replaces` the old, and one no longer
    made gets a `choice_withdrawn` row. A Proposal's row names it without its change or evidence, since a bin's edge is a cell
    of the data. Its reason points to the Run file. A Node's row gives its place in the order, and the table it names gives what
    it adds. Every row a step records is `by` the Toolbox, since the tests read a person's rows as answers. `docs/adr/0004-run-log.md` has the rest.
  - Prepare, periods, effects, describe, forecast and experiment log Proposals, answers, changed columns, Cleaning scripts and
    the opening of Confirmation, and not yet the choices inside their steps.
  - **Size and time.** On the tests' Study (1,500 rows, 2 Targets, 15 models) the log is 159 rows and 116 KB, and reading it, making
    all 15 recipes and writing it took about 0.02 s. The recipes and scripts are byte for byte those of the base. The example
    Study at full size has not been measured.
  - `run_plan.search_plan_artifact` no longer counts the Bayesian network, which mends the base's `ZeroDivisionError`.
  - Outside Files: `run_plan.py`, `checkpoints.py`, `model_cards.py` (`model_id`); imports of `lineage` in the Toolbox and tests;
    `docs/agents/standards.md` (one row); `tests/file_seconds.json`; expectations in `test_records.py`, `test_run.py` (a changed run's log is longer
    than a new run's), `test_public_names.py`, `test_standard.py`, `test_toolbox_registry.py` (a folder is one module), `test_replay_models.py`
    and `test_replay_functions.py` (`ReplayedModel` is made from rows).
  - One change to the tests phase's helper: `files_not_made_again` skips the `-result.json` a script leaves once another test ran it.
- 2026-12-25. **Fix phase.** The glossary's **Action** is now **Logged action**, since the notebooks head each step "Action:", and
  its words to avoid are ones the guide doesn't need ("log event", "run journal"). A run with no log now says how to get a Replay script.
  - Outside Files: `test_replay_script.py`'s Study from before 0.6 now has no run log either, as a real one has none. Its
    set-up is `explore_walks.save_as_before_0_6`, moved from `test_run_log.py` for both to use; no assertion changed.
  - `test_screens.py`'s relief timing (`numeric-False-by_rows2`) passed when run alone. This ticket changes neither it nor `screens.py`.
- 2026-12-25. **Review fixes.** Every finding not answered here is fixed as its reviewer asked.
  - The rounds' removals have a row each (`predictor_removed`), and an answer taken out of `run.json` is withdrawn in the log.
    `test_run_log.py` tests both, and that the log's time follows its rows (`-m scaling`, 1,000 and 2,000 models). There is no
    flat-memory test: the log is held whole in memory, one short row for each decision.
  - For `standards.md`'s table, once the build ends: adding a row to the run log, `log.record_action`; a model's identifier,
    `model_cards.model_id_of`; following a model, `log.follow_model`; writing the trace, `trace.write_trace`.
  - Declined, `ValueError` in `record_action`: the ticket says such a row "is refused", and the tests phase's tests hold it to that.
  - Declined, levels in the log: a script needs an ordinal's order and a threshold's level, and part 4 has it made from the log
    alone. ADR 0004 said "no value of the data", which was untrue, and now says which levels are there. The maintainer's to accept.
  - Declined, renaming the weights' files to the identifier: runs saved before 0.6 are opened by the old names, and the change is
    `predictions.py`'s and its tests'. `model_id_of` no longer claims it. The Model card holds both `model_id` and `weight_files`. **Not met as the ticket words it.**
  - Declined here, choices inside the steps of prepare, periods, effects, describe, forecast and experiment: each needs its step's
    own rows, a ticket's work. Prepare's rows left out come from Proposals, which have rows. **Not met as the ticket words it.**
  - Not done, the example Study's size and time: a full-size run takes 30 minutes or more and is not this phase's. **Still open.**
  - Declined, one function for the Targets' names: it belongs in `run_file.py`, and `comparing.py` and `steps_explore.py` would
    call it. A refactor of its own.
  - Declined, the runner's functions in `run_log/__init__.py`: the ticket asks for one small interface. Its docstring now says
    that the runner and the Report take their own parts from `log` and `trace`.
  - Left, outside Files: `tools/run_tests.py` (`_toolbox_graph`) and `tools/review_output.py` (`_locations`) read `eda_helper/*.py`
    alone, so `near` misses a change in `run_log/`.
- 2026-12-25. **Wording phase.** The beginner reader's report is
  [reports/44-beginner-reader.md](../reports/44-beginner-reader.md), verbatim but for its absolute path, written as `<user folder>`.
  - **Fixed, wording only.** Stop 4 (the dictionary says a leakage check's row tells whether it ran, not what it found), 5 (where
    a Proposal's change and evidence are), 7 (the gain's measure and its interval's level, both from the table the row names),
    9 (p is in the sentence), 12 (how many rows had a value filled), 13 (where the planned fits are), 14 (the Node's name and its
    place) and 17 (two new runs, prepare then explore).
  - **For the user, since a fix changes what a sentence claims or what the log holds.** Stops 1, 2, 3, 6, 8, 10, 11, 15, 16, 18 to 21,
    and the claims about `CONTEXT.md`, `CHANGES.md`, ADR 0004, a run "begun before EDA Helper 0.6" and the model picked.
  - No change: 22 and 23 are for maintainers.
- 2026-12-25. **Second fix phase.** What the Report says of a run with no log links the Statistics guide's Replay script entry again,
  which the older-run paragraph did before this ticket, and says "explore again" while still asking for a new run of each.
  - Outside Files: `test_steps_explore.py`'s first stop now expects the log and its dictionary in the packet, where the runner writes them.
- 2026-12-25. **Finish phase.** The suite passed. `docs/agents/standards.md` is unchanged in the end, though the implement phase's
  note lists it: its rows wait for the build's end. Resolved with these open: the example Study's size and time, the choices
  inside the other Workflows' steps, the weights' file names, and the reader's stops listed for the user.

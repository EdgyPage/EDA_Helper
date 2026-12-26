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
- 2026-12-26. **The maintainer's answers, built.** Tests came first for each behaviour. On the tests' Study every Replay script, its
  functions file and its recipe is byte for byte what it was at `fe8c3533`: no answer changed a name in one.
  1. **Choices inside the other Workflows' steps** wait for 25's second part, 34 and 35, each with a line in its Comments. Until then the
     packet's `README.md`, the glossary and `CHANGES.md` say what each log holds and leaves out. Every run with a log now writes that
     README. Only a run that fitted models did before.
  2. **The weights' files keep their names.** The row of a model fitted, kept or dropped names them (`weight_files`), put there by the
     runner as it writes them. A fit left without a rank has no weights' files, so its row names none.
  3. **Levels in the log** are said in one sentence in the README, the glossary and `CHANGES.md`.
  4. **The search's rows.** A list without the rote features is named so, such as "full without rote features", and one of a later cycle
     "... in cycle 2". "full" is only every Predictor offered. A model's row names its list (`search_list`). A choice gives its loss, the
     best other one's and the rule. One candidate, or one option, says that nothing was compared.
  5. **A choice that says the same adds no row.** Measured numbers in a row are written at the 4 digits its sentence gives. **One exception,
     for the maintainer:** `model_scored` keeps every digit, since a script's recipe takes its scores from there and had to stay byte for
     byte. So a fit made again can still add a scores row that differs only by rounding (2 on the tests' Study). The dictionary says so.
  6. **Claims.** As asked. Where the search's rounds tested no model against the baseline, the picked model's row says that.
  7. **Smaller stops.** The dictionary's columns are now `taken_by`, `columns_always_filled`, `parameters_always_filled` and
     `parameters_sometimes_filled`, with what each parameter holds. A functions file keeps its underscores, since Python can't import a
     name with a dash or a space.
  - Expectations of the tests phase changed because an answer changed the behaviour, none weakened: the lists' names in two tests of
    `test_run_log.py`, the dictionary's columns, and "holds no run log".
  - Outside Files: `search.LIST_WORDS` (the lists' meanings, moved from `report_explore_leaderboards.py`, whose text is the same),
    `predictor_record.py` (`rote_features_left_out`), `tools/run_tests.py`, `tools/review_output.py` and their tests. The models
    step's record keeps each searched fit's loss and cycle (`taken`), and `ruled-out-*` says whether two lists compared leave the rote
    features out.
- 2026-12-26. **Every flat read of `eda_helper/*.py`, and its verdict.**

  | Where | Verdict |
  |---|---|
  | `tools/run_tests.py`, `_toolbox_graph` and `_reached` | Missed `run_log/`. Mended: a folder is one module. `toolbox_registry.sibling_imports` reads the imports for both |
  | `tools/review_output.py`, `_locations` | Missed it. Mended, with each file's path |
  | `tests/repo/test_run_tests.py`, `toolbox_imports`; `test_review_output.py`, `POINTER` | Missed it. Mended |
  | `tests/repo/test_toolbox_registry.py` (threadpoolctl), and in `tests/toolbox/`: `test_paths.py` (two), `test_replay_models.py`, `test_report_exposure.py`, `test_report_history.py`, `test_report_pages.py`, `test_report_shared_topics.py`, `test_rules.py`, `test_run_file.py`, `test_run_plan.py`, `test_suite_models.py`, `test_workflow_notebooks.py`, `test_workflows.py` | Each said something of the whole Toolbox and read only its top. Mended |
  | `tests/repo/test_toolbox_registry.py`, `toolbox_trees` | Right as it is: it asks about the models step's modules, which `run_log/` is a layer below |
  | `glob("report*.py")`, `glob("charts_*.py")`, `glob("steps_explore*.py")` in five tests | Right as they are: those modules are all at the top |
  | `.claude/workflows/phased-build.js`, `testsByName` | **Misses it, left, outside Files:** a change to `run_log/log.py` alone doesn't name `test_run_log.py`. `near` picks that file, so the phases that use both reach it |
  | `tools/export_main.py`, `code_audit.py`, `offline_policy.py`, `local_paths.py`, `toolbox_registry.py`; the hooks; `test_build_guide.py`, `test_colours_and_styles.py`, `test_one_way.py`, `test_row_loops.py`, `test_standard.py`, `walked_runs.py` | Already read folders, or match by the path's start |

- 2026-12-26. **The log's scaling test,** alone, three times, from 1,000 to 2,000 models: 2.32, 2.09 and 2.21 times (bound 2.5). Beside
  other tests it once read 3.89 times. On the tests' Study the log is now 161 rows and 124 KB.
- 2026-12-26. **Sentences changed for a reader.** Values are the tests' Study's.

  | Where | Before | After |
  |---|---|---|
  | `search_option_chosen` | ols was fitted with each option and scored on Validation, and the search's rule for this stage took this one. | ols chose whether to read the rote features (Predictors made from a column, such as the month of a date), for the models that take its choice. Its Validation loss (the median miss) was 8.958. The other's was 9.3, with "on". The search takes the smallest loss here. |
  | `predictor_list_chosen`, a stage | The same sentence. | ols chose a list of Predictors, for the models that take its choice. This one is every Predictor, without the rote features (...): 5 Predictors. Its Validation loss (the median miss) was 8.958. The smallest of the others' was 8.761, with "grid without rote features" (those the one-Predictor tests keep). The search keeps the list of every Predictor unless another is shown better, by an interval for how much lower its loss is that lies wholly above 0. Where no such interval can be made, it takes the smallest loss. |
  | `predictor_list_chosen`, two lists | On Validation, grid isn't shown better than full for ols: the interval of its gain runs from −0.1704 to 0.6836. | On Validation, "grid without rote features" (those the one-Predictor tests keep) isn't shown better than "full without rote features" for ols: its loss is 0.1974 lower, with an interval from −0.1704 to 0.6836. The search changes its list only for an interval wholly above 0. |
  | `settings_chosen`, one tried | The best of 1 candidate of ols the search tried on Validation. | The search tried 1 group of settings for ols, so nothing was compared. |
  | `settings_chosen`, several | The best of 12 candidates of ols the search tried on Validation. | The search tried 12 groups of settings for ols in rounds, and takes the one with the smallest Validation loss in the last round any of them reached. This one's loss (the log loss) was 0.5123. |
  | `model_fitted` | Fitted ols on its searched 1 set of 5 Predictors. | Fitted order_value-ols-searched-1, on 5 Predictors, the search's list "full without rote features". |
  | `model_fitted`, the full set | Fitted ols on its full set of 13 Predictors. | Fitted order_value-ols-full, on 13 Predictors, every one offered. |
  | `model_kept`, `model_dropped` | The search kept ols: on Validation, its best fit's gain over the baseline in mean absolute miss is 11.62 (95% interval 10.17 to 13.89). | The search kept the model ols, judged by its best fit, order_value-ols-searched-1. On Validation, that fit's gain over the baseline in mean absolute miss is 11.62 (95% interval 10.17 to 13.89). A model stays only where that whole interval is above 0. |
  | The same, not compared | The search dropped ols. Its gain over the baseline has no interval. | The search dropped the model ols, judged by its best fit, (its identifier). The fit couldn't be compared with the baseline on Validation, and a model stays only where it is shown better. |
  | `model_unranked`, `model_refused` | ... its best fit, ols (searched 1), ... | ... its best fit, weight_kg-ols-searched-1, ... |
  | `model_picked` | ols (searched 1) ranks first on Validation, the part that chooses the model. | order_value-ols-searched-1 ranks first on Validation, the part that chooses the model. |
  | `model_picked`, none better | baseline (full) ranks first on Validation, the part that chooses the model. | weight_kg-baseline-full ranks first on Validation, the part that chooses the model. No model was shown to beat the baseline. |
  | `model_picked`, not tested | As above. | It ends: The search's rounds tested no model of this Target against the baseline. |
  | `model_picked`, a time to event | As above. | Where so, it ends: No model was shown to beat the baseline: none has an interval for Harrell's C wholly above the baseline's 0.5. |
  | `column_read`, the Target | A model of order_value reads it, or a Predictor is made from it. | It is the Target. A model reads it only to fit, never to predict from. |
  | `column_read`, a time to event | The same. | It is one of the columns that give (the Target), the time until the event. A model reads it only to fit, never to predict from. |
  | `column_read`, the Unit key | The same. | It is the Unit key, which says which rows are of one Unit. No model reads it as a Predictor. |
  | `column_read`, a Predictor | The same. | At least one model of order_value reads it as a Predictor. |
  | `column_read`, a source | The same. | No model reads it as it is. A Predictor is made from it. |
  | `column_read`, a day of the week | It is the day of the week of order_date, which prepare made. | At least one model of order_value reads it as a Predictor. It is the day of the week of order_date, which prepare made. |
  | The Split's left-out column (its Lineage too) | Whether no model is fitted or scored on the row, though it keeps its part: a buffer row beside a held-out span, or a row whose Unit sits in another part. | So that models skip each row that could carry what is in one part of the Split into another: a buffer row beside a held-out span, or a row whose Unit sits in another part. True marks such a row, which keeps its part. |
  | The Report of a run with no log | This run has no run log, the list of what was decided in it, because it began before EDA Helper 0.6. | This run holds no run log, the list of decisions a run writes down. Runs before EDA Helper 0.6 wrote none. |
  | Dictionary, `search_option_chosen` | A stage of the search chose one of its options for a stand-in model. | A stage of the search chose one of its options, on the scores of a stand-in model, which tries them for the models that take its choice. |
  | Dictionary, `column_read` | A column of the Clean dataset is read for a Target's models. | A column of the Clean dataset is read for a Target's models: as a Predictor, to make one, or as the Target or the Unit key. |
  | Dictionary, `model_scored` | A model was scored on one part of the Split. | The same, then: A Replay script is checked against these scores, so they keep every digit, and a fit made again can add a row whose scores differ from the earlier row's only by rounding. |
  | The packet's `README.md` | Nothing on the log. | A section, "What was decided in this run". |
  | `CONTEXT.md` **Run log**, `CHANGES.md` | One row for each thing (a run) decided, in order. | One row for each decision a run logs, and what each Workflow's log leaves out. |
  | `CONTEXT.md` **Model identifier** | The one name of a fitted model. | The name that tells a fitted model from every other of its run, with the leaderboard's label and the weights' files beside it. |

- 2026-12-26. **Left for later.** One shared function for the Targets' names, in `run_file.py`. The rows for `docs/agents/standards.md`,
  listed under the review fixes above. `docs/main-readme.md` lists the packet's files without the log (outside Files). The example
  Study's size and time.
- 2026-12-26. **For ticket 30: what the Copilot files should say.** `copilot/` is unchanged. 45 has the page and the Copilot file on the log.
  - `packet/run-log.csv` has a row for each decision a run logs, and `run-log-actions.csv` what each action and parameter means. The
    packet's `README.md` says how to read them. Only explore logs the choices inside its steps: for another Workflow, say that the log
    doesn't hold the answer, and look in the Report.
  - A model's name in the log is its identifier, such as `order_value-ols-searched-1`: the leaderboard's `model_id`, the Model card's
    `model_id` and the Replay script's name. Its row's `weight_files` names its weights.
  - "full" is every Predictor offered. The search's own lists have longer names, such as "full without rote features".
  - Read the row that no later row `replaces`. `answer` "yes" on a leakage check says that it ran, not that it found one.
  - The log can hold levels of a category and what a person typed. Read it before sharing it.
- 2026-12-26. **Tests.** `near` picks 139 files, `test_predictions.py` among them, which this phase may not run. So its other 138 were named by
  hand, with seven it leaves out: `test_records.py`, `test_checkpoints.py`, `test_steps_explore.py`, `test_report_explore.py`,
  `test_report_prepare.py`, `test_code_audit.py` and `test_build_workflow.py`. 10 tests failed. 9 were this phase's (a test's helper
  that calls `_log_column`, a stand-in without a new method, and a file the new `near` test named wrongly), mended and passed when
  run again. `test_links.py`'s timing (`test_reading_a_link_scales_with_the_rows`) passed alone.

- 2026-12-26, maintainer. The [byte check](../../byte-check/b0cc4985-b5377268.md) finds 215 of 3,196 files different: the new log,
  dictionary and `README.md` in each packet, `model_id` in the Leaderboards and Model cards, two fields in the profiles, and
  the files that list them. No score, setting or estimate moved. The example's plain explore run writes 282 rows (262 KB), its
  searched run 377 (327 KB).
- 2026-12-26, maintainer, merging with 32. The README names the log, `phased-build.js` reads folders inside `eda_helper/`, and a
  loop over two columns in `steps_explore_run_log.py` now reads the table's records, as `test_row_loops.py` asks.

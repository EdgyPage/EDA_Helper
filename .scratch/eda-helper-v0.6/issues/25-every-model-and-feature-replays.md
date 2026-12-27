# 25: Every model and feature gets a Replay script

Type: task
Status: resolved
Blocked by: 17, 22, 24

## What to build

[D06](../decisions.md#d06---which-models), [D08](../decisions.md#d08---reproduction-has-no-failure-option).
[07](../research/07-can-every-model-replay.md) replayed all 25 models and 30 feature kinds; its scripts are the worked
examples, on its research branch.

- Each kind of model, feature, fill and join is one more function that a recipe can name ([D26](../decisions.md#d26---a-script-is-built-from-a-recipe-and-checked-here)).
- Every model on a shown Leaderboard or scored on Confirmation gets one, and any other by name.
- Models with the Toolbox's own fitting carry a short copy of that code. A test holds the copy to the original.
- Features, fills, interactions, class balance and columns joined from another Node are written only where the model
  reads them.
- Each one starts from the Clean dataset where a Raw data file is gone (D22), columns joined from another Node included.
- Cox has no Confirmation score: its script says so and checks Validation.
- Expect 400 to 600 lines a script.

## Files

24's modules and functions, tests.

## Done when

- A test replays every model and every feature kind on the example Study, without the Toolbox, and passes.
- A model or feature with no function fails the test, so none can be added without one.
- **Made to break it, since no run checks a script later:** the same on at least 40 synthetic Studies that vary the Target's
  type, missing values, odd column names and levels (quotes, accents, line breaks), dates, constant columns, few rows and
  settings drawn from the search. Every script matches, on Windows and Linux, at both library sets.

## Comments

- 2026-12-25, from 21. This ticket saves the rows that a time-to-event model or a Bayesian network read, which
  21's `rows.csv` doesn't mark: a time to event has no `models_read:` column, and a Bayesian network may read other rows.
- 2026-12-25, from 24. **A timestamp column that mixes times with and without a zone:** pandas gives a time without a zone
  the zone of the row before it, in prepare too. A Replay script reads each different text once, in another order, so
  its times can differ from prepare's. This ticket reads such a column as prepare does, with a test that mixes the two.
- 2026-12-25, from 24. **What gets no script yet,** by `replay_recipe.reason_without_script_of`:
  - Models: every kind but the shallow tree. Of shallow trees, one of a Target that isn't a number, one whose settings
    the search chose, one that reads interactions, and any where missing numbers were filled.
  - Data: Raw data that went through a Cleaning script, and a Clean dataset prepared before 0.6.
  - Columns: free text, and any column prepare changed or made in another way than reading it as its type (a transform,
    days since the first date, a group average, one joined from another Node), or whose levels explore cut to the
    largest. A date's day of the week is made.
  - Features: every kind but those in `_FEATURE_STEPS`: month, quarter, week of year, weekend, frequency encoding,
    ordered codes, threshold indicators and quantile bins; and any of these made from a filled column.

- 2026-12-25, maintainer. A script is two files, a short one to read and its functions beside it:
  [D30](../decisions.md#d30---a-replay-script-is-two-files).
- 2026-12-25, maintainer. **Built in two parts, one after the other, each through every phase.**
  - **Part 1, the models:** every kind of model explore fits, for every Target type, on the columns and features 24
    already covers, plain and searched settings alike, class balance included. With it, the rows a time-to-event model
    and a Bayesian network read.
  - **Part 2, the columns:** every other feature kind, fill, interaction, reduced or blanket list and Cleaning script,
    timestamps with mixed zones, and columns joined from another dataset (17's `links.py`). The synthetic Studies made
    to break it come with this part, on 43's generator if it is in. Added 2026-12-25, after part 1: the class balances
    `balanced` and `rare_class_sample`, which no script can fit yet, and the three models of the tests' run that read
    interactions (`order_value` and `items` by `linear_svr`, `late` by `logit`).
  - **The build now under way is part 1 alone.** Leave the ticket's Status `open` at its end, and say in the Report why
    a model waits for part 2, as 24 does now. The finish commits with the Status still open.
- The script's shape is 24's: `make_again` first, short, in numbered steps an analyst can follow, with the working
  functions below it. A script holds only the functions its own model needs. Where `model_weights.py` or the Toolbox's
  own fitting already has the code, copy its text by the builder and hold the copy to the original by a test; never
  write a second version by hand.
- **Tests phase, part 1.** `tests/toolbox/test_replay_models.py` (new; its docstring states the shapes) tests what one
  explore run leaves in its Data packet, a seam ticket 24 set: `replay/<model>.json` and `.py`, run without the Toolbox,
  `rows.csv`, and the Report's reasons. One made Study of 1,200 orders has a Target of each type, and every kind of model
  fitted plain and again as the search does. A kind added to the Model library with no script fails it.
  - It starts its Python through `test_replay_script.py`'s `fresh_python`, so it needs no `ALLOWED` entry of its own.
  - The file takes about 5 minutes, nearly all in the one explore run, so its time belongs in `tests/file_seconds.json` once
    its tests pass. Nothing outside Files was edited.
- **For the implement phase.**
  - Choices the tests made: a class's score has a `class` in the recipe and the result; `rows.csv` gains
    `models_read:<target>` for a time to event and `models_read:<target>:bayesian_network`; and every model with a Model card
    gets a script, which is how "any other by name" is met, since no function to ask for one is named anywhere.
  - **Ticket 24's shallow tree script already mismatches in this run,** for two causes. A Bayesian network narrows every
    model's scored rows to those both read (216 to 211 of `order_value`'s Validation rows); with those rows left out by hand,
    `items`'s script matched. `order_value`'s still didn't: its plain list lost `distance_km` and `site` to accepted
    `leave_out:` Proposals, but its list with interactions reads both, so rows that miss a distance were left out of every
    model. `ReplayedModel.predictors` skips that list. `rows.csv`'s `models_read:` marks may be the simpler thing to read.
  - A time to event's models have a baseline on the Leaderboard with no Model card. It gets a script too.
  - Cox and its baseline are fitted on rows the Split left out: 706 Training rows here, where 595 aren't left out. The script
    must repeat that to match. Whether it is right is for the maintainer; it is in `steps_explore_model_time_to_event.py`,
    outside Files.
  - "balanced" class weights can't be reached: the search says it can't fit that pin. So no test asks for them.
  - Not tested: a "rare class sample", which needs more Training rows than the Study has, and the newest libraries, which CI runs.
- **Implement phase, part 1.** Every kind of model gets a script (`replay_recipe._FITS`). In the tests' run, 114 scripts match
  and three models wait, each reading interactions.
  - The builder now finds for itself what a step reads, in turn, in any Toolbox module: the functions, classes, constants and
    imports. So the Toolbox's own fits (least squares, the weighted passes, Huber, quantiles, the ordered Logit, Cox's terms,
    SMOTE, kNN's scaling and components, Harrell's C) are copied letter for letter. It refuses two different things of one name.
  - A script finds its rows by `rows.csv`'s marks, so it reads only its own model's columns, and a model waits for part 2 only
    for what it reads itself. A mark leaves out the rows a Bayesian network's scoring left out, on Validation and Confirmation.
  - Choices: a whole Target's score is given once, not on each class's row. The recipe is version 2. A model the run gives no
    score has no script, and the Report says so. "balanced" and "rare class sample" weights have none either.
  - **Longer than the 400 to 600 lines expected:** 710 to 1,795. The published scores of a Target of classes and the copied
    fits take most of it.
  - Outside Files: `report_publish.py` and `steps_explore_model_time_to_event.py` write the new marks. `augmentation.py`'s
    `_batch_rows_of` is now `_rows_in_bytes`, since `reduction.py` has another function of that name and one script can need both.
    `docs/guide/replay-script.md` said that only a shallow tree has a script, and the Report holds that text; `guide.html` is
    built again from it.
- **Two files, by [D30](../decisions.md#d30---a-replay-script-is-two-files).** The user, on reading the first one: "make it two
  separate files so the script is legible". Every Replay script is now the script and its functions file. The notes above
  that say "a script holds" a function mean the functions file.
  - **Lengths, over the 114 scripts of the tests' run:** the script is 108 to 214 lines (the baseline of the time until an
    event; `late`'s searched Logit), the functions file 623 to 1,608 (the same two).
  - The functions file is `order_value__shallow_tree__full_functions.py`, with two underscores where the script's name has a
    `-`. With one, `x-ordered_logit-full` and `x_ordered-logit-full` would share a file. A name that is too long, or that isn't
    plain words, ends in a hash of it (`replay_script.functions_module_of`).
  - `write_script` returns both paths. A long text, such as a Raw data file's hash, is written on a line of its own in
    brackets, so no line of a script passes 96.
  - Without the functions file Python's own message names it (D30). The script's opening and the packet's README say why.
  - Running a script now leaves a `__pycache__` folder in `replay/`, which can hold the path it ran in. The README says to
    delete it before sharing the packet. `report_publish._refresh_packet` clears it, since its cleanup would have failed on
    a folder.
  - The tests start a script with its own folder on Python's path, as `python <script>` does. New ones hold the threads set
    before numpy, the names, the missing file, the width, and that a script is its steps and one call.
  - Outside Files: `CONTEXT.md` (Functions file is a new word), `CHANGES.md`, `docs/main-readme.md`, the guide entry and
    `guide.html`, `report_publish.py`.
- **Fix phase, part 1.** Outside Files: `test_predictions_time_text_place.py` finds Cox's card in the packet's `model-card/`,
  since `replay/` now holds a recipe whose name also ends in `cox-full.json`. `test_kept_fits.py`'s timing of twice the
  fits failed once at 2.51 times (bound 2.5). Run alone five times it was 1.64 to 2.08, and this ticket changes neither
  `suite_models.py` nor `steps_explore_model_rows.py`, which it times, so nothing was changed for it.
- **Review fixes, part 1.**
  - Fixed: the scripts' samples are `cache.stated_sample`'s, and their large misses are measured from `segments.p90_miss_of`.
    One step, `follow_units`, takes the place of `follow_dates` and `follow_days`, and calls `survival.durations_of` and
    `complete_follow_up_of`. Every copy is letter for letter, so the functions files are now 816 to 1,703 lines (from 623 to
    1,608). The scripts stay at 108 to 214.
  - Fixed: the names (`made_predictors`, `_REPEATS_LEFT_OUT`, the `_..._steps_builder` functions, the masks `is_read` and
    `is_read_by_baseline`), the hints of `make_again`, and each `value or default` in `ReplayedModel`.
  - Fixed: `_rows_models_read` narrows rows with `_shared_scoring_rows`, as the models and Confirmation steps do. Its own copy
    left out every Validation row where the network shared none with the other models. The run skips the network there and
    keeps the others' rows, so their mark now does too, with a test.
  - Declined: that it tells from a count whether Confirmation was narrowed. No Artifact records that, and recording it changes
    `steps_explore_confirmation.py`'s output. A narrowing that removes no row gives the same count and the same marks.
  - Declined: `class_scores_of` as a second statement of a large miss. It takes its cut-off from `p90_miss_of`, and
    `large_misses_of` reads no weights, which these scores need.
  - **What publishing reads again, measured** (`test_the_rows_a_mark_reads_again_scale_with_the_rows`, marked `scaling`; run by
    `pytest --full -n 0 -rP` on its node id). For each time to event it reads the follow-up once, and for each Target with a
    graph the graph's rows once. Neither fits a model. From 250,000 to 500,000 rows, with two number Predictors and a Unit
    key, on Windows: the follow-up took 1.70 times as long and peaked at 48 then 97 MB (193 bytes a row), and the graph's
    rows 2.13 times and 32 then 65 MB (130 bytes a row). The bounds are 2.5 times and 256 bytes a row. More Predictors
    were not measured. `_rows_models_read` now holds the models' rows and the graph's rows together, whose joint peak was
    not measured either.
- **Wording phase, part 1.** The beginner reader's report is [reports/25-beginner-reader.md](../reports/25-beginner-reader.md)
  (its absolute path written as `<user folder>`, as git holds none).
  - **Fixed, wording only.** Stops 3 (the functions that define the scores are named), 4 (what `parts` is, and that only
    some models are checked on Confirmation), 5, 6, 7 (when a column is left out, not which one), 8 to 11, 14 to 18. For 18,
    `report_result` now prints its "every class" heading over the first block too. Outside Files: the guide entry, and
    `guide.html` built again.
  - **Not changed.** Stop 13: a test of the tests phase holds one sentence for each model. Stop 19 asks for nothing.
  - **For the user,** as each would change what a sentence claims: stops 1, 2 and 12, and the five sentences the report says
    claim too much.
- **Finish phase, part 1.** Status stays `open` for part 2, as the maintainer's note above says. Outside Files:
  `tests/file_seconds.json` gains `test_replay_models.py`'s time, 660 seconds with `--full` on Windows, its two scaling tests
  included (559 of them the one explore run, longer than the 5 minutes noted above); `decisions.md` holds D30.
- 2026-12-25. **The maintainer's answers after part 1.**
  - **The fault, mended:** the models of a time to event read every Training and Validation row by its part alone. No doc,
    decision, ticket or commit message gives a reason: 0.4's ticket 26 says only "Training and Validation rows only". They now
    read the rows through `clean_dataset.rows_in_parts`, as the other models do, and `follow_units` in a script does too.
  - **How the marks fall within a Unit.** A mark is a row's, not a Unit's. (1) A buffer marks rows by their date, or by the
    Unit's first date where the Unit is placed whole, so a long-lived Unit can lose some rows and keep others. (2) Under
    `hold_out_units`, a Unit belongs to one part and only its rows in another part's time are marked; where a column
    names the parts, a Unit with any held-out row has its Training rows marked. Before, a Unit was
    followed from its first row, marked or not, so in (2) one held out for Validation could be fitted on in Training. Now it
    is followed from its first unmarked row, which in (2) is never in Training if the Unit is held out. A Unit whose rows are all marked is not
    followed. Where dates give the time, the last date that censors is the last of the rows read.
  - **The made Study's Harrell's C** (`test_replay_models.py`, Cox on the full list, one row an order): 0.5865
    (0.5365 to 0.6383) before, fitted on 706 Training rows, and 0.5889 (0.5382 to 0.6410) after, on 595. Both score the
    same 223 Validation rows, so the difference is from the fit alone. The baseline is 0.5 both times.
  - **Every other reader of the part column in `eda_helper/`:**

    | Reader | Verdict |
    |---|---|
    | A time to event's Segments, on Validation and Confirmation (`steps_explore_segments.py`) | The same fault. Mended |
    | The Run plan's leakage audit, which fits on Training and scores on Validation (`run_plan.py`, `leakage.py`) | The same fault. Mended |
    | The Run plan's detectable difference and Validation floors, from the same two masks | The same fault. Mended with it |
    | The effects check for a date after the outcome, from the same mask | Reads only unmarked Training rows now. It counts rows and scores nothing |
    | The Run plan's count of features and its Markov blanket | Right already |
    | Models, search, screens, interactions, kept fits, fills, conformal intervals (`suite_models.model_rows_of`) | Right already |
    | Confirmation of every other Target, predictions and refits from a Model card | Right already |
    | Bayesian network, effects' Unit table (a marked row has part -1) | Right already |
    | Explore's grid, distributions, features, control charts, drift, unusual rows, Target by part | Right already |
    | Describe, and periods' Leads | Right already |
    | `rows.csv`'s marks for a time to event (`followed_rows_mark_of`) | Follows the models, so mended with them |
    | Periods' week by week grid (`steps_periods._grid_artifact`) | Counts marked Validation rows, fits nothing. Left: its caption says Leads are measured on those rows, and they are measured on fewer |
    | Graph requests of a Run file with no `analysis` section, as older ones are (`report_figures.py`) | Draws marked rows, fits nothing. Left |
    | The cost estimate's row counts, the Split's own tables, the older forward Split's date ranges, `to_csv`, the exposure record | Counts, dates or copies, or right already. Left |

  - **Item 3** had its names already, from the wording phase. The functions file now names only those it holds.
  - **Item 6:** the Model card in the Report and the packet's `README.md` now give the reason too, for each model that reads
    interactions or has either class balance. A packet with no script at all gets a README when a model waits.
  - Outside Files: `steps_explore_segments.py`, `run_plan.py`, `leakage.py`, `report_explore_cards.py`, `CHANGES.md`,
    `docs/main-readme.md`, `docs/guide/cox.md`, `docs/guide/replay-script.md` and `guide.html`. The test that held the old
    rule, `test_the_rows_file_marks_the_rows_a_time_to_event_s_models_read`, now holds the mended one, by the
    maintainer's answer.
- 2026-12-25. **Each sentence changed for a reader.**

  | Where | Before | After |
  |---|---|---|
  | A Bayesian network's script, its fit | Nothing said why | "This is the Bayesian network of the graph you drew or accepted (causal-graph-1). It fits each column of the graph by a regression of its own, on the columns of the Nodes with an arrow into that column's Node. Predicting the Target takes only the Target's own regression, so this script fits that one alone, and its Predictors come from that graph, not from the lists the run's other models read." |
  | Functions file, above `PUBLISHED` | "The function below that works a score out says what it is: `number_scores_of`, `follow_up_scores_of`, or for classes `class_scores_of` and `every_class_scores_of`." | "The docstring that says what each score is: `number_scores_of`, below.", with the names that file holds |
  | The reason, a column prepare changed | "it needs X, which EDA Helper changed after reading it, in a way a script can't repeat yet" | "it needs X, which a script can't make yet: " and the change in the Lineage's words, the levels it was read with, its type, or that it came after prepare |
  | The reason, a class balance | "a script can't fit logit yet with the class balance balanced" | "its Training rows were weighted so that each class counts alike (the class balance 'balanced'), which a script can't do yet", or "it was fitted on every row of the rare classes and a weighted sample of the others (the class balance 'rare_class_sample'), ..." |
  | Model card | Nothing | "This model has no Replay script yet, because it reads interactions." |
  | Packet's README | Nothing on models with no script | "## Models with no Replay script yet", with a line for each |
  | Guide entry | "Read it to see every step behind a number, or run it to check the number." | "Read it to see how a score was made from the Raw data once the run had chosen its model, or run it to check the score. It leaves out how the run chose, as "What it can't tell you" says." |
  | Guide entry, no script | "such as when it reads interactions or a kind of Predictor the script can't make yet" | "such as when it reads interactions, or a kind of Predictor or a weighting of the classes that a script can't make yet. The packet's `README.md` lists those models too." |
  | The baseline's fit | "It reads no Predictor: a model worth using does better." | "It reads no Predictor. The run measures its other models against it." |
  | kNN on components | "With this many columns every row is about as far as any other, so distances are measured on a few mixes of them." | "The more columns a distance adds up, the less it can tell near rows from far ones. So past 15 columns, with one for each number and for each level of a category but its first, distances are measured on a few mixes of them." |
  | Added rows of rarer classes | "so the fit doesn't look past them" | "until the fit reads as many of each class as of the largest" |
  | Scoring step | "Score the predictions, and how far each score could move with other rows." | "Score the predictions. A score's `_low` and `_high` are the ends of its interval: how far it moves when the rows scored are drawn again at random, a whole Unit at a time. The model isn't fitted again, so an interval doesn't show what other Training rows would change." |
  | `CHANGES.md`, `docs/main-readme.md` | The models of a time to event "also read rows the Split left out" | Gone. `CHANGES.md` has two new entries, on those models and on the Run plan's checks |
  | Guide entry on Cox | Nothing | "Neither the fit nor the score reads a row the Split left out, and a Unit with several rows is followed from the first the Split kept." |

- 2026-12-25. **For ticket 44: what a recipe holds today, and where each value comes from.** `replay_recipe.recipe_of` makes it
  when the Report is published, from the steps' saved results, never from a log.

  | In the recipe | Comes from |
  |---|---|
  | `model` | The Model card's id. The baseline of a time to event has no card, so its row of the scores table |
  | `versions` | The run's saved software versions (`packet/versions.json`) |
  | `published` | The tables `model-scores` and `confirmation-scores` of the Target, each finite score |
  | `read_split`: sources, `clean_dataset`, `left_out`, `weighted` | What prepare saved in the Clean dataset's `profile.json`, its folder's name where the run read several, and its `columns.json` |
  | `read_split`: `read_by`, `baseline_read_by` | Made from the Target's and model's names. The marks themselves are in `rows.csv`, made again at publishing by reading the models' rows a second time. **No step saves which rows a model read** |
  | `read_columns`: hashes, each column's type, format, missing markers and levels | `profile.json`, as the Decisions kept them |
  | `add_day_of_week` | The Lineage's `decision_id`, which starts with the Proposal's id. The date's name is cut from that text |
  | Every other `add_...` | `features` in the models step's record (`setup`): kind, name, sources and parameters. The bins' edges are not copied: the script works them out again from their number |
  | `prepare_rows`, `follow_units`: Target, its type, Unit key, types, start and end | Explore's profile of the Target |
  | `prepare_rows`: `unpooled`, `features` | Worked out from `setup`: which features are quantile bins, and whether the run made any Predictor |
  | `predictors`, in order | The Model card. `made_predictors` are those `setup` lists as features |
  | `balance_classes`: `method` | The Model card's `weights` |
  | A fit's own settings | The Model card's `settings`, with `kernel_columns` and `neighbour_space` where the fit changed or chose something |
  | `sample_rows` | `setup`'s copy of the Run file's `suite.settings`, else the default |
  | `folds`, `leaf_rows`, `leaf_share`, `quantile`, `neighbours` of SMOTE, `miss_weight` and `epsilon` of the kernel SVM, `working_bytes`, `seed` | Constants of the Toolbox, read when the Report is published. **No step saves them**, so a Report made again by a later version could give other values |
  | `note` | Written by `replay_recipe`, with the graph's version from `setup` |
  | `score_...`: `resamples`, `interval_ends`, `parts` | Worked out from the Run file's confidence level, and from which parts `published` has |

  The reasons for no script come from the card (interactions, class balance), `setup` (fills, features), the profile (levels cut),
  the Lineage (changes, in its own words) and the saved Cleaning scripts. A log would need the rows, the constants and the
  order of the steps, which today is fixed in `_data_steps_of`.
- 2026-12-25. **For ticket 30: what the Copilot files should say.** `copilot/` is unchanged.
  - An explore run writes a Replay script for most models: `packet/replay/<model>.py`, and beside it the file it takes its functions from.
    Read the first. Keep the two together, and run the first with `python`, giving the Study's folder if the packet was moved.
  - It checks that the published scores follow from the data and the run's choices. It doesn't say the choices were good, and it
    doesn't repeat the search. How to read its last line: "matches", "doesn't match", "Not reproduced".
  - A model with no script has a reason in the Report, on its Model card where the card gives it, and in the packet's `README.md`. Never write
    one by hand to fill the gap: say the reason. Today's reasons include interactions, class balances `balanced` and
    `rare_class_sample`, filled numbers, a Cleaning script, and columns prepare made. Part 2 shortens this list, so write it after.
  - A Bayesian network's script fits one ordinary regression, on the columns the graph points at the Target. That is right.
  - A model of a time to event has no Confirmation score. Its numbers can differ from 0.5's, since it no longer reads rows the Split
    left out. The Run plan's leave-out Proposals can differ for the same reason.
- 2026-12-25. **Checks of the answers.** `test_replay_models.py` with `--full` passes, its two scaling tests included, and
  `run_tests.py near 099a268a` passed but for the standard's line widths and one function's branches, since mended; the
  standard's test then passed. New tests change the values of rows the Split left out and find the fit, the score, the
  Segments, the leakage audit and the detectable difference unmoved. A second reader has not read the changed sentences.

- 2026-12-25, maintainer. The [byte check](../../byte-check/7d8d8ead-18d72164.md) of part 1 finds 124 of 3,152 files different.
  90 are Replay scripts and their files. No fit or score moved in these runs, which hold no time to event. The Run plan's
  smallest shift it would find moves for every Target, since it counted rows the Split left out: order_value's from 21.38 to
  21.05, late's from 0.0398 to 0.0400. Part 1 is merged; part 2 waits for 44.
- 2026-12-25, maintainer. **For ticket 30:** the periods Workflow's week-by-week grid counts marked Validation rows, and
  its caption says that Leads are measured on them. Mend the count or the caption.
- 2026-12-26, from 44, by the maintainer's answer. **The run log waits for this ticket's choices.** Today prepare's log holds
  Proposals, answers, changed columns, Cleaning scripts and the opening of Confirmation, and not the choices inside prepare's
  steps, which are part 2's: the fills, the types, the Split, the columns and rows left out, and what a Cleaning script did.
  Record each with `run_log.record_action(result.log_rows, "<action>", ...)` in the step that makes it, with a new action in
  `run_log/actions.py` where none fits. A script's recipe is then made from those rows. Take what is logged out of `_NOT_LOGGED`
  there, which the packet's README prints, and out of **Run log** in `CONTEXT.md` and "A log of decisions" in `CHANGES.md`.

- 2026-12-26, maintainer. **Part 2 is built in two halves, each through every phase,** since 44 is merged and 18 isn't yet.
  - **2a, what explore makes, is the build now under way:** every feature kind explore makes, every fill, interactions,
    reduced and blanket lists, and the class balances `balanced` and `rare_class_sample`. Each is made again from the log
    alone, by `recipe_from_log`; where the log lacks something, the step that chose it logs it, by `run_log.record_action`.
    With it: after 2a no model of the tests' run lacks a script but for a column that 2b makes.
  - **2b, what comes before explore:** columns prepare changed or made, its own choices in the log (fills, types, the Split, the
    columns and rows left out), Cleaning scripts, timestamps with mixed zones, columns joined from another dataset and 18's
    summaries, and the 40 made Studies meant to break it.
  - **2a finishes with the ticket's Status still `open`.** Say in the Report why a model waits for 2b, as now.
- For 2a: a script stays short to read. A feature is one line of the script that names what it makes, with its working function in
  the functions file, copied from the Toolbox's own code by the builder and held to it by a test. A script holds only
  what its own model reads.
- For 2a: what a feature learned on Training (bins, means of groups, splines' knots, fills) is learned again by the script from
  the Training rows, as the Toolbox does, and not read from the log, so that the script shows how it was made.
- For 2a: the Replay tests' one explore run must hold every feature kind, fill and balance, on the shapes of
  `tests/toolbox/shaped_studies.py` where that is simple. Keep its time near today's 13 minutes; say what it is.
- **Tests phase, part 2a.** `tests/toolbox/test_replay_models.py`, at part 1's seam (what one explore run leaves in its Data
  packet), and `test_replay_functions.py`, at `replay_functions.balance_classes` and `cleaned_raw_columns`. The run now has a
  second dataset, customers' visits (`tests/toolbox/replayed_visits.py`, new), whose Target `cost` reads a Predictor of every
  kind in `features.FEATURE_CATALOG`, each fill a Run file can name, and an interaction of each operation explore fits on
  Training rows. One of its models is pinned to the Markov blanket's list and one to the reduced list. A kind added to the
  catalog fails until a script makes it.
  - The run and its scripts took 431 seconds, on a machine that other work was using, when only a few scripts could be made.
    Measure it again once they all are, for `tests/file_seconds.json`.
  - All but the tests of what already works fail, since the scripts are missing or `balance_classes` adds rows for the two
    weighted balances. No test has seen a visits' script but the baseline's, so what follows that point hasn't run.
- **For the implement phase, 2a.**
  - **No run can fit `balanced` or `rare_class_sample`:** the search offers neither, a pin to one warns and keeps the plain fit,
    and `model_cards._class_balanced_rows` would drop their weights. So the one run can't hold them. The tests hold the step
    to `augmentation.training_fit_of`: the rows read, and their weights as `fit_weight`, a name these tests chose, kept apart
    from the scores' `weight`. A Logit on the weighted rows must be the one on repeated rows, up to its constant. How the
    chances are then put back on the real shares (`PriorShift`, or a sigmoid from folds) is not pinned: no run does it.
    An `iterative` fill can't be reached either, and has no test.
  - The visits' Raw data has free text, latitudes and longitudes, which a script must now read. Its holidays and sites are the
    Study's own files.
  - Tests ask that a recipe's steps hold no number a feature or fill learned on Training, that a feature with one column is
    one call in `make_again` that names it, and that a script names only the visits' columns its own model needs.
  - Every orders model that reads explore's features now reads the holidays too, so all of those wait until a script makes
    that feature.
  - Left as 2b's: a category cut to its top levels, since prepare's Proposal decides it, and a `ratio`, `difference`, `product`
    or `sum` that prepare makes as a column.
  - Two tests of part 1 that held "reads interactions" and the class balances as reasons are replaced, since 2a ends both.
- **Implement phase, part 2a.** Every feature kind, fill and interaction explore makes is one step of a script
  (`replay_recipe._FEATURE_STEPS`, `_INTERACTION_STEPS`), and what it learned is learned again on Training. All 139 models of the
  tests' run have a script, and all match. The run and its scripts took 454 seconds.
  - **Lengths:** a script is 112 to 541 lines and a functions file 826 to 2,864. The longest lists some 70 Predictors three times.
  - **In the log:** `feature_made` gains `names` and more `settings` (the holidays, sites, stop words, cuts, clusters, words asked
    for, and the Unit), and `interaction_made` is a new action. Holidays and sites are written into the script, so it doesn't read
    those files again. A declined day of the week no longer counts as the date's own source.
  - **`balanced` and `rare_class_sample`:** the weights reach the fit of OLS, Logit, naive Bayes, the shallow tree, boosting and
    the forest. The other models say that a script can't do it for them yet. The chances of a `balanced` fit aren't put back on the
    real shares of the classes, and the step's function says so: no run makes such a fit to compare with.
  - A feature learned by Unit has no script where prepare kept a row's copies as one Unit, which only the Split's saved file tells
    (it has one since the review fixes below).
  - **Changed in the tests phase's work, setup only:** 37 holidays for 3, since with 3 the run itself couldn't fit Logit or QDA for
    `late` and `carrier`; the searched Logit reads no features, since the run can't fit SMOTE's rows with an ordered code beside
    its category; and the class weights' test gives `distance_km` its type, without which its reason is that it isn't in the data.
  - New tests hold what no run reaches: interactions the search adds, a rule on pooled levels, and the mean Target of each class.
  - Outside Files: `steps_explore_run_log.py`, `run_log/actions.py` and `run_log/log.py` log and follow what a script needs;
    `features._spline_basis` takes its batch size, so a script needn't copy how free memory is read; the guide entry and
    `guide.html`; and `CHANGES.md`, where a merge had left the Replay entry twice, one of them cut short.
- **Review fixes, part 2a.**
  - Fixed: a product the search added learns its middle values, the Training medians before any fill, in the script
    (`add_centered_product`), and the log no longer holds them. A product of the Run file keeps its `centers`, which that run was
    given, those of an accepted Proposal among them.
  - Fixed: a feature learned by Unit where prepare kept a row's copies as one Unit now has a script. `rows.csv` gains
    `split_unit:<target>`, a number for each Unit, only in that case. Outside Files: `report_publish.py` writes it, since only the
    Split's saved file tells these Units, and `docs/main-readme.md` and `CHANGES.md` say so.
  - Fixed: `cache.exact_quantiles` and `features._bin_numbers` in the features' steps, `fit_weighted_line` for the weighted fit
    both lines had, `log.names_behind` for the three walks back through a Predictor's columns, `MISSING_LEVEL_FILL`, `OVERSAMPLING`,
    the boolean and the comparison in the log's step, the condition of `fills_read`, and the names.
  - Fixed, found on the way: a model of a Target of classes that both balances them and reads a bag of words would have stopped
    its Report, since `streamed_fits` and `text_features` each had a `SAMPLE_ROWS`. The second is now `TEXT_SAMPLE_ROWS`. Outside
    Files: `text_features.py`, its caller `steps_describe.py`, and the three tests that name it. A new test puts every step's code
    in one functions file.
  - **For the maintainer, an exception to "learned again":** a tree rule's thresholds and levels are given to the script, and its
    comment says so. The screen fits trees to every pair and picks among their rules, so finding them again is the search, which no
    script repeats.
  - Declined: scripts that call `fit_features` and `apply_feature`. The functions file would hold the whole catalog's code for one
    feature. The steps call the same quantiles, bins and splines, and a new test holds the missing mark, clipping, bins and splines
    to those two functions.
  - Declined: a spline batch sized from free memory. A script would have to copy how each system's memory is read. 100,000 rows of
    six terms work in under 20 MB, and the fits and predictions of a script read as many at a time.
  - Declined: class weights for the other models, and a `balanced` fit's chances put back on the real shares. No run makes such a
    fit, and no code of the Toolbox does either in a model's fit, so there is nothing to copy or to match. **Owed by the ticket that
    first lets a run make one,** with its script. The Report gives the reason until then.
  - Answered, the tests' changed setups: the run itself can't fit the searched Logit on SMOTE's rows with those features, so no
    script could be compared. The plain Logit still reads the features.
- **Wording phase, part 2a.** The beginner reader's report is the second in
  [reports/25-beginner-reader.md](../reports/25-beginner-reader.md), after part 1's, which is kept.
  - **Fixed, wording only.** Stops 2 (what `fill` gives, and that it changes only what the step reads), 3 (what `unit` and
    `split_unit` are), 4 (what `left`, `missing_left` and `known_codes` say), 5 (a run of digits, and `most_terms`), 6 (an empty
    `cuts`), 7, 8 (`smote_nc` is named), 9, 10 (an example), 11 (an example, and what reads the column), 12, 13, 15, 18 and 19.
    Outside Files: `run_log/actions.py`, `CHANGES.md`, `docs/main-readme.md`, the guide entry, and `guide.html` built again.
  - **Not changed.** Stops 14, 16 and 17 are about names and the script's shape, not a sentence.
  - **For the user,** as each would change what a sentence claims: stop 1, the rest of stops 2 to 5, and the six sentences the report
    says claim too much.
- **Finish phase, part 2a.** Status stays `open` for 2b, as the maintainer's note above says. `tests/file_seconds.json` still has
  part 1's 660 seconds for `test_replay_models.py`: 2a's run with its scripts took 454, and the whole file wasn't timed again.
- 2026-12-26, builder. **The maintainer's answers on part 2a, done.** Status stays `open` for 2b.
  - **A tree rule's thresholds are given, and its step says from where:** the run's search, on Training rows, or the Run file. A
    rule accepted from an earlier run's Proposal is the Run file's.
  - **Joined categories are two steps,** `add_combined` and `add_combined_means`, so a script holds and explains only its own
    case. The log's `interaction_made` says which (`is_target_mean`). `suite_transforms._combined_of` is split so both call it.
    The levels case was wrong too: only the 15 commonest pairs are a level each.
  - **`was_missing` was really made twice,** the same column by the feature and by the fill. The feature makes it, and the fill is
    called with `mark=False`.
  - **A step's comment now holds only the cases of its own calls** (`_Step.cases`), and steps in a row share a number only where
    their notes are alike.
  - **`balanced` and `rare_class_sample` are taken out of the scripts.** The one setting that names them is `suite.pin`'s
    `weights`. `_search_rows_of` offers the search `none` and the oversampling methods in `suite.add`, so `_pinned_choices_of`
    warns and keeps the plain fit's choice, whatever the data. No other setting reaches them, so no run could make such a fit,
    and the steps, their weighted fits and their three tests were dead. The one run now pins a model to each and holds the
    warning and the plain fit. A balance the search is given later has no script, and the reason names it.
  - **Found on the way, mended:** a slope by level past 9 levels makes `<name>_other`, which the Model card didn't list as made by
    the interaction, so its model would have waited for 2b with a wrong reason (`model_cards._interactions_read`).
  - **Two guide entries said that the search can try the two weighted balances.** They now say that no run fits one yet.
  - **For the user, not mended:** `suite.fit_weights: "stratum"` passes every check and nothing in explore reads it, so it does
    nothing and says nothing. The Dashboard, `run_file`'s text and `copilot/08-choosing-models.md` promise its effect. The
    Dashboard's example of a pin names `"balanced"`, and `copilot/20-the-guided-search.md` lists both weighted balances, with no word
    that the run keeps the plain fit. Fitting them needs every fit to read row weights, so it is a ticket of its own, or the
    options come out.
  - Outside Files: `model_cards.py`, `suite_transforms.py`, `interactions.py` and `run_file.py` (the name `COMBINED`),
    `steps_explore_run_log.py`, `run_log/actions.py`, `CHANGES.md`, three guide entries and `guide.html`.

  - **`tests/file_seconds.json`:** `test_replay_models.py` with `--full` took 486 seconds in one process, its scaling tests left
    out, on a machine that other work was using. All its tests pass, and all 142 scripts match.

  **Scaling, on this machine while other work ran.** The bound is 2.5 times for twice the size.

  | Step of the run | Twice what | Growth |
  |---|---|---|
  | Reading the log for the recipes, new test | models, 500 to 1,000 | 1.98 |
  | The same before this change, which read every model's rows for each | models, 216 to 432 | 3.4 (now 2.0) |
  | Recipes from the visits' own log | models, 27 to 54 and on to 216 | 2.3, then 2.7 and 1.9 |
  | The log rows of columns, features and interactions | models, 27 to 216 | 0.007 to 0.011 s in all, 91 rows each time |
  | `units_with_copies_of` (`split_unit`), new test | rows, 250,000 to 500,000 | 2.34, and 74 bytes a row at its peak |
  | A time to event's mark in `rows.csv` | rows, 250,000 to 500,000 | 1.37 |
  | A Bayesian network's mark in `rows.csv` | rows, 250,000 to 500,000 | 1.95 |
  | The log's rows added and followed | rows of the log, 1,000 to 2,000 | 2.26 |

  Writing all 142 models' scripts takes about 3 seconds, most of it writing files.

  **Sentences changed for a reader**

  | Where | Before | After |
  |---|---|---|
  | A rule | "a rule of one or two conditions, which a tree found. ... The run chose the rule, as it chose the list of Predictors, so its questions are given here." | "The run's search found this rule on Training rows [or: The Run file gave this rule], so its columns, thresholds and levels are given here. This script doesn't look for them again. Add whether the row meets a rule of one or two conditions." |
  | Joined categories, few pairs | "Add the categories joined into one, so that each pair of levels can have its own effect." | "Add the categories joined into one. Each of the levels that Training rows most often hold together, up to 15, is a level of it, and any others are one more. So those can each have an effect of their own." |
  | Joined categories, over 50 pairs | the same | "Add the mean Target of the rows that hold the same levels of the categories. The levels meet in more than 50 ways on Training rows, too many for a level each. It is the mean over the Training rows of other Units by `unit`, so no row's own Target is in what it reads. Where no other Unit holds the same levels, it is the mean over all of them." |
  | A feature that reads its number filled | "Where `fill` is given, a missing number is read in this step as the column's mean, median or mode on Training rows, as `fill` says. The column itself isn't changed." | "It is made before the step that fills the column, so that what it learns comes only from numbers that were there. A missing number is read here as the column's Training mean, median or mode, as `fill` says, and is still missing in the column itself." |
  | The fill | "Fill missing values, since a model can't read a row without them. The value comes from Training rows alone." | "The steps above come first, so that they read each column as it was, with its missing values missing. Fill missing values, as the run did for all its models, so that they read the same rows. From here on, the column holds its filled values. A missing number becomes the column's mean, median or mode, as `how` says, learned from its own values on the Training rows that hold a Target and a Unit." |
  | The fill's mark | "A column that ends in `_was_missing` marks the numbers filled" | "A new column that ends in `_was_missing` marks the numbers filled." and, where it applies, "Where `mark` is False, a step above made that column already." |
  | Targets and Units | "Some of what follows is learned from them, on Training rows alone: a fill, or a mean over other Units' rows. ... `split_unit`, where given, is the one whose rows the Split kept together." | "Note each row's Target and its Unit, which later steps read. ... `split_unit` is the column whose rows the Split kept together in one part. It is often the Unit key too, and is what "other Units" means below." |
  | Words of a text | "each of the words that many Training rows hold, at most `most_terms` of them" | "each of its commonest words. A word needs at least 50 Training rows of 20 Units, and at most `most_terms` are taken, those in the most rows first. One that nearly repeats what the words before it say is then dropped, so fewer can be left." |
  | Mixes of words | "They are learned on Training rows alone." | "They are learned on Training rows alone, from the words that at least 20 of those rows, of 5 Units, hold." |
  | Mean Target of a level | "A row never reads its own Unit's Target, ... so the answer doesn't leak into it." | "It is the mean over the Training rows of other Units, so no row's own Target is in what it reads." |
  | Earlier rows | "`cuts` is empty where the Split isn't cut by date." | Said only where there are cuts: "None reads a value from before a date in `cuts` that it is past, where a part of the Split begins." |
  | Length of a code | "Add how long the code is, since codes of different kinds often differ in length." | "Add how many characters the code has." |
  | Start of a code | "Add how the code starts, since its first characters often say what kind it is." | "Add the code's first `length` characters, as a category." |
  | Class balance | "Balance the classes of the Training rows, so the fit doesn't pass over a rare one." and all five methods | "Balance the classes of the Training rows: rows of the rarer classes are added, until the fit reads as many of each class as of the largest." and the script's own method |
  | `CHANGES.md` | "each learned from the Training rows as in the run" | "What they learned from the Training rows, such as the value a gap is filled with, it learns again there. What the run was given or its search found, such as a tree rule's thresholds and levels, it takes as given, and the step of a rule says which of the two it was." |
  | Guide, the Replay script | "the list of Predictors and every setting" | "the list of Predictors, a tree rule's thresholds and levels, and every setting" |
  | Guide, class weights | "The search can try balanced weights ... The weighted fit is a candidate alongside the plain fit." | "No run fits a model with balanced weights yet. ... The run then warns you and keeps the plain fit's choice." |
  | Guide, the rare-class sample | "The search can try the rare-class sample ..." | "No run fits a model on this sample yet. ... The run then warns you and keeps the plain fit's choice." |

- **For 2b, what is left and where each piece belongs.**
  - **A column prepare changed or made** (a log or Box-Cox, `was_missing`, days since the first date, a `ratio`, `difference`, `product` or
    `sum`): a table in `replay_recipe` beside `_FEATURE_STEPS`, by the kind of Decision, its steps run after `read_columns` and before
    the features. Today the log has these only as sentences (`column_read`'s `changes`). The step of prepare that decides logs the
    kind, its sources and its settings, with the action `column_changed`, which exists and holds only the sources and the Proposal.
    Each kind made then leaves `_change_no_script_makes`.
  - **`<name>_was_missing` made by prepare** is the same column a fill marks: `_fill_step_of` must give `mark=False` for it too.
  - **A category cut to its top levels:** `levels_kept` logs how many and not which. The script needs the levels, or the rule to
    count them on the rows prepare counted.
  - **Prepare's own choices in the log** (fills, types, the Split, columns and rows left out): `steps_prepare`'s modules, by
    `record_action`. They tell how the choice was made. A script reads the Split from `rows.csv` already.
  - **A Cleaning script:** `_reason_in_the_fit_of` refuses it. It is a step before `read_columns`, whose reader takes files, not a
    table a script changed.
  - **Timestamps with mixed zones:** `replay_functions.typed_values_of` reads all as UTC. Hold it to prepare on a column that mixes
    them.
  - **Columns joined from another dataset, and 18's summaries:** `link_used` logs the keys, the columns and `known_at`. The step
    comes before the features, reads its own dataset's Raw data, and `_change_no_script_makes` tells it now by `is_in_dataset`.
  - **The 40 made Studies** hold what the one run doesn't: a category of over 9 levels in a slope by level, a rule and a product the
    search added, copies kept as one Unit, a Split cut by date, and a Target of several classes with a target encoding.
- **For 42, how a new scaling or a feature of a scaled column gets its step.**
  - **A new way to scale:** the scaling is inside the fit today, in six functions of `replay_functions`: `fit_by_elastic_net`,
    `fit_by_linear_svr`, `fit_by_linear_svm`, `fit_by_kernel_svm` and the two of nearest rows (`nearness_scales_of`). Give each the
    way chosen as a parameter, calling the Toolbox's own function that learns it on Training. Log the choice among the model's
    `settings` in `model_fitted`, pass it in that model's `_..._steps_of`, and add its sentence to the step's `cases` in
    `replay_script.STEPS`, by the parameter's value. What it learned, such as a Yeo-Johnson setting, stays out of the log.
  - **A feature of a scaled column:** log the scaled column as a `feature_made` row of its own kind, and the feature with that column
    in `sources`. `names_behind` then finds it. Add the kind to `_FEATURE_STEPS`, its function to `replay_functions` and its step to
    `STEPS`. `_feature_steps_of` orders steps by kind, since no feature is made from another today, so put the scaling kinds
    first.
  - A feature kind must be in `features.FEATURE_CATALOG`. The Replay tests then fail until the visits (`replayed_visits.py`) read
    one and its script matches.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Each column behind a Predictor, in turn | `run_log.log.names_behind` (0.6's 25) |
| The Split's Units where the Unit key doesn't give them | `steps_explore_run_log.units_with_copies_of` (0.6's 25) |
| In a Replay script, which rows are unmarked Training rows | `replay_functions.training_rows_of` (0.6's 25) |
| In a Replay script, each row's Target and Unit | `replay_functions.targets_and_units_of` (0.6's 25) |
| Categories joined into one, their commonest pairs a level each | `suite_transforms._commonest_joined_of` (0.6's 25) |
| Each model of the run log, from its own rows | `replay_recipe._replayed_models_in` (0.6's 25) |
| How prepare made each column it made, with the Proposal behind it | `steps_prepare._changes_made_of` (0.6's 25) |
| A number by a Box–Cox transform of a given λ | `suite_transforms._box_cox_of` (0.6's 25) |
| A number by a Yeo–Johnson transform of a given λ | `suite_transforms._yeo_johnson_of` (0.6's 25) |
| Each date as days since a first date | `suite_transforms._days_since` (0.6's 25) |
| Each column read from another dataset, with the column it comes from | `run_log.log.sources_of_link` (0.6's 25) |
| The columns that match a row to another dataset's | `run_log.log.columns_matched_by` and `linked_columns_matched_by` (0.6's 25) |
| Two or more datasets' Unit keys in one numbering | `units._codes_shared_by` (0.6's 25) |
| A link's keys as one code in both datasets | `links.link_codes_of` (0.6's 25) |
| Whether any of some times are dates with no hour | `links.any_holds_only_dates` (0.6's 25) |
| A column's values at given rows, missing where there is none | `links.rows_at` (0.6's 25) |

- 2026-12-26, maintainer. The [byte check](../../byte-check/7c67ab88-6fb796c4.md) of 2a finds 291 of 3,394 files different: Replay
  scripts and recipes, the run log, its dictionary and README, and the pages and lists that name them. No fit or score moved.
- 2026-12-26, maintainer. **2b is the build that follows,** cut from dev with 18, 40, 44 and 45 in. Added to it: the Run plan warns
  where `suite.fit_weights` is set, since no fit reads it (0.7's notes hold the making of it), and the Dashboard's example pin
  names a balance that a run can fit. **For ticket 30:** `copilot/08` and `copilot/20` say so of all three row weights.

- 2026-12-26, maintainer. **2b is built in two, one after the other, each through every phase.**
  - **2b, what prepare does, is the build now under way:** columns prepare changed or made, the category cut to its top levels,
    `<name>_was_missing` made once, prepare's own choices in the log (fills, types, the Split, columns and rows left out), Cleaning
    scripts, timestamps with mixed zones, and the warning on `suite.fit_weights`. "For 2b" above says where each piece belongs.
  - **2c, what comes from other datasets,** is the next one: joined columns, 18's summaries, and the 40 made Studies.
  - **2b finishes with the Status still `open`,** and the Report says why a model waits for 2c.
- For 2b: a Cleaning script is the user's own code. The Replay script runs the copy in `packet/cleaning/`, unchanged, as prepare ran it,
  and names it as a step. Where its hash isn't the logged one, the script warns and goes on (D21).
- For 2b: what prepare's log now holds goes into the page of 45 (`report_decided.py`), the packet's `README.md`, the glossary and
  `copilot/28`, which all say today that prepare's log lacks it. You may edit `copilot/28` for this. Teaching is never cut to fit its
  9,000 characters: split a file or move a part.
- For 2b: 42 is being built beside this and changes the fits' scaling (`suite_models.py`, the six fit functions of
  `replay_functions.py`), the search's stages and the pairs in `interactions.py`. Leave those alone.
- **Tests phase, part 2b.** `tests/toolbox/test_replay_prepared.py` (new; its docstring states the shapes), at part 1's seam:
  what a prepare run and one explore run leave in their Data packets, the scripts run without the Toolbox. The Study has a Cleaning
  script, a Decision of each kind that makes or drops a column, and rows left out for each cause. Two more tests are at
  `replay_functions.cleaned_raw_columns`, for times with and without a zone.
  - **Names these tests chose for prepare's log:** new actions `type_chosen`, `split_drawn`, `rows_removed` and `column_left_out`; more
    parameters on `cleaning_script_run` and `column_changed` (`kind` and `settings`, by the name in `suite_transforms.TRANSFORMS`, and
    `was_missing`). In explore's log, `levels_kept` lists the levels.
  - **Changed in other tests:** `test_run_plan.py` (the warning on `suite.fit_weights`), `test_dashboard.py` (the pin's example),
    `test_run_log.py` and `test_copilot_run_log_file.py` (prepare's log no longer lacks its choices), `test_replay_models.py` (a cut
    category no longer waits). `test_the_reason_names_the_change_prepare_made_to_a_column` stays: a Clean dataset whose log or Lineage
    has no settings for a change still waits.
  - **How pandas reads a time with no zone:** where a chunk repeats many texts, it reads each different text once, in the order they
    first come; where most differ, each row by the one before it. So a script must hand pandas the same rows as prepare did: those kept,
    a chunk at a time, each file on its own. Its own blocks of 20,000 rows are not prepare's chunks.
  - **For the maintainer.** (1) Prepare's chunks follow the memory free unless the source has a Cleaning script, so such a column could be
    read two ways on two computers. The tests cut them as if a set amount were free. (2) Prepare fills no missing value, so its
    log can hold no fill, and today's README is wrong to say that it leaves out how they were filled. (3) Explore refuses a run that offers a
    column with gaps and the `<name>_was_missing` prepare made of it, even where the gaps are filled ("holds one value in the rows every
    Predictor has", `collinearity.py`). So the mark made once is tested on a run's log with that model added to it.
  - **Not tested:** a Cleaning script that reads its chunk's own values, such as a mean, on a source of more than one chunk. The
    script must cut the source as `read.raw_chunks` does with `cut_alike`. The page of 45 has no test of its own for prepare's new rows.
- **Implement phase, part 2b.** A script runs the packet's copy of a Cleaning script, reads each block of rows as prepare did, makes
  each column prepare made (`replay_recipe._PREPARED_STEPS`), and cuts a category to the levels `levels_kept` lists. All the prepared
  Study's scripts match. A model waits only for a column joined from another dataset, or for a change its log has no settings for.
  - **Choices.** A Cleaning script's copy that isn't found starts the script from the Clean dataset, with a warning. The script loads
    the copy by `cleaning.clean_function_of`, copied letter for letter, so the offline policy needs no new entry. Explore's
    `column_read` has the `kind` and `settings` too, and `dataset_used` each Cleaning script's hash. The recipe is version 3.
    `rows_removed` counts a row under each of its causes. The page of 45 lists rows removed, and columns a Cleaning script removed.
  - **Outside Files, needed for the log or its readers:** `steps_prepare.py`, `run.py`, `records.py` (`ChangeRecord` has `kind` and
    `settings`), `run_log/actions.py`, `steps_explore_run_log.py`, `suite_transforms.py` (three formulas are functions a script can
    copy), `report_decided.py`. `_changes_made_of` replaces two readers of prepare's changes, in `predictions.py` and
    `steps_explore_dataset.py`. `steps_describe.py` takes `WAS_MISSING_PREFIX` from `steps_prepare.py`.
  - **Outside Files, for `suite.fit_weights` and the pin's example:** `run_plan.py`, `run_file.py`, `dashboard.py`, and `workflows.py`:
    the Run plan now reads the key, so a change to it makes the plan again. `test_workflows.py` expects that, and so does
    `test_run.py`, whose `PLAN_KEY_CHANGES` lists the key.
  - **Outside Files, words and routine edits:** `CONTEXT.md`, `CHANGES.md` (a cut-off second copy of the Replay script's entry is gone),
    ADR 0004, `docs/guide/replay-script.md`, `docs/workflows.md`, `dashboard.html` and `guide.html` built again, `copilot/28`, the
    answer of task T2809, which was no longer true, `test_records.py`, `test_replay_models.py` (the call of
    `_log_column`) and `tests/file_seconds.json`.
- **Review fixes, part 2b.** Every finding is fixed but as said here.
  - **Times with and without a zone:** where a column is read as ISO 8601 times, prepare now cuts its chunks alike whatever memory is
    free, as it did for a source with a Cleaning script (`steps_prepare._chunks_to_type`). Outside Files: `cleaning.py`, which hands
    `cut_alike` on. **For the maintainer:** such a run no longer reads smaller chunks where under 1 GB is free. A chunk stays at most
    4 MB of text, as with a Cleaning script. No other column type changes how prepare cuts.
  - **T0815's answer** says that a change to `suite.fit_weights` makes the Run plan again, as
    `test_copilot_files_for_0_5.py` now asks of it (outside Files: `tools/copilot_tasks/08-choosing-models.toml`). **For ticket 30:**
    `copilot/08`'s rule A3 leaves that key out still, and neither the file nor the answer says that no fit reads it yet.
  - **`split` holds functions too:** its hint is `dict[str, object]` throughout `replay_functions.py`, as `rows` has.
  - **How reading grows.** `cleaned_raw_columns` on one CSV file of 4 columns (an ISO time, a date, a number, a category), nearly all
    times different, best of 3, before 2b and now: 100,000 rows 0.37 s and 0.45 s; 200,000 rows 0.90 s and 0.88 s; 400,000 rows 1.70 s
    and 1.79 s. So the time grows with the rows, as before. Reading every date and not each different one adds work only where dates
    repeat, one read a row at most. The peak above the result (`tracemalloc`) was 11, 13 and 17 MB, and is 34, 51 and 56 MB: a block
    is now up to 4 MB of text, not 20,000 rows, and doesn't grow past that. A Cleaning script runs once a block, on one block at a time.
    To repeat it: call it on a made CSV file with `split` naming every row. Nothing past 400,000 rows was measured.
- **Wording phase, part 2b.** The beginner reader's report is the third in
  [reports/25-beginner-reader.md](../reports/25-beginner-reader.md), after those of parts 1 and 2a. Its one absolute path is
  written with `<user folder>`, as `AGENTS.md` asks.
  - **Fixed, wording only.** Stops 1 (the reason names the rule the rows fail), 6, 8, 9, 10, 12 and 14, and parts of 3 (the message
    says that it is the packet's copy), 5 (the page says how rows with several causes count and where a Cleaning script's are), 11 (the
    guide's "neither") and 13 (plainer, with no next step). Outside Files: `steps_prepare.py`, `report_decided.py`,
    `run_log/actions.py`, `run_file.py`, `CHANGES.md`, the guide entry, and `guide.html` and `dashboard.html` built again.
  - **Not changed.** Stop 4, and the Cleaning script's rows in stop 5's list, are about what the page shows. Stop 15 is ticket 30's.
  - **For the user,** as each would change what a sentence claims: stops 2, 7 and the rest of 3, 11 and 13, and the three sentences
    the report says claim too much.
- **Test fixes, part 2b.** A Report may not say "cause", so its page of the log says "reason" of rows left out. The log's parameter
  is still `cause`. Outside Files: `report_decided.py` and `run_log/actions.py`, wording only.
- **Finish phase, part 2b.** Status stays `open` for 2c, as the maintainer's note above says.
- 2026-12-26. **The maintainer's answers, part 2b.** Stops 2 to 5, 7, 11 and 13, the claims, and the trap in explore.
  - **Who decided, one rule** (`run_log/actions.py`'s docstring): the person wherever their answer to a Proposal or the Run file
    settled it, accepted, accepted in bulk or changed, as the reason says (`log.settled_text`). The Toolbox where it chose unasked.

    | Actions | Was | Is |
    |---|---|---|
    | `type_chosen`, `column_left_out`, `split_drawn`, `column_changed`, `cleaning_script_run`; `rows_removed` by a Proposal | Toolbox | person |
    | `dataset_used`, `target_read`, `levels_kept` | Toolbox | person |
    | `feature_made`, `fill_chosen`, `link_used` | Toolbox | person where the Run file names it or, for the first two, an answer accepted it |
    | `interaction_made`, `settings_chosen` | Toolbox | person where the Run file gives it, Toolbox where the search does |

    Every other action was checked and stays. `choice_withdrawn` stays the Toolbox's: no answer settles it any more. So do
    `model_fitted` and `search_budgeted`, whose rows hold what the Toolbox made of the models and the budget named.
  - **A Cleaning script's copy that can't run** (an error, no such column, not Python, no `clean`) is now a warning with its error,
    and the script goes on from the Clean dataset. It names every missing file and script in one sentence.
  - **Left as it was, for the maintainer:** with no Cleaning script, a Raw data file that is there but lacks a column the model needs,
    or can't be read as CSV, still ends the script early with the Clean dataset at hand.
    `test_a_missing_column_ends_the_script_with_one_plain_sentence` (24's) asks for that. The guide says so.
  - **What refused `weight_kg` with `weight_kg_was_missing`:** `collinearity._columns_of`, from the step `collinearity_and_pruning`.
    It reads the Training rows that hold every Predictor, before any fill, and there the mark is always no, whatever
    `columns.fills` says. Now `run_plan.without_repeated_marks` leaves the mark out before the plan and the dataset step read the
    Predictors, the Run plan warns, and the log has the new action `repeated_mark_left_out`. The check itself is unchanged.
  - **Where that holds:** prepare made the mark, of a number or a category offered to the same Target in the same Clean dataset. It
    also holds for a number that nobody fills, since the models then read no row that lacks it, and for an EDA run. It doesn't for a
    date or a time until an event, which explore never fills, for a mark a hypothesis names, or for one read from another dataset:
    those are refused or read as before.
  - **A Cleaning script that reads its chunk's mean** matches on a source of several chunks, with little memory free in prepare: both
    cut the source alike. So the script has no warning for it. The guide advises working row by row all the same.
  - **How it grows** (`test_replay_prepared.py`, marked `scaling`; 250,000 to 500,000 rows of a mixed-zone time and a number, on one
    machine that other work shared): reading as it is 2.08 times the time, traced peak 66 and 77 MB; by a Cleaning script 1.99 times,
    45 and 56 MB. Prepare's log of types and dropped columns, 1,000 to 2,000 columns: 1.94 times. The bound is 2.5. The 13 scaling tests of
    `test_steps_prepare.py`, `test_run_log.py`, `test_read.py`, `test_run_plan.py` and `test_data_quality.py` pass, their growth 1.77
    to 2.37 times. No whole prepare or explore run was timed.
  - **Outside Files:** `run_plan.py`, `run.py`, `run_log/log.py`, `run_log/actions.py`, `steps_prepare.py`,
    `steps_explore_dataset.py`, the two `steps_explore_run_log` modules, `report_decided.py`, `CHANGES.md`, `CONTEXT.md`,
    `copilot/28`, `docs/guide/replay-script.md`, `docs/guide/vif.md`, and `guide.html` built again.
  - **Expectations changed in other tests, for the rule on who decided:** `test_run_log.py` (`answers_to` takes answers alone) and
    `test_report_run_log.py`'s made log, `test_replay_models.py` and `test_replay_functions.py` (what two private calls take), and
    `dataset_used` and `target_read` in `tools/copilot_tasks/28-the-run-log.toml`.
  - **Sentences changed for a reader:**

    | Where | Before | After |
    |---|---|---|
    | Log, a type accepted | "The type proposed from its values was accepted." | "A person accepted the type proposed from its values as it was made.", or, in bulk, "... in bulk, as it was made." |
    | Log, a column dropped | "It holds one value or none, and the Proposal to leave it out was accepted." | "It holds one value or none. A person accepted the Proposal to leave it out as it was made." |
    | Script, a Cleaning script's error | "Not reproduced: The Data packet's copy of the Cleaning script of orders.csv stopped with an error, or left out a column this script needs: ..." | "The Data packet's copy of the Cleaning script cleaning/orders-1.py stopped with an error on orders.csv (KeyError: ...). So this makes the model again from the Clean dataset clean-orders-1, and the cleaning wasn't checked, since it wasn't made again." |
    | Script, a file gone | "... was not found in the Study's folder, so this starts from the Clean dataset ... and the cleaning wasn't checked." | "... was not found in the Study's folder. So this makes the model again from the Clean dataset ..., and the cleaning wasn't checked, since it wasn't made again." |
    | Script and guide, "Not reproduced" | "it had nothing to work from" | "it couldn't go on" |
    | Script, a power | "The power was chosen in prepare, with no look at the Target." | "Prepare's Proposal worked out this power without reading the Target, and a person accepted it.", or "A person gave this power in prepare, in place of the one its Proposal gave." |
    | Report, a model that waits | "... and the log doesn't say how" | "... and the log doesn't say how. Run prepare again, then explore on the new Clean dataset, and the log will" |
    | Run plan, `suite.fit_weights` | "no fit reads it yet: every model is fitted with each row counting the same." | "no fit reads it yet." |
    | README, who decided | "who took it (`by`)" | the same, and "`by` is the person wherever their answer to a Proposal or the Run file settled it, in bulk or not, and the toolbox where it chose without asking." |
    | Actions, `kind` | "how prepare made it, ...; not there where it didn't" | "how a script can make it again, ...; not there where a script needs no such step: for a column read as it is, or one that says how the Split was drawn" |
    | Page, a dropped column | the person's answer alone | the Toolbox's reason, then the person's answer |
    | Page, a Cleaning script's rows | "The log's own row for a Cleaning script says how many rows it dropped." | "orders-1.py, cleaning script run, 7 rows dropped from orders.csv" |

- 2026-12-26. **For 2c, by file.**
  - `steps_explore_run_log.py`: `_log_links` logs a link's keys, columns and `known_at`. A script also needs the cutoff's columns, whether
    the cutoff and the known time are dates with no hour, whether the values never change, the name each column was given, and each
    summary's kind, column and unit. `_log_column` reads the Target's own Clean dataset alone: a joined column needs its own
    dataset's type, sources and prepare changes, and `levels_kept` the levels that `_values_at` cuts it to.
  - `replay_functions.py`: a function that reads the other dataset's rows, matches them and takes the last known value or a summary, by
    `links._matches_among`, `links.summaries_of` and `links.cutoff_bounds_of`, copied. `split` is one dataset's today:
    `read_split` keeps one `clean_dataset`, and `rows.csv` already has every dataset's rows, so call it once for each.
  - `load_cleaning_scripts` and `read_columns` keep `clean_functions` and `cleaning_stopped` in that `split`, so each dataset has its
    own, and each goes back to its own Clean dataset. The sentence then says which dataset's cleaning wasn't checked.
  - `replay_recipe.py`: `ReplayedModel.dataset_used` is one dataset. `_change_no_script_makes` refuses a joined column by
    `is_in_dataset`. The joins go before `_made_steps_of`, after the other dataset's own prepared steps.
  - `replay_script.py`: a step for a join and one for each summary, in `STEPS`, and the recipe's version.
  - `run_plan.without_repeated_marks`: a mark read from another dataset isn't left out, since a row that finds no match lacks the value
    too and the mark doesn't say so. A run that offers both is still refused.
  - `report_decided.py` and `copilot/28`: a join in what was decided. `link_used` is on the page's whole log only.
  - **Tests:** the 40 made Studies, with what the note for 2b above lists, and two things found here: a Cleaning script that puts rows in
    another order, and a column with gaps beside its mark for a category.

- 2026-12-26, maintainer. The [byte check](../../byte-check/e94404cd-3282bb29.md) of 2b finds 385 of 3,439 files different: Replay
  scripts and recipes, the log, its dictionary and README, and the pages that show them. No fit, score or prepared column moved.
- 2026-12-26, maintainer. **2c is the build now under way, and the last:** what comes from other datasets. "What 2c has to do" above lists
  it by file. With it the ticket is done, so 2c finishes with the Status `resolved`.
  - Joined columns and 18's summaries: the script reads each linked dataset's Raw data, cleans and types it as its own prepare
    run did, and joins it by the one rule in `links.py`, same-day rows included (D33). Several linked datasets, keys of more than
    one column and a dataset marked `fixed` are all covered.
  - Where a Raw data file is there but can't be read, or lacks a column the model needs, the script warns, says which, and goes on
    from the Clean dataset, linked ones included. Ticket 24's `test_a_missing_column_ends_the_script_with_one_plain_sentence` held
    the older rule: rewrite it to this one. It ends early only where neither can be read.
  - A mark left out beside its column (`repeated_mark_left_out`) stays as built, with a test of the EDA run.
  - **The 40 made Studies meant to break it,** as "Done when" lists them, on the shapes of `tests/toolbox/shaped_studies.py`. Fix what they
    break, and list each fault found. Keep a set of them as a test that CI's nightly can run in under 15 minutes, and run
    all 40 once here. Linux and the newest libraries are CI's, but for one run of the kept set at the newest library set if
    that can be had offline: the maintainer does that one.
  - 42 is finishing beside this and changes the fits' preparation and the pairs. Its steps in a script are its own.
- **Tests phase, part 2c.** At part 1's seam, what prepare and explore leave in a Study and its Data packet, the scripts run without
  the Toolbox: `tests/toolbox/test_replay_joined.py` (new; four datasets, one with several rows an order, one by two keys and dates
  with no hour, one fixed; every summary list) and `test_replay_made_studies.py` (new; the 40 Studies of `made_studies.py`). In
  `test_replay_script.py` a missing column, or a file that isn't CSV, now sends the script to the Clean dataset. In
  `test_replay_prepared.py`: the EDA run with a mark left out, a category beside its mark, and a Cleaning script that turns the rows
  round, which all pass already. Outside Files: `test_report_run_log.py` (the page opens on each `link_used` row) and
  `tests/repo/test_copilot_run_log_file.py` (`copilot/28` names `link_used`).
  - **Names these tests chose:** `link_used` names each joined column and each summary, and the cutoff's columns, in its parameters. The
    first step of a recipe that names a joined column names its dataset too. How the steps are named is left open.
  - **The 40 Studies.** Ten (`KEPT`) are marked `slow`, so the nightly runs them; `MADE_STUDIES=all` with `--full` runs all 40. Every one
    was prepared and explored here, five at a time, in 23 to 121 seconds each, so the ten should take about 8 minutes one after another.
    Fault 1 below was stepped around in a scratch script to see past it; seeds 1, 2, 14, 21, 25 and 34 still stop at fault 2, so their
    scripts haven't been seen. A Study that reads another dataset has only its baseline's script so far. The 40 hold
    copies kept as one Unit, a slope over 14 levels, a target encoding of a Target of several classes, and a product and a ratio the
    interaction search found. None found a rule: `test_replay_models.py` holds that with a made log.
  - **Faults they found so far,** none in a script: every script the runs could write matched.
    1. A column name with a backslash stops explore's Report: `report_explore_shared._with_columns_as_code` gives the name to `re.sub`
       as its replacement ("bad escape").
    2. Two columns whose names have no Latin letter, such as "名前" and "π²", stop it too: `graph:levels-<target>-` is the id of both
       graphs, and so with `graph:model-curve-...`. To mend it, two such names need two ids.
    3. The working packet keeps the Model card of a model that a second go of the models step no longer fitted
       (`report_publish._refresh_packet` clears old scripts, not old cards). No test holds this, so the tests read the models from the log.
  - **Not seen running:** what follows a script being there, in the tests of a linked dataset that can't be used, since no script that reads
    a joined column exists yet. No scaling test was written for the join, as its function has no name yet: the implement phase adds one.
- **Implement phase, part 2c.** A script reads each other dataset as its own prepare run did, then `add_linked_columns` adds its last
  values and summaries, one step a dataset, by the Toolbox's own code copied (`links._matches_among`, `summaries_of`,
  `cutoff_bounds_of`; `units.keyed_rows_of`). `link_used` holds all it needs. Raw data that can't be used sends that dataset alone to
  its Clean dataset. All 40 made Studies match, run here under pytest. Seeds 3, 8, 27 and 38 failed first and passed after the changes below.
  - **Choices left open:** steps on another dataset carry `of_linked` in the recipe (version 4) and name their tables `linked` and
    `linked_split`. A linked dataset prepared before 0.6 gives a reason, not a script. A column of a Derived set still has no script.
  - **Faults the 40 found, mended:** the backslash (1); two names with no Latin letter (2): an id now ends in a hash of the name where it
    has a letter of another alphabet, in Python and in the Dashboard; the stale Model card (3); Welch's ANOVA and Games-Howell warned
    where groups hold one value, and Welch's outcome now says why it has no p-value (4, seeds 3 and 27).
  - **Not mended, for the maintainer:** where two groups each hold one value, Games-Howell's interval of their difference has no width.
  - **Tests changed.** `test_replay_joined.py`: the summary "mean" is pinned to `linear_svr`, since OLS wasn't fitted in the run's second
    go (the columns of one dataset are missing on the same rows) and only its stale card had hidden that; and Confirmation is
    asked for only where the run scored the model there. `test_replay_made_studies.py`: a fit the run couldn't score
    (`model_not_scored`, seeds 8 and 38) needs no script. New tests hold each fault and a join's growth, 250,000 to 500,000 rows,
    within 2.5 times in time. With four of the other dataset's rows to each row, one run of four failed at 3.54 times (2.2 timed
    outside pytest), so the test has two to each row, and passed three runs of three. A join's memory has no test.
  - **Outside Files:** `links.py` (`rows_at` moved there from `run_plan.py`; `_joint_codes_of` is `_paired_codes_of`), `units.py`
    (`_codes_shared_by` split out), `steps_explore_dataset.py` (the links' record keeps what a script needs), `steps_explore_run_log.py`,
    `run_log/`, `report_decided.py` (the page's part on other datasets), `artifacts.py`, `dashboard.py`, `report_explore_shared.py`,
    `report_publish.py`, `suite_tests.py`, `CHANGES.md`, `copilot/28`, `docs/guide/replay-script.md`, and `dashboard.html` and `guide.html`
    built again. In `test_replay_models.py`, a private call's arguments.
- **Fix phase, part 2c.** `copilot/28` was 58 characters over its limit: six sentences are worded shorter, and no rule,
  example or term is cut. The lambda and the dense comprehension the standard refuses are gone, with no change in behaviour.
- **Review fixes, part 2c.** Fixed: the two `or` defaults, the names (`types_read_of`, `linked_datasets`, `optional_parameters`,
  `_remove_stale_cards_and_cache`), the rows for the one-function table, and the two repeated pieces: `links.link_codes_of` and
  `links.any_holds_only_dates` now serve explore and the script's copy alike.
  - **A join's growth, explained.** At four linked rows to a row, the part that grows most is `_matches_among`: each row's place among
    the sorted linked rows is a binary search, whose reads jump about, so it slows once they outgrow the processor's cache (3.9 times
    from 250,000 to 500,000 rows, where the summaries take 1.8 and the whole 2.5). Its steps grow no faster than a sort's. The test
    keeps two linked rows to a row, says why, and times the sizes in turn: 2.33 times. New tests: 8 to 16 columns, 1.83 times; traced
    peak 68 and 138 MB as the rows double, 24 and 37 MB as the columns do. Each linked dataset is a step of its own and takes the
    place of the one before, so their count has no test.
  - **Scores in the joined tests:** the parts asked for come from the packet's score tables, no longer from the script's result.
  - **Made Studies:** each now offers what prepare makes of its date, the day of the week or, with few rows, the days since the first.
    A date itself, or a column of one value, can't be offered: explore refuses both, and prepare leaves the second out. The docstring
    says so. All 40 were run again here, and every script matches.
  - **An id's number:** the wording was wrong, not the code. "Łódź" and "Straße" get one too, so that they don't share an id
    with another name. `id_name_of`, the Dashboard's comment (`dashboard.html` built again) and `CHANGES.md` now say so.
  - **Declined:** the two tests of `link_used` in `report_decided.py`. Its line names the dataset and its table row the columns, and its
    `columns` parameter would be read as the columns it is about, so each place has to ask. A joined OLS run pinned in
    `test_replay_joined.py`: OLS refuses those marks, and seed 12 of the made Studies replays OLS over a linked dataset.
  - The Status is the finish phase's to set.
- **Wording phase, part 2c.** The beginner reader's report is the fourth in
  [reports/25-beginner-reader.md](../reports/25-beginner-reader.md), after those of parts 1, 2a and 2b. Its two absolute paths are
  written with `<scratchpad>` and `<user folder>`, as `AGENTS.md` asks.
  - **Fixed, wording only.** Stops 2, 4, 5, 7, 9, 10, 11, 15 and 16, and parts of 1 (one rule, with each time named), 12 (the value is
    repeated) and 13 (what a cutoff is). Outside Files: `steps_explore_run_log.py`, `report_decided.py`, `suite_tests.py`,
    `run_log/actions.py`, `CHANGES.md`, the guide entry, and `guide.html` built again.
  - **Not changed.** Stop 8 is about what the page shows.
  - **For the user,** as each would change what a sentence claims: stops 3, 6 and 14, the rest of 1 and 12, and the three sentences
    the report says claim too much.
- **Finish phase, part 2c.** Status set to `resolved`, as the maintainer's note on 2c says. `test_replay_joined.py` and
  `test_replay_made_studies.py` have no measured time in `tests/file_seconds.json` yet. Linux and the newest libraries are still to be run,
  by CI and the maintainer.
- 2026-12-26, builder. **The maintainer's answers on part 2c, done.** Status stays `resolved`.
  - **Who gets what (stops 3 and 6).** Each line on Raw data names its dataset, and what it says of a file is checked of that file. The
    line on matched rows gives the run's number beside its own. `link_used` has two new values for it, `rows_that_read` and
    `rows_on_a_date`, and `column_read` has `derived_set` for stop 14. All three are in the log's own dictionary.
  - **The one rule on time** is `run_log.actions.CUTOFF_RULE`, in the log, its dictionary, the script and the guide's entry on the Replay
    script. Left as they were, since they aren't this ticket's: the Lineage's reasons ("known before the row's cutoff") and
    `copilot/20`. The Report's part on links, the guide's entry on linked datasets and `CHANGES.md` say the exception further on.
  - **Tests of one value (stop 12 and Games-Howell).** The same case in `suite_tests.py`:

    | Test | Where the values are one | Now |
    |---|---|---|
    | Games-Howell, two groups of one value each | An interval of no width, or, by rounding, one of no width with a p-value near 0 | No interval, no p-value, and why |
    | Welch's ANOVA, any group of one value | No p-value, or by rounding one near 0 (0.1 repeated) | No p-value, the levels named, and what to read |
    | F-test of two variances, a group of one value | None, but by rounding a ratio of about 10^16 with p = 0 | None, the level named |
    | One standard deviation against a standard | An interval of no width with p = 0 | No interval, no p-value, and why |
    | Paired t and Wilcoxon, every Unit moved alike | Not tested, but by rounding an interval of no width | Not tested |
    | Welch's t-test, one group of one value | A sound test, with a warning from SciPy | The same, with no warning |
    | Pearson's r and Spearman's rho, points exactly on a line or in one order | An interval of no width | **Not mended:** it is `associations.py`'s |
    | Mann-Whitney, Mood's or Wilcoxon's difference in medians, most values alike | The bootstrap's interval can be 0 to 0 | **Not mended:** it is `effect_sizes.py`'s and `intervals.py`'s |
    | Two-way ANOVA, no spread left within the groups | F and p by rounding | **Not mended:** no interval is given, and it needs a rule for how little is none |

    A claim whose test has no p-value now gives that test's note, and no longer says that the two tests part.
  - **A join's growth: the code, not the measuring.** Three parts read memory in an order that jumps about, which slows down once
    the data outgrow the processor's cache. Each now reads it in the order it lies in, all in `units.py`:
    - `ends_of` looked up each row's place in the order the rows came. It now looks them up sorted.
    - `_stable_order_of` sorted positions by the places they point at. It now sorts each place with its position as its last digits.
    - `_used_levels_of` listed the keys' texts as they first appear. For a link, where no order changes the answer, it lists them as they lie.

    On this machine, which other work shares, at four linked rows to each row, 250,000 and 500,000 rows, the best of five:

    | | Before | After |
    |---|---|---|
    | The lookup alone | 0.12 and 0.66 s | 0.03 and 0.07 s |
    | Sorting the linked rows | 0.10 and 0.31 s | 0.05 and 0.14 s |
    | The whole join | 0.59 and 1.75 s, 2.96 times | 0.45 and 0.92 s, 2.05 times (2.05 to 2.12 in four runs) |

    The test is back at four, timed in turn (`turns=12`, as ticket 32's test of a link), with the same bound of 2.5. At `turns=5` four
    runs of five passed, at 1.95 to 2.34. The fifth gave 2.53, in a slow spell in which `test_links.py`'s own test gave 2.94.
    Another session's five-process study ran beside all of these. At `turns=12`, alone, it gave 2.03.
    explore and effects read their links by the same code, so they gain too. The answers are the same: new tests in
    `test_units.py` hold the sort to NumPy's stable one and the lookup to a count by hand.
  - **What the scripts add to a run,** on this machine: `write_replay_scripts` alone, inside the step that publishes the Report.

    | Run | Models | Scripts | Seconds | `packet/replay` |
    |---|---|---|---|---|
    | Two linked datasets (this ticket's joined Study without its third, 900 rows) | 11 | 11 | 0.5 of 56 | 1.4 MB of a 3.2 MB packet |
    | The example's searched explore run (the byte check's small one) | 33 | 32 | 0.8 | 3.1 MB of a 9.0 MB packet |

    A script's size and time follow the number of models and their Predictors, not the rows. The published Report's folder holds a
    second copy of the packet, so the disk holds each script twice. The searched run's scripts were written again from 2b's saved log;
    the one model without a script has no score to check.
  - **`tests/file_seconds.json`:** `test_replay_joined.py` 171 seconds and `test_replay_made_studies.py` 641, with `--full`, two files at a time.
    No shard of the nightly changes, as neither file runs there: its longest job is 21.4 minutes, under its own limit of 30, and was so
    before. Of a push's four jobs, each is under 15: 12.2 minutes for the one that holds the made Studies alone, and 11.3 for the rest.
  - **`copilot/28`** has every sentence as dev has it but R1. That one is worded shorter, only because this branch's file is at its limit.
    **For the merge with 34's 28 and 29, by rule:** R1: among the data read, `link_used` is the row for Predictors read from another
    dataset. Take 34's wording for all the rest, and give R1 its full sentence back: "the data read (`dataset_used`, `target_read`, and
    `link_used` for Predictors from another dataset), the search's choices, each model fitted and scored, then the pick
    (`model_picked`)". No other rule of 28 states a fact this ticket changed.
  - **The wording stops of parts 1, 2a and 2b.** Each was checked against the later answers. Part 1's stops 1, 2 and 12 and its five
    claims are in "Each sentence changed for a reader". 2a's stops 1 to 5 and its six claims are in its table. 2b's stops 2, 3, 7, 11
    and 13 and its three claims are in its answers and 2c's, whose README and script now name a Cleaning script too. None was left
    but two of 2a's, on Copilot files, which 2b's stop 15 gives to **ticket 30**: `copilot/08` says that `suite.fit_weights`
    `"stratum"` gives each stratum its original share of the fit, and no fit reads it; `copilot/20`'s R2 lists the weights `"balanced"`
    and `"rare_class_sample"` and doesn't say that the run keeps the plain fit's choice. Both files are at their limit.
  - **Outside Files:** `links.py`, `units.py`, `suite_tests.py`, `steps_explore_dataset.py`, `steps_explore_run_log.py`, `run_log/actions.py`,
    `copilot/28`, `CHANGES.md`, the guide's entries on the Replay script, Games-Howell, Welch's ANOVA and one standard deviation, and
    `guide.html` built again. `dashboard.html` and `docs/workflows.md` have no changed source.
  - **Sentences changed for a reader:**

    | Where | Before | After |
    |---|---|---|
    | Script, files as the run read them | "Each Raw data file is the one the run read." | "Each Raw data file of clean-bakes-1 is the one the run read.", or, where some aren't, "Raw data files of clean-bakes-1 that are as the run read them: 1 of 2." |
    | Script, a changed file | "raw/bakes.csv has changed since the run read it." | "Of the Raw data of clean-bakes-1, raw/bakes.csv has changed since the run read it." |
    | Script, a missing file | "raw/bakes.csv was not found in the Study's folder" | "Of the Raw data of clean-bakes-1, raw/bakes.csv was not found in the Study's folder" |
    | Script, matched rows | "820 of 900 rows read a row of clean-bakes-1." | "820 of 900 rows read at least one row of clean-bakes-1, as many as in the run [or: where the run had 815]. A row that read none gets missing values[, and 0 in bakes_count_by_order_id]." |
    | Script, rows of the cutoff's own day | Nothing | "629 rows read one dated the cutoff's own day, where either has no hour, as many as in the run." |
    | Script, the step's comment | "A row of the other dataset is read only where it was known before the cutoff ..., so that nothing recorded after the outcome reaches the model ... The one exception: where any of these is a date with no hour, the other dataset's rows of the cutoff's own day are read too." | "Only rows known before the cutoff are read. `known_at` says when a row of the other dataset was known, and the cutoff is the `outcome_time` of the row it is added to, or its `earlier_cutoff` where that is given and earlier." and, only where the run read some, "Rows dated the cutoff's own day are read too, where either has no hour, since the order can't be told: in the run, 629 rows read one." |
    | Log and Report, a link | "A value is read only where its time, baked_at, is before the cutoff of the Target's row, or on the same day where either of those two times is a date with no hour." | "Only rows known before the cutoff are read, and rows dated the cutoff's own day where either has no hour, since the order can't be told. baked_at says when a row was known, and the cutoff is the Target row's shipped, or promised where that is earlier." |
    | Log's dictionary, `outcome_time` | "...; only a row known before then is read, and it is empty where nothing is read by time" | "..., which is the cutoff: " and the rule; "empty where nothing is read by time" |
    | Guide, the Replay script | "reading only what was known before each row's cutoff: the time its outcome was recorded, or an earlier one the Run file names" | The rule, then "A row's cutoff is the time its outcome was recorded, or an earlier one the Run file names." |
    | The reason, a Derived set | "clean-orders-1 doesn't hold it, so it was made after prepare" | "it is a column of the Derived set periods-weekly-1, made after prepare. For models that can have a script, run explore again on clean-orders-1 without periods-weekly-1 in the Run file's inputs.derived_sets and without period among the Predictors" |
    | Note, Welch's ANOVA | "A group holds one value repeated, so its spread is 0 and Welch's ANOVA can't weigh it: it gives no p-value." | "north and south each hold one value repeated, a spread of 0, which Welch's ANOVA can't weigh. So it gives no p-value: read Kruskal-Wallis's test, run beside it." |
    | Note, Games-Howell | Nothing | "north and south each hold one value repeated, so nothing in the data says how far a difference between two of them could move: it has no interval and no p-value." |
    | Note, the F-test of two variances | "A group holds one value, so its spread is 0 and no ratio can be taken." | "north holds one value repeated, a spread of 0, so no ratio can be taken." |
    | Note, one standard deviation | Nothing | "weight holds one value repeated, so its standard deviation is 0, and nothing in the data says how far that could move: the test gives no p-value and no interval." |

  - **For the maintainer: the made Studies run at each push, not in the nightly.** `standard` runs a file's `slow` tests too, and the
    nightly runs only the files `standard` leaves out. To move them, add `test_replay_made_studies.py` to
    `tools/test_registry.py`'s `LEFT_OUT_OF_STANDARD_FILES`, which is outside this ticket's Files.
    There they would be a shard of about 12 minutes, or join a short one.
  - **Checks.** `near 090214e6` passed but for one timing test this ticket doesn't touch, `test_screens.py`'s of mutual information,
    which passes alone (2.28 times). The four Replay files pass with `--full` (their scaling tests left out), all ten kept made
    Studies among them, and `test_replay_joined.py`'s three scaling tests pass alone. All 40 made Studies weren't run again.
- 2026-12-26, builder. **For ticket 27, by each line of it.** Explore writes every script itself since 25.
  - *A recipe for every model, and both scripts from each:* the recipe and the script that rebuilds the model are written as the Report is
    published. **Left:** the script that predicts new rows, once 26 has it.
  - *Recipes and scripts in the packet, with a line each in the trace:* done, as `trace.json` lists every packet file with its hash.
    **Left:** a test that names a script's line there.
  - *One call builds a script again from a recipe, with no run and no Study:* done, `replay_script.write_script(path)`. **Left:** the same for
    26's script. From the run log alone, `replay_recipe.recipe_from_log` gives a model's recipe by its name.
  - *The Report links each model's scripts and says how to run one, and never that it matched:* it names them, points to the
    packet's `README.md` and says that the Toolbox hasn't run any. **Left:** a link to each script, on the Model card or the
    model's life; today one paragraph names up to three and gives the folder for the rest.
  - *A step the builder doesn't know stops that model's script alone:* done for a feature, an interaction, a class balance, a kind of model
    and a column no step makes; the reason is in the Report and the README. **Left:** a step `write_script` refuses, or a log that
    lacks a value, still stops the whole Report. 27 has to decide whether such a fault costs one script or stops the run.
  - *The numbers stay, marked as having none:* the numbers stay. **Left:** the Leaderboard and the Model card don't mark a model with no
    script; the card does only for a class balance.
  - *Tests:* scripts made again from the log byte for byte are held (`files_not_made_again`). **Left:** a run stopped and carried on writes
    the same ones, and an unknown step costs one model its script and nothing else.
  - *The offline policy finds no process started in `eda_helper/`:* it finds none today, and its test holds that.
  - *Time and disk space on the example Study:* above, for this ticket's scripts. **Left:** 26's.

- 2026-12-26, maintainer. The [byte check](../../byte-check/becad289-5d994a40.md) of 2c finds 356 of 3,439 files different: Replay scripts and
  recipes, the log's dictionary, and the pages that show them. No fit, score or table moved, the faster join's included.
- 2026-12-26, maintainer, merging with 34 and 42. `log_link` takes the parameters a script needs, so one function still writes every
  `link_used` row. R1 of `copilot/28` has its full sentence. `test_replay_made_studies.py` runs in the nightly, not at each push.
  **The ticket is done.**

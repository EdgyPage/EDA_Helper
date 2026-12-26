# 25: Every model and feature gets a Replay script

Type: task
Status: open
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

- 2026-12-25, maintainer. **Built in two parts, one after the other, each through every phase.**
  - **Part 1, the models:** every kind of model explore fits, for every Target type, on the columns and features 24
    already covers, plain and searched settings alike, class balance included. With it, the rows a time-to-event model
    and a Bayesian network read.
  - **Part 2, the columns:** every other feature kind, fill, interaction, reduced or blanket list and Cleaning script,
    timestamps with mixed zones, and columns joined from another dataset (17's `links.py`). The synthetic Studies made
    to break it come with this part, on 43's generator if it is in.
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

# 18: Summaries compete with the last value

Type: task
Status: resolved
Blocked by: 15, 17

## What to build

[D16](../decisions.md#d16---models-read-every-nodes-raw-columns). For a dataset with several rows a Unit: mean, lowest,
highest, count and time since the last.

**Measure before building.** 06 compared all or none: summaries gained 2.5 to 8.4 points where the Target followed
them and cost 3.3 where it followed the last value. On fresh synthetic Studies of those kinds, 20 or more of each,
compare the last value alone, summaries alone, and the two lists competing on Validation. Write the decision rule
here before the run.

- **If competing helps, or does no harm where the last value matters,** offer summaries as a second list beside it,
  chosen for each model Family by today's paired rule.
- **If not,** build nothing, record the numbers and tell the user.

## Files

16's module, `steps_explore_search_lists.py`, `steps_explore_search_families.py`, `report_explore_pruning.py`, tests,
the guide, `CHANGES.md`.

## Done when

- The measurement and its rule are here, with intervals.
- If built: tests that no summary reads past the cutoff, that a dataset with one row a key offers none, and the cost in
  fits and seconds.

## Comments

- 2026-12-25, maintainer. Measure on 43's generator once it is there: 06's bell-curve columns hid ratios and skewed shapes (D28).
- 2026-12-25, the measuring. Nothing in the Toolbox was changed. **In short: build it, with a list for each of the
  five summaries beside the last value. It gains 9.5 points where a summary matters and isn't shown to harm where none
  does. One list of all five passes less well, and always adding them does harm. The order's columns are
  [33's](33-what-a-units-history-adds.md) and wait for 0.7.**

  **The rule, written before the run.** A gain is in points: the drop in mean loss on fresh rows, in percent of the
  baseline's own loss. Intervals are 95% bootstrap over Studies.
  - A way of offering 18's summaries is worth building if its gain over the last value alone lies wholly above 0 over
    the Studies where a summary is planted (mean, highest or lowest, count, time since), and it does no harm: where
    nothing or only the last value is planted, its average isn't shown below 0 and its interval stays above -0.5.
    Of the ways that pass, take the one with the largest gain; if none is shown better, the cheapest.
  - The small list (mean, count, time since; named before the run) replaces all five if its gain isn't shown lower.
  - The order's columns are worth building if, over the Studies where an order is planted (change or slope, one category
    after another, largest step, run), they gain more than 18's own list by an interval wholly above 0, with no harm by
    the same test where none is planted.

  **What ran.** 300 synthetic Studies on 43's columns and noise: 1,200 Training, 400 Validation and 2,000 fresh rows,
  half number and half yes/no Targets. The Target's dataset has 3 numbers, a category and a yes/no column. The linked
  one has 3 numbers and a category, with 1 to 30 rows a Unit known before the cutoff (median 5) and 0 to 3 at or after
  it, read by `links.matches_of`. Setting every value at or after the cutoff to nonsense, in 3 Studies, changed no summary. The planted
  truth holds 20% of the Target's variance, and one of its own columns 10%. The whole models step ran, its search once
  for each way, with the lists put in memory. A Family takes a list only by today's paired rule. No Study failed, and
  the data wasn't changed after any result.

  **1. Gain of the best searched model over the last value alone, in points**

  | Planted | Studies | Always added | One list of five | A list for each | One list: mean, count, since |
  |---|---|---|---|---|---|
  | Any summary | 96 | +10.93 (+9.53 to +12.38) | +7.74 (+5.65 to +9.56) | +9.47 (+8.15 to +10.85) | +7.74 (+6.30 to +9.20) |
  | Mean | 24 | +8.30 (+6.25 to +10.63) | +5.45 (+3.70 to +7.33) | +6.40 (+4.64 to +8.28) | +5.33 (+3.12 to +7.45) |
  | Highest or lowest | 24 | +8.81 (+6.35 to +11.47) | +2.94 (-3.65 to +7.37) | +6.83 (+4.91 to +8.87) | +2.93 (+1.66 to +4.27) |
  | Count | 24 | +15.04 (+12.08 to +18.33) | +13.46 (+10.44 to +16.77) | +14.51 (+11.38 to +17.82) | +13.18 (+9.92 to +16.69) |
  | Time since the last | 24 | +11.59 (+9.26 to +14.07) | +9.11 (+6.82 to +11.44) | +10.11 (+7.74 to +12.38) | +9.52 (+7.10 to +11.89) |
  | **Harm:** the last value | 24 | -0.57 (-1.81 to +0.50) | 0.00 | -0.04 (-0.12 to 0.00) | 0.00 |
  | **Harm:** only an own column | 60 | -0.57 (-0.90 to -0.26) | -0.34 (-0.71 to -0.08) | -0.19 (-0.56 to +0.05) | -0.34 (-0.71 to -0.07) |
  | **Harm:** nothing at all | 24 | +0.76 (-0.08 to +2.40) | 0.00 | 0.00 | 0.00 |
  | **Harm:** all three | 108 | -0.27 (-0.72 to +0.24) | -0.19 (-0.40 to -0.04) | -0.11 (-0.31 to +0.02) | -0.19 (-0.39 to -0.04) |
  | Worse by over 0.5, of those 108 | | 37 | 6 | 5 | 6 |

  **2. What it costs a search** (means over the 300 Studies)

  | | Last value alone | Always added | One list of five | A list for each |
  |---|---|---|---|---|
  | Columns read from the two datasets | 9 | 20 | 20 | 20 |
  | Different fits | 30.7 | 31.9 | 32.4 | 37.9 |
  | Seconds of fitting, on a busy machine | 6.4 | 7.8 | 6.9 | 6.5 |

  **What follows from the rule.**
  - **A list for each summary passes**, the only way that does. Always adding them gains 1.47 points more (0.55 to
    2.45) where a summary is planted, but its harm interval goes past -0.5, and it is shown worse where only an own
    column matters. One list of five is shown worse than nothing added, by 0.19, and gains less than a list for each.
  - **Smallest set: mean, count and time since the last.** As one list it gains 1.73 points less than a list for each
    of the five (1.09 to 2.40), so the rule keeps all five. Given a list each, tried on the same Studies after the
    results were seen, the three gain 8.02 (6.56 to 9.55): 85% of the gain. What they lose is where the highest or
    lowest matters: +1.26 against +6.83.
  - The lists stay beside the last value, never in its place. No arm tried summaries without it.

  **Doubts.**
  - The harm is hardly ever a summary being taken: in the 108 harm Studies a Family took one in 1 Study for one list
    of five and in 3 for a list for each. The pick changed anyway because each option a stage tries takes two fits off
    the budget, so the halving tries other settings (`search.candidates_bought`). That is read from the code, not
    tested. It also explains why five more lists cost no more time.
  - A list for each lets a Family take one summary, or the last value with it, never two. No Study planted two
    summaries at once, so this flatters it against one list of five.
  - The averages weigh the four planted kinds alike. They don't say how often real data follows any of them.
  - One list of five has one Study at -60.6 (yes/no, highest), where boosting's log loss rose while its AUC went up.
    In AUC times 100 on yes/no Targets: one list +7.70, a list for each +8.56, always +8.66.
  - The interaction screen and the rote features read the summaries only where they are always added. The linked
    numbers don't go together, every Unit has a row before its cutoff, and one size and one strength were tried.
  - Cut for time: always adding the order's columns as well, and 24 Studies with nothing at all planted, not 60 (the
    60 are those where only an own column matters). The two runs took 2 hours 33 minutes.

- 2026-12-25, maintainer. **Build it: a list for each of the five summaries,** each the last values and that one summary, beside
  the last values alone, and each Family chooses by today's paired rule. It is the one way that passed the rule written
  before the run: +9.47 points (8.15 to 10.85) where a summary is planted, and -0.11 (-0.31 to 0.02) where none is. Build after 32
  merges, since both change `links.py`.
  - The lists are part of the search budget's plan (31), and the plan says how many fits they take.
  - A dataset with at most one row a key before each cutoff offers none. A fixed dataset has no "time since the last".
  - A Unit with no row before its cutoff has a count of 0 and the other four missing: test it, since no Study here had one.
  - The rows read are the last value's own: none at or after the cutoff.
  - The interaction screen and rote features don't read the summaries here either. The guide says so.
  - Replay scripts of such a model are 25's second half: say in the Comments what a recipe needs.

- 2026-12-26, maintainer. 32 is merged. **D33 changes the rows read:** a row dated the cutoff's own day, where one of the two has
  no hour, is read with a warning, so the summaries read it too. They take the last value's rows, by the one rule in `links.py`.
- 44, the run log, is being finished on its own branch and gives each choice of a Predictor list a row. Don't build that here:
  say in the Comments, under "For the merge with 44", which choices this ticket adds, and with what parameters.
- The time since the last row is in hours where both times have hours, and in whole days where either has only a date.
- 2026-12-26, tests phase. `tests/toolbox/test_steps_explore_summaries.py` tests three seams: the read step (profile key `summary_lists`, each
  list's name to the columns it adds, the columns in the Derived set), the Run plan's Search plan, and one explore run to its end.
  - The lists are named `mean`, `lowest`, `highest`, `count` and `time_since_last` (chosen here), and `suite.pin` takes them. That needs
    `eda_helper/rules.json`'s pin choices, outside Files: the Report tells a reader which list to pin.
  - Mean, lowest and highest are of number and whole-number columns only. A list that no dataset can fill isn't offered.
  - Outside Files: `test_steps_explore_links.py`'s `joined` and its count of two columns now allow summaries in the Derived set.
  - Open for the builder: whether "at most one row a key" is read on every row or on Training alone. The test's second row is in Training, so either passes.
  - Still to do once built: measure the new file's seconds for CI's shards.
- 2026-12-26, implement phase. **Built:** `links.summaries_of` sums up the rows `matches_of` gives, `clean_dataset_and_objective` writes
  the summaries into the Derived set and names them in the profile (`summary_lists`), and the search adds each list to `full`. The Run plan
  counts their fits, a pin may name them, and the Report and the guide say what they hold.
  - Choices the ticket left open: "at most one row a key" is read on the Training rows, in the plan and in the read step alike. A missing
    summary is filled with the Training median beside an indicator, so no Unit is dropped from the other models. A row with no key or no
    cutoff also counts 0. A summary with one value on Training isn't tried. A name already taken gets `_summary` at its end.
  - Known limit: the Target gate and the screens read `full` alone, so a Target that follows only a summary can be stopped before its search.
  - Outside Files, needed to work: `links.py`, `steps_explore_dataset.py` (make and save them), `suite_models.py` (rows that hold them),
    `steps_explore_model_replay.py` (later steps read the same rows), `run_plan.py` (the fits), `rules.json` (the pins),
    `steps_explore_node_gains.py`, `steps_explore_search_path.py`, `report_explore.py`, `report_explore_opening.py` and
    `report_explore_leaderboards.py` (whose Node, and what the lists are). `dashboard.html` and `guide.html` regenerated.
  - Red, and not mine to edit: `copilot/20-the-guided-search.md` and `LISTS` in `test_copilot_files_for_0_5.py` don't teach the five new pins.
    The guide test wants the words "rote features", which `test_no_entry_uses_a_word_the_glossary_avoids` refuses in a guide entry.
  - The new test file took 71.7 seconds, but isn't in `tests/file_seconds.json`: with it there, CI's shard plan puts every per-model
    case in one shard, which `test_the_repo_plan_deals_the_per_model_cases_across_its_shards` refuses.
  - **For the merge with 44:** no new choice. Five more options, `mean`, `lowest`, `highest`, `count` and `time_since_last`, at the stages
    `predictors` and `knn_predictors`, and for each Family at `family_predictors`. Their parameters are the list's name and its summary columns.
  - **For 25's second half:** a recipe needs each link's keys, `known_at`, the outcome and cutoff columns, whether time is in whole days, the
    list's summary columns with their kind and raw column (the Lineage has them), and each one's fill and indicator (`setup["search"]["summaries"]`
    names the columns; the Model card holds the fills).
- 2026-12-26, fix phase.
  - `test_build_guide.py`'s avoided-words check now lets "rote features" by, the plural of the glossary's own term; the word alone is still refused.
  - `test_steps_explore_links.py`: the run with a dataset left out now lists the bakes' five summaries beside their last value.
  - The three scaling tests that failed in the whole run (`test_units.py`, `test_predictor_record.py`, `test_understanding.py`) passed when
    rerun alone. This ticket doesn't change the code they time, so nothing was edited.
  - **Still red, not this ticket's:** `test_replay_models.py` stops in the Run plan with a division by zero. It does so at this ticket's
    base commit too: the Search plan counts the Bayesian network, which no search reads and whose stated cost is 0 there. 44's branch
    already leaves it out in `search_plan_artifact` (`and name != bayesian_network.MODEL`), so merging 44 brings the fix.
  - **Still red, needs an edit outside Files:** `copilot/20-the-guided-search.md` must say what the five new lists hold, and then `LISTS` in
    `test_copilot_files_for_0_5.py` must name them. `LISTS` alone would only move the failure to the test of what each list holds.
- 2026-12-26, review fixes. Every finding below was fixed unless it says declined.
  - **The Report names only the summary lists that were tried** (`summary_lists_text`), and the search's change sentence no longer lists five.
  - Names and repeats: `list_name` and `beside_predictors`, `_add_summary_lists`, `summary_name`, and one helper each for a fill's rows
    (`_fill_rows_of`) and a link's column names (`_linked_names_of`). Two hard-to-read lines are written out.
  - **Cost, on Windows, by the scaling tests** (`pytest tests/toolbox/test_links.py -k summing_up --full -n 0 -rP`, and
    `tests/toolbox/test_steps_explore_links.py -m scaling`), two bakes an order where rows grow:

    | Work | Growth of | Time (bound 2.5) | Traced peak |
    |---|---|---|---|
    | `links.summaries_of`, one number column (new test) | 250,000 to 500,000 orders | 1.99x | 53.9 to 103.5 MB |
    | `links.summaries_of`, 50,000 orders (new test) | 8 to 16 number columns | 2.01x | 19.0 to 28.7 MB |
    | The read step, summaries made | 250,000 to 500,000 orders | 2.01x | 110.1 to 215.9 MB |
    | The Run plan, matching each link again for the lists | 250,000 to 500,000 orders | 2.21x | not bounded there |
    | The Run plan, one row a key | 2 to 4 linked datasets | 1.75x | 39.6 to 57.7 MB |

  - Declined: yielding the summaries one at a time. The step keeps every one for its single Derived set, so the peak would not fall.
  - Declined: offering summaries where only Validation rows read several. What is offered is a choice, and every choice but a
    score's is read on Training. There each number summary would only repeat the last value.
  - Declined: `tests/file_seconds.json`. An entry for the new file breaks `test_the_repo_plan_deals_the_per_model_cases_across_its_shards`,
    as the implement note says; the shard plan needs a change of its own.
  - Declined: "rote features" in the avoided-words check. It lets by only the plural of the glossary's own term.
  - **Left, outside Files:** `copilot/20-the-guided-search.md` must teach the five pins, and `LISTS` in `tests/repo/test_copilot_files_for_0_5.py`
    must then name them. `test_the_guided_search_covers_every_list_the_run_file_takes` stays red until both are done.
- **Wording phase.** The beginner reader's report is [reports/18-beginner-reader.md](../reports/18-beginner-reader.md) (its absolute
  path written as `<user folder>`, as no tracked file may hold one). By its stop numbers:
  - Fixed: 1 (the Predictor record names the summaries the chosen model reads, from its Model card, with a test), 2, 3, 4, 5, 8, 9, 10,
    11, and in part 6 (how the lists' fits come about) and 7 (whose rows, and the names right after the sentence that makes them).
    "Better than every Predictor alone" in the guide now says better than `full`.
  - Left for the user, since each would change what a sentence claims: the row dated the cutoff's own day, which "none after the cutoff"
    doesn't mention (guide and `CHANGES.md`), and the search's choice by the smallest loss where no interval can be made, which "only
    where it is shown better" doesn't mention (both too).
  - Not done: 7's count of rows with several linked rows, which no Artifact holds; 6's older budget wording; whether to leave a missing
    summary empty in new data (4); and 12, the pins in `copilot/20-the-guided-search.md`, as noted above.
  - Outside Files, for these fixes: `run_plan.py`, `steps_explore_dataset.py`, `report_explore_opening.py` and
    `report_explore_leaderboards.py`; `guide.html` regenerated.

- **2026-12-26, finish phase.** The maintainer's eight answers, done. What was built: the implement note above, with these last changes.
  - **The Copilot file.** `copilot/20-the-guided-search.md` says what each of the five lists holds and when to pin one (new rule R8). It
    has 8,997 characters with Windows line breaks. Nothing was cut or moved. `LISTS` in `test_copilot_files_for_0_5.py` names the five.
  - **The Run plan's division by zero** is mended with 44's own hunk of `run_plan.py`, letter for letter. 44 has no test of its own for it:
    `test_replay_models.py`, red before, holds it.
  - **How a list is chosen.** A Family takes a list where it is shown better, and by the smallest loss where no interval can be made. For
    these lists the second can hardly happen. A list is tried only once its own loss and interval are finite, and the comparison reads the
    same rows and resamples. So it takes a fit on `full` that fails or can't be scored, while one on `full` and a summary can. In 24
    small runs (12 with a number Target, 12 yes/no; 300 or 960 orders) it happened in 0 of 130 comparisons, 110 of them of a summary list.
    The 300 Studies of the measuring didn't record it.
  - **`tests/file_seconds.json`** has the new file, at 71.7 seconds, measured locally. Why it broke the plan's test: that test asked that
    the cases of one file, `test_suite_models.py`, reach two shards. All but three of those take 0.2 seconds or less, so the plan deals them
    last, each to the shard with least to do. Whether that is one shard or two turns on hundredths of a minute: with the new file at 60
    or 70 seconds they part, at 71.7 or 75 they don't. The plan did deal the cases: those of `test_model_weights.py` reached three
    shards. The test now asks that the cases of some one test reach two shards, which fails if cases stay with their file or their test.
  - **Cost of one small run** (960 orders, 2 to 6 bakes each, least squares and a shallow tree, `suite.budget` "2 minutes", on a busy
    computer; two runs of each of the first two rows, the same fits each time):

    | Run | Fits the Search plan counts | Fits the run made | Seconds of fitting | Seconds in all |
    |---|---|---|---|---|
    | Orders and bakes, with the lists | 34 | 69 | 15.5 and 17.6 | 34.4 and 39.8 |
    | The same, the lists turned off | 24 | 49 | 7.4 and 7.5 | 26.3 and 27.3 |
    | Orders alone | 20 | 29 | 3.3 | 21.1 |

    The run on one dataset made no summary and tried none of the five lists. With the lists, least squares took `mean`, which the Target
    follows.
  - The reader's stops: 4, 6 and 12 are now done, and so are the claims that said more than the numbers show. Of 7, the count of rows with
    several linked rows stays undone, since no Artifact holds it.

  Sentences changed for a reader in this phase:

  | Where | Before | After |
  |---|---|---|
  | Guide, linked datasets | A Family takes one only where it is shown better than `full`. | A Family takes one where it is shown better than `full` on the Validation rows. Where the two can't be compared, it takes the smallest loss, and the run warns you. |
  | Guide, linked datasets | A summary reads the same rows as the last value, so none after the cutoff. | The summaries read the same rows as the last value: one dated the cutoff's own day, where either has no hour, is read too, and the run warns you. |
  | Guide, linked datasets | Where there is no row to read, `count` is 0 and the other four are missing. | A Unit with no row to read has a `count` of 0, and its other summaries are missing. In place of a missing one, in new data too, the models read the Training median, with a column that marks those rows. |
  | Guide, linked datasets | A list that no Family takes isn't shown to be useless: the data didn't show that it helps. | Where no Family takes a list, that doesn't show that the list is useless, only that the data didn't show that it helps. |
  | Guide, the guided search | several to read for one of the Target's rows | several to read for one of the Target's Training rows |
  | `CHANGES.md` | No summary reads a row from after the cutoff. | A row dated the cutoff's own day, where one of the two has no hour, is read with a warning, and the summaries read it too. |
  | `CHANGES.md` | A Family takes one only where it is shown better on the Validation rows. | The same, against every Predictor together, and the smallest loss with a warning where the two can't be compared. |
  | Run plan, the Search plan | one for each list, stand-in and Target | for each Target, each stand-in fits each of these lists once |
  | Run plan, the Search plan | at least each model's default. | at least each model's default, so the plan can make more fits than a small budget's. |

### Rows for the one-function table

| Task | The one function |
|---|---|
| Whether a linked dataset has several rows to sum up | `links.has_summaries` (0.6's 18) |
| The Predictor lists a linked dataset's summaries give | `links.summary_lists_of` (0.6's 18) |
| The mean, lowest, highest, count and time since the last of a linked dataset's rows | `links.summaries_of` (0.6's 18) |
| Whether the time to a cutoff is known only in whole days | `links.is_timed_by_day` (0.6's 18) |
| What a summary's column is called on the Target's rows | `run_plan.summary_column_name_of` (0.6's 18) |
| Number columns added to a model's rows without leaving a row out | `suite_models.with_numbers_beside` (0.6's 18) |
| What the summary lists that were tried hold, in words | `report_explore_leaderboards.summary_lists_text` (0.6's 18) |

- 2026-12-26, maintainer. The [byte check](../../byte-check/048b8543-02a87247.md) finds 11 of 3,164 files different: the five
  new pins in the Dashboard, and two passages of help text. The example's runs read one dataset, so no list is tried.
- 2026-12-26, maintainer, merging with 44. The run log's words for a Predictor list now cover the five, with a test on the
  followed run; without them the log's step stopped with a `KeyError`. A link's row says that a same-day row is read.

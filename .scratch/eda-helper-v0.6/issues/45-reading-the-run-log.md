# 45: A page and a Copilot file that read the run log

Type: task
Status: resolved
Blocked by: 44

## What to build

Added 2026-12-25 by [D31](../decisions.md#d31---one-log-of-every-decision-in-a-submodule-of-its-own).

- **A page in every Report,** "How this run decided": the log as a table to filter by action, Target, model, column and
  who decided; and one model's life from first fit to its place on the Leaderboard, each step with its reason and a link to
  its evidence. A Leaderboard row and a Model card link to their model's life. It loads nothing from outside its file.
- **It reads the log and adds nothing:** every sentence is the log's own reason or its action's meaning.
- **A Copilot file** that teaches how to read the log: follow a run, follow one model by its identifier, say why a model
  was dropped or a column left out, and say when the log doesn't hold the answer. With its tasks, dev and held out.

## Files

A new Report page's module, `page.py`, the Report's index and model pages, `copilot/`, `tools/copilot_tasks/`, tests, the
guide, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: each filter; a model's life holds every row of its identifier, in order; the offline policy passes.
- The beginner reader can say why one named model was dropped, and who left one column out, from the page alone.
- The Copilot tasks are measured with 30's sweep.

## Comments

- 2026-12-26, maintainer. 44 is merged. Its Comments hold a list "For ticket 30" of what the Copilot files should say: this
  ticket's file takes the log's part of it. `run_log.follow_model`, `follow_column` and `follow_file` are the ways in.
- The example's searched explore run logs 377 rows, so the page needs its filters from the start, and opens on what a person
  would ask first: the model picked for each Target and why, and what was left out. The whole log comes after.
- Only explore's log holds its own choices so far; prepare's come with 25, effects' and experiment's with 34, and the rest with
  35. For those the page says what the log doesn't hold, in the words of the packet's `README.md`.
- 40 (the reader's notes) is finishing beside this one and changes the page shell in `page.py` and `report_pages.py`: keep the
  change there small. The new page takes the overlay as any other page does.
- The Copilot files' 9,000-character limit is for editing: split or add a file, never cut teaching to fit. The tasks are written
  here and measured with 30's sweep.
- 2026-12-26. **Tests phase.** `tests/toolbox/test_report_run_log.py` tests the Topic "How this run decided" as published from a log
  made there (its docstring sets the page's `data-` attributes): each filter, each model's life, what it opens on, no sentence but the
  log's, what the log leaves out, the page and offline rules. Six more in `test_run_log.py` test a real explore Report: the links from
  Leaderboard rows and Model cards. `tests/repo/test_copilot_run_log_file.py` tests `copilot/28-the-run-log.md`, its way there and its tasks.
  - A rough stand-in page, kept outside the repo, passed every page test it built for, so the failures are the missing page.
  - For the builder: a link to a life makes a Report that leaves the page out (`report.topics`), and a shared copy without it
    (`report_share.py`), refuse with "Missing or escaping Report evidence". A test holds each.
  - A life holds every row of its identifier, as "Done when" says, so also those a later row replaced, each naming that row.
    `follow_model` leaves those out, and refuses a model that was refused and never fitted.
  - No test runs the filters' script: the tests read the choices, the rows' attributes and what the script names. Try it in a browser.
  - Outside Files: `test_report_run.py`'s glossary test now asks for both Topics on the run, and `end_to_end.py` checks this page too.
- 2026-12-26. **Implement phase.** `eda_helper/report_decided.py` is the Topic; every Workflow contributes it before "How this run ran". A
  link to a life is written as `#life-<identifier>` and pointed at its page once the pages are cut (`resolve_life_links`, called by the
  publisher and the share); where there is no life to open, its words stay as plain text. The filters' script was tried in Chrome on the
  tests' log: each filter and two together leave the right rows, and a link to a life opens its fold.
  - Choices the ticket left open: a life holds its model's own rows alone, not its Target's or its columns'; parameters show folded in a
    life, and the table leaves them to `run-log.csv`; "left out" also lists accepted `drop:`, `prune:` and `leave_out:` Proposals and rows left out.
  - `test_a_report_whose_topics_leave_the_page_out_links_no_model_s_life` also failed on "The Predictor order_value links no Lineage": only
    the page "What explore read" linked a Target's Lineage. A Model card now names its Target, linked, beside its identifier.
  - Outside Files, needed for the page: `report.py` (the log and Workflow in `ReportLinks`), `report_publish.py`, `report_share.py`,
    `report_pages.py` (the filters' script, on this page alone), `report_topics.py`, `workflows.py`, `run_log/actions.py` (`held_by_log`).
  - Outside Files, routine: `toolbox_registry.py`, `test_registry.py` and `test_public_names.py` name the new files; `guide.html` and
    `dashboard.html` made again; `docs/copilot-eval.md`'s counts; `docs/main-readme.md`, one sentence; `tests/file_seconds.json`.
  - The tests phase's Leaderboard test read its CSV with `pd.read_csv`, which the offline policy refuses. It now reads the same rows with
    the walk's own `table`; what it asserts is unchanged.
  - In `copilot/00-start-here.md`, five file lines whose words only repeated the file's name lost them, to make room for file 28's lines.
- 2026-12-26. **Fix phase.** The page now says on each of its pages that it draws no graph and why (`Topic.no_graph`, a new field in
  `report_topics.py`, shown by `report_pages.py`). The pattern that reads a link to a life is made from `page.link_html`.
  - Expectations changed: `test_report_explore.py`'s essential-graph check passes over a Topic that says it draws no graph (not run
    here, as its walk takes many minutes). `test_run_tests.py`'s shard check counts every per-model test's cases: at the base one
    2.7 s case alone put `test_suite_models.py`'s in a second shard, and the new test files' times moved it.
  - `test_links.py`'s scaling test passed when run alone (2.40x, bound 2.5x), and this ticket doesn't change `links.py`.
- 2026-12-26. **Review fixes.** Fixed: the names, the unpicked expressions and the pattern (Standards 1 to 4), the terms file 28 uses,
  and the five descriptions gone from `copilot/00-start-here.md`: each file's line says what it is for again. Room for them came from
  words that repeat a file's own name.
  - A pruning Proposal's id names its whole group. The log's `proposal_accepted` row now says which columns it drops,
    `columns_dropped`, and the page and file 28's R6 read it. Outside Files (`run_log/log.py`, `actions.py`), since without it neither can
    say who left out which column. A changed answer has `new_value`, the columns kept, which both now give.
  - A life ends with a link to its Target's Leaderboard. The log holds a place only for the model picked, and the page adds none.
  - New scaling tests double the log's rows, for the Topic's time and its memory. Declined: a flat peak, since the page holds the whole log.
  - Declined: the check for ` data-filter=` in `PageAssets.render`. A page is cut from rendered HTML, and its print CSS and Citations
    are found the same way.
  - Declined: moving the model links out of `report_explore_settings.py`. One function writes a model's name cell, with both its links.
  - The beginner reader's report is a later phase's.
  - Rows for the one-function table:

| Task | Function |
|---|---|
| A link to a model's life in the run log | `report_decided.life_link` (0.6's 45) |
| Those links pointed at their pages, or left as words, in a page made or shared | `report_decided.resolve_life_links` (0.6's 45) |

- 2026-12-26. **Wording phase.** The beginner reader's report is
  [reports/45-beginner-reader.md](../reports/45-beginner-reader.md), verbatim but for its absolute path, written as `<user folder>`.
  - Fixed on the page: a changed pruning answer says its new value is the columns to keep (stop 7); the filter note says how to find a
    Proposal about several columns, where a replaced row names the later one, and where to read what an answer means (10, 11); a life's
    intro says what follows a model's name and where the parameters are explained (12, and the pointer of 2).
  - Left for the user, since each changes what a sentence claims or what the page shows: stops 1, 3, 4, 5, 6 and 9, the readable
    settings of 2, and the reasons of rows 142, 308 and 357.
  - No change: 8 (new logs name the columns, and file 28's R6 covers the rest), 13, and 14 (the version is the user's).
- 2026-12-26. **Fix phase, after the wording.** The note that the page draws no graph now ends each of its pages: at the top it put
  prepare's and periods' pages past 60 words before the first Headline. `guide.html` made again.
  - `test_report_explore.py`'s byte-for-byte test now gives its rebuild the run's own log. It rebuilt in a folder with none, so the
    links to each model's life came out as plain text. What it asserts is unchanged.
- 2026-12-26. **Finish phase, on the maintainer's answers to the reader's stops.** What the code does, where a stop asked:
  - Stop 1. Two things shared `model_refused`. A check of k-nearest neighbours refuses the model for a Target: its fits are made, then kept out of
    the scores, the ranking and the saved models, and the score in the reason is the check's own. That keeps the name. A fit with a missing chance on
    Validation can't be scored: that is `model_not_scored` now.
  - Stop 3. A model the search fits reads its Family's list, not the list its stand-in chose, and the log held no Family's choice. It has a
    `predictor_list_chosen` row for each Family now, with `family` and `columns_left_out`. k-nearest neighbours' own list and a choice to go without the
    rote features have `columns_left_out` too. `columns_not_offered`, by the person, names the columns the Run file doesn't offer a Target. The column
    filter finds every row about several columns. On the example's searched run, `distance_km` has 12 rows. A column prepare left out is on prepare's page. Every other column of the example's Clean dataset
    is read or named for each Target, but the three that say how the Split was drawn.
  - Stop 4. Prepare's log holds each column a person left out by accepting its Proposal, the only way prepare's export drops one. It doesn't hold
    the rows left out, nor a column a Cleaning script removed. The page, the packet's README and file 28 say so.
  - Stop 5. Another fit of a dropped model gives its own score and the baseline's. Stop 9: a category is one column for each level but its first
    (`reduction.fit_neighbour_space`). The log's reason says it, not the Model card's, which a test holds to 130 words.
  - Outside Files, needed for the log to name the columns: `steps_explore_search_families.py` and `steps_explore_search_rounds.py` (a Family's reason and
    what its list leaves out, saved with the search's record), `text.py` (`signed_number_text`), `run_log/log.py` (one word), `report_pages.py` (one style).
    That record is in the packet's `profile/models-<target>.json`, so the byte check shows it changed there.
  - For 25: `actions.py` gains two actions, `columns_not_offered` and `model_not_scored`; `log.py`'s `_WHICH_CHOICE` gains "family".
  - Expectations changed: `answers_to` in `test_run_log.py` passes over a person's row that answers no Proposal; the "no log" sentence names no version.
  - `test_report_explore.py::test_each_topic_draws_its_essential_graph` and the byte-for-byte test beside it ran by node id: both passed.
  - The Topic's two scaling tests, run on a busy machine. Time, 1,000 to 2,000 rows (bound 2.5x): 2.54x, 1.87x and 1.18x with both tests; alone after that
    miss, 2.01x, 1.95x, 2.03x and 1.77x. Memory (bound 2.5x) passed three times, and measured three times more it grew 2.00x each time.
  - In Chrome, on the example's searched run (390 rows): each of the five filters leaves the right rows, by script and by the keyboard alone (Tab, then the
    arrows); Enter on a leaderboard's link opens that model's life and going back returns to the row; it prints, filtered or not, with folds as they stand. The
    life's title was hidden under the view bar: a link now stops below it. Alt+Left itself wasn't tried, since the headless browser doesn't take it.

| Where | Before | After |
|---|---|---|
| `model_refused` | A fit was refused, so it has no score. | A check of k-nearest neighbours refused that model for a Target. The fit was made, and was then left out of the scores, the ranking and the saved models. A score in the reason is the check's own, on a sample or a list that can differ from the fit's. |
| `model_not_scored` | (the same action) | A model was fitted but couldn't be scored on Validation, so it has no score and no rank. |
| File 28, R5 | If it is `model_refused`, it was never fitted. | `model_refused`: a check refused k-nearest neighbours for the Target. The fit was made, then left out of the scores, the ranking and the saved models. |
| A pick | X ranks first on Validation, the part that chooses the model. | ... Its median error is 45.33. The next model, Y, has 45.53, so the first is 0.2016 lower, which is better. Their intervals overlap, so this doesn't show that the first is the better model. |
| A pick for a class | X ranks first on Validation ... | For the class Low, X ranks first on Validation ... |
| A dropped model | gain ... is above −0.001 (95% interval ...) | gain ... is −0.0002835 (95% interval ...). It did worse than the baseline there. |
| Its unranked fit | This run dropped M: its best fit, X, wasn't shown to beat the baseline ... (X's numbers) | Y has no rank, since the search dropped its model, M, judged by its best fit, X. This fit's own log loss on Validation was 1.224, against the baseline's 0.9773. |
| The check's columns | by the 22 columns of its full list | ... A number Predictor is one of the columns the check read, and a category is one for each of its levels but the first. |
| A stand-in's list | chose a list of Predictors, for the models that take its choice | chose a list of Predictors ... The models the search fits read their Family's list, which has a row of its own. |
| Prepare's log | doesn't hold ... which columns and rows were left out, and what a Cleaning script changed | A column that you left out by accepting its Proposal is among your answers. It doesn't hold ... which rows were left out, and what a Cleaning script changed, such as a column it removed |
| Explore's log | (nothing) | A column that prepare left out isn't in the Clean dataset: the prepare run's own log says who left it out. |
| No log | Runs before EDA Helper 0.6 wrote none. | Runs before the run log was added wrote none. |
| Left-out models | two lines for one model | one line: model dropped, by the Toolbox, row 183, and model unranked, by the Toolbox, row 186 |
| Under Columns | (nothing) | What the search chose leaves a column out only for the models that read that choice. Another model can still read it. |
| Filter note | The column filter doesn't find a Proposal about several columns: look for its id ... | The column filter also finds the rows about several columns, such as a choice that left some out. |
| A life | its rows alone | opens on what it reads, its settings in words (those changed first, each with its default), its gain and the score that ranks it |

  - **`copilot/00-start-here.md`**, each line the build trimmed, against the base. All are back word for word. `28-the-run-log.md`'s line and P27 stay.

| Line | What the trim lost | Verdict |
|---|---|---|
| 02, 03, 05, 06, 19 | words that repeat the file's name | no fact lost; put back |
| 10 | the case: a cell that shows a Model card | lost; put back |
| 11 | what is compared: runs | lost; put back |
| 12, 13 | that the file covers the run, not only its Run file and Report | lost; put back |
| 20 | the Guided search's name | lost; put back |
| 21, 22 | what the file is for: a Clean dataset as CSV, a periods run | lost; put back |
| 23 | the heading's own words, "Questions worth asking" | lost; put back |
| 24 | the pointer: loaded with this file | weakened; put back |

  - Moved from file 00's Index: P15's "use 05 and 15 together" and P22's "use 01" to start a run alone. Both are rules between two Index lines, and file 24 holds
    both (R6 and R7). With line ends counted as the test does, 00 is 8,966 characters, and 8,975 once dev's "Notes" is merged in.
  - From file 28 to 17: Segment, Lead and Period. Search, Leaderboard, Model card and Cleaning script were there already. 28 points there. 28 has two more tasks,
    T2811 (dev) and T2812 (held out), on a column a choice left out.

- 2026-12-26, maintainer. The [byte check](../../byte-check/af5a6c62-0320242b.md) finds 116 of 3,205 files different: the new page and
  the pages that list or link to it, the log, its dictionary and README, each Family's list in the profile, and the reasons
  of three models with no rank. No score, setting or rank moved.
- 2026-12-26, maintainer, merging with 25's part 2a and 40. `steps_explore_run_log.py` passed 1,000 lines, so its rows on the search are
  now `steps_explore_run_log_search.py`, with no row changed. R23 of `copilot/24` says the same in fewer words.

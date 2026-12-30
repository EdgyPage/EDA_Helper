# 30 · Trace a model set from one Run log

Type: task
Status: resolved
Blocked by: 05

Design decisions · [D36](../decisions.md#d36---q1), [D37](../decisions.md#d37---q2), [D38](../decisions.md#d38---q3)

## What to build

**In the one search:** the record of every branch: what was offered, on what evidence, what was fitted, what was taken, and what pruning took away.

43 draws the whole search from this record, so it must hold every branch, move and reason that page shows.

Record each offer, refusal, skipped family, sample, cache hit, attempt, comparison and decision with the keys from 05. Retain parent branch, depth, round, membership, data dependencies, full-precision scores, direction, units, gain, tolerance and reason. Write one frozen set record from those actions. The register, Report, prediction recipe and Replay all use those keys. Project only the material needed to serve new rows. Preserve previous packets. A newly requested evaluation gets a separate record.

## Scope

Extend Run log actions, Explore writers and existing packet readers. Keep one history. Track the storage and time added per fit.

## Done when

Resume at a branch and obtain the same sequence. Reorder predictors and preserve eligibility and documented ties. Locate a skipped sibling, an unsupported branch, a cache hit and a losing fit with lower Training loss. Two sets may share a fit. An old packet opens with explicit unavailable evidence. Changing presentation leaves predictions identical.

## Comments

- 2026-12-30, from 39: Codex's logging patch, held on `research/v07-explore-log` (8 files, +177 lines), still applies cleanly to 0.6's finished code. It logs the best fit of each model in each cycle on Training and Validation (`search_progress`). Read it for that,
  and write it again on 40's one place where a fit begins, with a row for every fit and branch. Its rows for the leader alone wouldn't draw 43's page.
- 2026-12-30, from [05's reader](../reports/05-beginner-reader.md), for this ticket: a fit replaced after a Decision has the same full name as the one before, and nothing says which stands. The register should. And dozens of rows read "to check a feature": the full name should say which feature.
- 2026-12-30, maintainer, before the tests phase, **what is ready.** `moves.Record` holds each offer, fit, read and choice of a branch with its reason, `model_tried` has a row for each fit by number (05), and `run_log.register` makes the register from the log.
  - So this ticket writes the record's offers and choices to the log as rows of their own, with the branch's ID, its parent (none for the first), depth and round, and what was refused before a fit, with why. A log that grew by a row for each option of each stage stays small: say by how much.
  - 42's branch says which columns it may read: the branch's first row holds that, and the graph's version.
  - Today there is one branch a Target and no split. The rows must hold a tree of them, and a split pruned later, without a new kind of row: test that on a made record.
  - 43 draws its page from these rows alone. Read its "What to build" first, and check that each thing it draws has a row.
- 2026-12-30, tests phase: `tests/toolbox/test_search_record.py` (26 tests, one of them `scaling`) tests one seam, a Run log's rows as `run_log.search_of(rows)` reads them. The interface it sets is in its docstring. All 26 fail today for want of the rows, `search_of`, the training loss, the register's `stands` or a feature's name. In short:
  - *Six new actions.* `branch_opened`, `move_offered`, `option_refused`, `option_scored`, `move_chosen` and `set_frozen`. Each row of a search has its `branch`, `round` and `place`. `place` orders the search, since a run that goes on after a change adds its changed rows at the log's end.
  - *The tree, on a made record.* A split's choice names the branches it `opens`, and a later choice names those it `closes`, so pruning needs no new kind of row. A skipped sibling and a branch with too few rows are `branch_opened` rows with `not_searched`.
  - *Today's run writes one set for each Target,* the model picked on its one branch, since D36 gives every whole strategy a Set ID. 05 had left Set IDs to 15, which now adds its sets as more rows. For the reviewer.
  - *From 05's reader:* the register's `stands`, and a feature check's full name with its feature.
  - *Not tested, and why.* A search stopped and carried on: 05's test compares the two logs byte for byte, so it covers the new rows. A new evaluation of an older packet kept as a record of its own: nothing makes one yet. That `follow_model`, which takes every row of the Target that names no model, doesn't put the whole search in each model's life: the implement phase should check the Report's size.
  - *Tried on a throwaway stand-in outside the repo:* all the new tests passed.
  - *Expectations changed in `test_fit_numbers.py`:* the register's columns gain `stands`, and each Target has one set where it had none.
  - *Outside Files, for the implement phase:* the new file's time in `tests/file_seconds.json`, once it passes. This ticket has no `## Files`: "Scope" was read in its place.
- 2026-12-30, implement phase: the search's own `Record` is now written to the log row by row (`log_branch`, `log_steps`, `log_set` in `steps_explore_run_log_search.py`), and the new `run_log/search_record.py` reads it back (`search_of`). All 26 new tests pass. The `scaling` one failed once (3.61x against a bound of 2.5x) in a run beside other work on the machine, then passed 3 times of 3 alone; the read took 2.1, 4.7 and 10.4 ms at 1,000, 2,000 and 4,000 branches.
  - *Size and time, measured on a yes/no Target of 240 Training rows with its default models:* 73 rows and 37 KB for 38 fits, about 1 KB a fit, where the whole log is 119 KB. The Training losses took 0.06 of 7.3 seconds.
  - *The Report's size:* the page "How this run decided" leaves these steps out, as it does `model_tried`, and a model's life holds only the steps that name its fit. 43 draws them.
  - *Left open by the ticket, and chosen here:* the Training loss is on the rows the fit was fitted on, or on a stated sample of them as large as the Validation part, so it never costs more than the Validation loss. `tolerance` is 0, today's rule. The runner-up check keeps only its interval, so its row has no `gain`. A Target of several classes has a pick for each class, and its set takes the first leaderboard's. A time-to-event Target, which has no search, gets its branch and its set.
  - *An option that can't be fitted says why* in the search's warnings too, where they said only that it had no score. What the search chooses is the same.
  - *Expectations changed outside the tests phase's files:* `test_records.py` (`SearchCandidate` holds its fit's `number`) and `test_report_run_log.py` (the page leaves out the steps).
  - *Routine edits:* `tools/toolbox_registry.py` lists the new module, and `tests/file_seconds.json` the new test file. `CHANGES.md` and `CONTEXT.md` say what is new. `guide.html` is built again, since the glossary changed.
  - *Not mine, seen on the way:* the scaling test `test_a_model_s_lists_scale_with_the_lists_and_keep_the_peak_nearly_flat` makes a search with no `numbers`, which 05's code reads, so it is broken since 05. It fails on `found.numbers`, which its stand-in for the search lacks.
- 2026-12-30, review fixes. What was fixed:
  - *Names.* The rows' `round` is now `cycle`, the glossary's word for it. `move_offered` and `move_chosen` are `option_offered` and `option_chosen`, since a Move offers options. `SearchedPart` is `LoggedBranch`. Tickets that read these rows (43, 15) use the new names. The tests changed only in these names.
  - *A model refused before its settings.* Where its own check refuses nearest neighbours, or its reduced list is too wide to make, the search's record now has a `REFUSAL` entry, so the log has an `option_refused` row at the stage `neighbour_check` with why. An empty option is the whole model. It stays in the branch's `models`, since the search did fit it at its earlier stages. A new test covers the refusal.
  - *Units.* `branch_opened` has `units` where the loss is in the Target's own and the Objective names them.
  - *Shape.* `fit_numbers.checked_feature_of` reads a feature check's purpose, `_pinned_result` writes its own entry and returns the candidate alone, and each `value or default` the change added is an `if`.
  - *Edited outside the first phases' files:* `moves.py` and `steps_explore_search_neighbours.py`, where the refusal is recorded.
- 2026-12-30, review findings declined, and why:
  - *Direction as a field:* every loss in the log is counted so that smaller is better, as each action's own words say, so a field would hold one value for ever.
  - *Membership and data dependencies as fields of their own:* `rule` with `rows` says which rows a branch holds, `columns` and `graphs` what it may read, and each fit's `model_tried` row has its Predictors, its sample and a hash of all it was fitted on. A list of every row in each branch would grow the log with the data.
  - *One set for a Target of several classes:* its set takes the first leaderboard's pick, as said above. For the user to know; 15 adds the other sets.
  - *Replay and the Report:* the recipe Replay opens holds `branch` and `sets`, and the Report's page of choices lists the set. Drawing more of them is 43's.
  - *A separate record for a new evaluation:* nothing in the Toolbox makes one yet, so there is nothing to record or test. The ticket that makes one gives its set a new id.
  - *Resuming at a branch:* 05's test compares the log of a stopped run and an unstopped one byte for byte, these rows among them, so no second test.
  - *A base fit's "to check each new feature against":* kept, since without it dozens of rows still said "to check a feature", which 05's reader asked to end.
- 2026-12-30, wording phase. The beginner reader's report is [reports/30-beginner-reader.md](../reports/30-beginner-reader.md), word for word but for its local path, written as `<user folder>`.
  - *Fixed, by words added or made plainer:* stand-ins, lists that are the same, an option with several fits, the choice's two rows and two ids, a gain below 0, an empty interval and the option `{}` (stops 1, 2, 3, 5, 6 and 7, in `actions.py`); the offers' reasons as full sentences (8); `stands` (9); a set of one fit (11); an example for `search_of` (12); the comparison fit's name (13); a search with no split (14); and the page's note on what `run-log.csv` also holds (15).
  - *Left for the user, since a fix changes what a sentence claims:* the definition of `models_left_out`, "smallest" on a tie (4), an out-of-date fit's reason (10), the two bold claims in `CHANGES.md`, the set's reason, and "every row the log holds of it".
  - *Left, since a fix is no wording:* the halving's round in its rows (6), and what `path_to` and `steps_at` do with a mistyped branch (12).
  - *Edited outside the earlier phases' files:* `steps_explore_search_moves.py`, for the offers' reasons. `guide.html` is built again, since the glossary changed.

# 55: The leaderboard read by Predictor count, with each model's smallest competitive list

Type: task
Status: resolved
Blocked by: 27, 52, 53

## What to build

[D26](../decisions.md#d26---no-screen-is-assumed-every-one-is-measured-and-models-are-read-by-their-size)'s
last clause and D27's prediction aim, as [27](27-verifying-the-noise-funnel.md) measured
them ([findings](../research/27-noise-funnel.md), part 3 and "Size"). A **result change**
([D07](../decisions.md#d07---a-speed-up-should-move-no-number)) in what the Report shows
only: no pick, score or fit moves. It is stated in `CHANGES.md` and opens the version item
for 0.5.0 (D01).

- **Buckets.** The leaderboard and the Report put each searched model in a bucket by the
  count of Predictors it reads: 1-2, 3-4, 5-8, 9-16, 17+ (doubling, as the ticket's Comment
  proposed). For each bucket: its best model by Validation, with its paired Validation
  interval against the overall best (loss less the best's), and whether it lies within it.
  Count the Predictors each fit actually reads. Alongside each fit show the best score
  among fits with strictly fewer Predictors, even within the same bucket (D26). When
  none used fewer, say so. Reuse 53's measured fits and make no new ones.
- **Each model's smallest competitive list.** For each model, the smallest of its lists
  whose Validation loss is within one SE of its best list's, shown beside its best with
  the paired interval. It is never the pick (18 and 27 both found it too often worse on
  Confirmation to pick).

What 27 measured (round 1's fits of the rounds, 175 samples past the gate):

- The overall best fell in 1-2 in 32 samples, 3-4 in 16, 5-8 in 10, 9-16 in 26, 17+ in 91.
  A shorter bucket held a model within the best's interval often: always 1-2 on `e_clear`
  and `e_tie`, 3-4 on `d` (16 of 20), 1-2 on the orders' order value (13 of 23).
- The smallest list within one SE was smaller than the model's best in 0.19 (kNN) to 0.63
  (shallow tree) of 160 samples, and of those held on Confirmation (within one SE of the
  best list's) in 0.65 (kNN) to 1.00 (logistic); 0.75 for gradient boosting.

## Files

- `eda_helper/steps_explore_models.py`: the buckets and the smallest lists, from the scores
  and paired intervals the search has (no new fits; a paired interval per bucket and per
  model).
- The leaderboard's and the Report's writers.
- `tests/toolbox/test_steps_explore_search.py`: the buckets' edges; a model on a planted
  short relation shows its short list within its best's interval.
- `CHANGES.md` (the line below), the Statistics guide entry "one-SE rule", and this ticket.

## Done when

- The tests pass. The byte check shows every Workflow's numbers equal; the differences are
  the new columns and sentences, listed here.
- `CHANGES.md` carries the line below; the version item for 0.5.0 is opened for the user.
- The beginner reader has read the leaderboard's new columns, and its report is linked
  here.

`CHANGES.md` line:

- **Models are read beside their size.** The leaderboard groups models by how many
  Predictors they use, and shows, for each model, the shortest list that scores about as
  well as its best on rows it hasn't seen. Nothing is picked differently.

## Comments

- 2026-12-23, maintainer. First, as a commit of its own, bring `docs/guide/guided-search.md` and
  `docs/guide/leaderboard.md` in line with 56: a Family, no longer a stand-in's group, takes its
  Predictor list from its own fits; the runner-up check covers interactions alone; the leaderboard
  has the "family's list" column ([56's reader](../reports/56-beginner-reader.md), stop 10).
- 2026-12-23, maintainer. A model's lists here are those its fits were scored on, whatever its Family
  chose. A measurement of 56's rule runs beside this ticket and may change which list a Family takes,
  not which fits are scored: read the saved scores and don't copy the rule.
- The byte check and the slow Report tests run in this ticket's finish.
- Tests phase. The seam is `steps_explore_models.models` and the Report's `model_selection`
  (`test_steps_explore_search.py`, the section "Models read beside their size", from
  `test_a_model_s_size_group_doubles_from_two_predictors`). Every one fails for the missing
  behaviour. Pinned:
  - `size_group_of(count)` gives "1-2", "3-4", "5-8", "9-16" or "17+", and "" for 0. "Size group" is
    the word, since `CONTEXT.md` avoids "bucket".
  - Each leaderboard gains `predictor_count`, `size_group` and `best_with_fewer`. An interaction
    counts as the Predictors it is made from. The baseline reads none, has no group and isn't a
    model with fewer; nor is a fit with no rank.
  - `table:size-groups`, one a leaderboard: each group's best ranked model with its paired
    `loss_less_best` and `within_best` (the interval's low end is at most 0, as 27 measured).
  - `table:smallest-lists`, one a Target: each model's best and smallest lists with the paired
    interval. One SE is the best list's own interval's width over 2 x 1.96 at 95%, as 27 measured.
    The stand-ins' stage fits on every Training row count as lists scored, whatever the Family took.
  - No fit of its own, and a stopped search resumes to the same table: a stage fit read back from
    its Checkpoint has only its loss, so the paired interval needs its predictions or that fit again.
- Tests phase, left open: a fit's Predictors with a coefficient of 0 or no split (the tests count
  its list); the tables where `suite.search` is "off"; stage fits past 50,000 Training rows, which
  read a sample; and `shrink`'s later cycles. No scaling test was written: the paired intervals are
  at most one a size group and one a model, and holding stage fits or their predictions needs its
  memory bounded.
- Implement phase. The sizes are columns on each leaderboard (`_with_sizes`), and the size groups'
  intervals come from the ranking draws the scores keep; for a Target of several classes, whose
  draws are of all classes together, each class's AUC is resampled again. A model's lists are
  scored by its plain fits, its searched candidate and its stage fits (`_scored_lists_of`). Stage
  fits leave their Validation predictions behind only while they can still be the best or the
  smallest list, and a resumed search refits just those it needs. Choices left open: a Predictor
  with a coefficient of 0 counts; with `suite.search` "off" there are size groups and no smallest
  lists; past 50,000 Training rows the caption says stage fits read a sample; `shrink` shows each
  model's row from the last cycle that searched it. The saved setup gains
  `search.interaction_sources` where the search adds interactions.
- Routine edits outside Files: `eda_helper/guide.html` rebuilt (`tools/build_guide.py`). The guide's
  `guided-search.md` and `leaderboard.md` are in line with 56, uncommitted: `leaderboard.md`'s
  paragraph "Three columns read each model beside its size" is 55's, the rest of both files' changes
  are 56's, for the finish phase to commit first, on their own.

- 2026-12-23, maintainer. `test_workflows.py::test_the_steps_are_every_function_of_the_steps_file...`
  fails on this ticket's base, from 56: `family_lists_sentence` is a public function in the models
  step's file and no step. It writes a Report sentence, so move it to
  `report_explore_leaderboards.py`, its one caller, and its test with it. Don't make it private where
  it is.
- Fix phase. `family_lists_sentence` moved to `report_explore_leaderboards.py`, as the maintainer
  asked; its test calls it there. `size_group_of` is now `_size_group_of`, since a public function in
  a steps file is a step: the tests phase's two calls changed name only, no assertion did.
- Routine edit outside Files: `test_steps_explore.py`'s `_typed_column` blanks empty cells with
  `where`, not `replace`, whose downcasting pandas warns of on a column with no filled cell, as
  `best_with_fewer` can be.
- Review-fix phase, Standards. (1) `_columns_read_by` takes names and is the one expansion of an
  interaction; `_predictor_count_of` counts from it. The record's pick still names the interaction
  itself too, so no result moves. (2) The loss's words come from `search._loss_name_of` alone, and the
  page shows the size groups' saved caption in place of a second one. (3) The search holds each stage
  fit's loss on each Unit resample (`loss_draws`, a few thousand numbers a fit), no longer its
  predictions, so nothing row-length is kept; the paired interval is their difference, on the same
  resamples. They stay through `shrink`'s cycles, as the losses do. Scaling tests, passed locally, each
  with the peak held flat from 4 to 8: `test_a_model_s_lists_scale_with_the_lists_and_keep_the_peak_nearly_flat`
  (50,000 Validation rows, 4 and 8 lists, 2.18 times as long) and
  `test_the_size_groups_scale_with_classes_and_keep_the_peak_nearly_flat` (20,000 rows, 5 models, 4 and
  8 classes, 2.06 times). `_with_sizes` loops over a board's rows alone, so it has none. (4) The rows are
  below. (5) `SIZES_SENTENCE` is reworded. The four smells are fixed too: `_leaderboards_of` takes the
  plain fits, and its caller adds the sizes; `_ListPredictions` and `_stage_fit_again` are gone; the size
  groups' edges are written from `SIZE_GROUP_ENDS`, but for the guide's.
- Review-fix phase, Spec. (c1) Each leaderboard gains `score_with_fewer`, shown beside "best with fewer".
  (c2) A missing indicator counts as the Predictor it marks
  (`test_a_missing_indicator_counts_as_the_predictor_it_marks`). (c3) Declined: a Predictor with a
  coefficient of 0 or no split still counts, since the fit can't predict without its column and 27
  measured the size of the list. The page, the caption and the guide now say so; the user can change it.
  (a) The reader, the byte check, the version note and the separate commit of the guide's 56 changes are
  the finish phase's.
- Review-fix phase. `report_explore_leaderboards.py` had passed `report_history.py`'s size, which
  `tests/repo/test_toolbox_registry.py` refuses, since `family_lists_sentence` moved in.
  `_firsts_on_validation_html` moved to `report_explore.py`, its one caller, and `_measure_words` to
  `report_explore_shared.py`, for its two; `report_explore_confirmation.py` imports it there. Routine
  edits: `eda_helper/guide.html` rebuilt, and 56's planted `_loss_of` takes the new `draws` option.
- Wording phase. The beginner reader's report is
  [reports/55-beginner-reader.md](../reports/55-beginner-reader.md), saved verbatim but for its
  local paths, written `<user folder>` and `<scratchpad>`. By its stop numbers:
  - Fixed: 1 (the lists' paragraph says some of its fits aren't ranked); 2 (it says why one list's
    name can have two counts, and the guide which choices to pin with it); 3 (the list's column is
    headed "Predictor list"); 4 (the model is "of any kind"); 5 (standard error explained on the
    page); 6 ("loss minus the best model's", "loss minus the best list's", in both captions too);
    7 (the lists' caption opens with what the loss is); 8 in the Report (the groups listed, the rows
    in order of score); 9 (the leaderboard entry says how the tie mark and a paired interval
    differ); 10 (both sentences split, in the 56 part of `guided-search.md`); 11's blank baseline
    cells.
  - Left for the user: 4's headers and 5's missing number, which need a column or a pinned header
    changed; 2's choices of the smallest list, which the table doesn't show; 8's `CHANGES.md` line;
    11's level; and the four claims.
  - Declined: 11's order of size groups (the caption says the best comes first) and priority's
    missing tables (its board ranks the baseline alone, which the size table's rule leaves out).
  - Routine edits: `eda_helper/guide.html` rebuilt; `test_report_explore.py`'s two planted
    leaderboards take the size columns the page now reads (`sized`), for want of which four tests
    failed.
  - Open, from earlier phases: `tests/repo/test_standard.py::test_the_tree_rules_hold` fails on
    `steps_explore_models.py` for the lambda in `_loss_of` and `_scored_models_of`'s body of 52
    lines (50 allowed).
- Finish phase. The guide's 56 changes are committed first, on their own, with `guide.html` built
  from them. The version item for 0.5.0 needs no opening: `eda_helper/version.txt` already reads
  0.5.0. The wording phase's open item is closed: `tests/repo/test_standard.py` passes. The byte
  check compares commits, so its result follows this ticket's commit.
- Finish phase, the byte check:
  [8b59d26 against 2c3ffa5](../../byte-check/8b59d26-2c3ffa5.md), 44 of 2,962 files differ, all in
  the two explore runs; the other six Workflows are byte-equal. The check shows each file's first
  difference only, so both commits were built again and every leaderboard compared in full: each
  column it had before is equal, cell for cell. The differences:
  - Each leaderboard gains `predictor_count`, `size_group`, `best_with_fewer` and
    `score_with_fewer`, and its caption and paragraph say what they are.
  - New tables: `size-groups-*` (both runs) and `smallest-lists-*` (the searched run).
  - `model_selection.html` shows both tables and their sentences, and heads the list's column
    "Predictor list", no longer "predictors". `library.html` and `publication.json` first differ
    where they count or list the new files; the rest of those two was not read.

Rows for the one-function table:

| Task | Function |
|---|---|
| The columns a list's fit reads, an interaction read as the ones it is made from | `steps_explore_models._columns_read_by` (0.5's 53 and 55) |
| How many Predictors a fit reads | `steps_explore_models._predictor_count_of` (0.5's 55) |
| The size group of a count of Predictors | `steps_explore_models._size_group_of` (0.5's 55) |
| Ranked models' losses less the best's, paired on the same resamples | `steps_explore_models._loss_less_best_intervals` (0.5's 55) |
| A search fit's loss on each Unit resample, to pair with another's | `steps_explore_models._loss_draws_of` (0.5's 55) |

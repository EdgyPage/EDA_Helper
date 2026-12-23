# 73: The screens' lists in the Report, the Run plan and the Run file

Type: task
Status: resolved
Blocked by: 52

## What to build

[52](52-screens-as-predictors-stage-options.md) added four Predictor lists to the predictors
stage. Its Files left out where a user meets them. Its builder and
[its reader](../reports/52-beginner-reader.md) found these gaps:

1. **One fit under two names.** Lists are compared before the stand-in's choice on rote features is
   applied, so two options can be the same fit with `same_list_as` empty (52's byte check: `relief`
   and `stability` for both stand-ins). Compare the lists each stand-in would really fit, fit each
   once and give it every name. A **result change**
   ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)) only through the fits this saves.
2. **The Report's predictors table.** Its caption says what each name is and links each screen's
   guide entry. It shows how many Predictors each list holds, its other names, and what the
   options that aren't shown did: kept nothing, or held another option's list. It carries stability
   selection's notes (the sample read, the fits that hadn't settled).
3. **The best of several.** The reason for a choice says how many different lists were tried, and
   that the best of several looks better than it is on the rows that chose it, so Confirmation is
   the check. One sentence, once a table.
4. **The Run plan** counts the new options' stage fits and the screens' own work, in relative cost.
5. **The Run file.** `suite.pin.predictors` accepts a screen's name, with its check, its Dashboard
   entry and the Copilot file that lists the values. A pinned screen's list that is empty or can't
   be made is refused with the reason, as the other lists' are.
6. **The guide.** "Guided search" names every list and points to its entry. The three screen entries
   say which pruning they mean and its cutoff, and link it.

## Files

- `eda_helper/steps_explore_models.py`: the lists' comparison and the record behind the table. Not
  kNN's own comparison (30, 54).
- `eda_helper/report_explore_leaderboards.py`, `run_plan.py`, `rules.json`, `run_file.py` and the
  generated Dashboard, `docs/guide/guided-search.md` and the three screens' entries, the Copilot
  file on the guided search, and their tests.
- `CHANGES.md` (52's lines, softened as its reader asks) and this ticket.

## Done when

- No two rows of a stage's table for one stand-in are the same fit.
- The Run plan's fits match the stages' fits a small search makes.
- A pinned screen's list is fitted, and survives a stopped and resumed run.
- The byte check against this ticket's base lists every difference.
- The beginner reader has read the Report's table and the guide entry, and its report is linked.

## Comments

- 2026-12-23, maintainer. The new stage's fits share the search's budget, so a small budget tries
  fewer settings. That stands: the budget is the user's, and the Run plan now shows the cost.

- 2026-12-23, maintainer, from 30 ([its reader](../reports/30-beginner-reader.md)), the same gaps for
  kNN's own lists. The Report shows kNN's comparison in a table of its own, with its options and
  scores, and puts its reason under it (stop 2). "Guided search" says kNN compares its lists by
  its own scores, `reduced` among them (1), and "Principal component analysis" says which rule sets
  kNN's count (6). `suite.pin.predictors` accepts `reduced` for kNN alone. The Run plan and
  `rules.json` count the distance work of measuring kNN's space, O(min(m_k, 5,000)^2 q), and the
  reduction's O(m_k q^2), in every kNN fit.
- 2026-12-23, maintainer. Built beside 54, which owns kNN's refusal, its Model card and
  `target_gate.py`. In `steps_explore_models.py` leave `_neighbour_lists_of` and kNN's fits alone.

- Tests phase. The seams: `steps_explore_models.models` and `search.run_search`
  (`test_steps_explore_search.py`, from `test_each_stand_in_fits_once_the_lists_...` to
  `test_knn_pinned_to_a_reduced_list_of_a_narrow_design_...`), `report_explore.model_selection`
  (`test_report_explore.py`, the predictors table and kNN's own),
  `run_plan.search_plan_artifact` (`test_run_plan.py`), `costs.model_cost_of` (kNN's, in
  `test_costs.py`), `run_file.problems_in_run_file` (`test_run_file.py`), the guide's entries
  (`test_screens.py`) and Copilot file 20 (`test_copilot_files_08_and_02.py`). Each new test fails
  for its missing behaviour. Pinned: the stages table's rows and `same_list_as` are each
  stand-in's own, with a new column `predictor_count`, how many Predictors that stand-in reads;
  a list left out as another's asks for no fit and isn't in the path's fits spent; the sentence
  on the best of several says "<count> different lists", the full list counted, and
  "Confirmation"; the Run plan leaves out `blanket`, elastic net's list for a Target that isn't a
  number, and stages the search can't try (missing values always; rote features and interactions
  where the run has none), and counts kNN's own comparison; a run whose every model is pinned
  runs only the screens a pin names; a pin that can't be fitted keeps the plain fit's choice with
  the existing warning, now with the reason. Expectations changed outside the new tests: the
  planted path in `test_report_explore.py` has the two columns, and the Search plan may have the
  stage `knn_predictors`.
- For the builder, no test holds: the Dashboard's `pinProblems` script must keep `reduced` to kNN
  as the Run file's check does (pytest runs no script); the Report should also say what `pruned`
  did where it isn't shown; the screens' work in `rules.json`'s models step. The three screen
  entries already say their pruning, its cutoff and its entry (52): the assertion added for it
  passes now.
- Implement phase. Built all seven items but one part of item 1, which needs `search.py`, a file
  outside Files. Each stand-in's table row, count and `same_list_as` now come from the lists it
  would really fit, and the search's cache makes the fit once. But `search.run_search` still
  asks for a list left out as another's, counts it in the fits spent, and can check it as the
  runner-up, so `test_each_stand_in_fits_once_the_lists_...` fails. `search.py` also still ends
  kNN's reason with "The Report's stage tables leave this comparison out.", which is now untrue.
  The fix is a `distinct_lists` argument of `run_search` and `stage_fit_losses`; tried in a copy,
  that test and the search's tests near it pass. It is the maintainer's to allow.
- Choices the ticket left open: kNN's rows are in the stages table under `knn_predictors`;
  `reduced` is allowed for kNN by a new `pin_by_model` in `rules.json`; `blanket` stays a value a
  pin takes, still refused by the search; the Run plan's screens' work also comes out of what
  halving is planned to have; stability selection's cost is a bound that counts both its ways of
  fitting. `_reduced_refusal_of` repeats the width check in `_neighbour_lists_of`, which is 54's.
- Edits outside Files: `eda_helper/dashboard.py`, the source of the generated Dashboard (the pin's
  check and its help text); `docs/guide/principal-component-analysis.md`, as the comment from 30
  asks; `eda_helper/guide.html` and `eda_helper/dashboard.html`, regenerated; two expectations in
  `tests/toolbox/test_dashboard.py` (the values a page allows, and kNN's stated cost).
- Fix phase. Blocked on `eda_helper/search.py`, outside Files. Two tests fail for the one cause
  above, that `run_search` still asks for a list left out as another's:
  `test_each_stand_in_fits_once_the_lists_...` and
  `test_the_path_holds_each_stage_s_trials_...`. Both are right as written, and both pass in a
  copy with the `distinct_lists` change to `search.py` and its two calls in
  `steps_explore_models.py`. The mutual information scaling test passed when run without the
  rest of the suite (2.56 times against 2.5 beside it); the ticket doesn't change `screens.py`.
- Review fixes. Fixed: the Run plan counts the screens the pins name where every model is
  pinned; the plan and the search share `interaction_options_of` and `has_rare_class`
  (`run_plan.py`) and one table of the screens' names; `_SearchWork` is a plain class; `grid`
  points to the Benjamini-Hochberg entry in the guide and the Report; the Dashboard's help says
  which value kNN alone takes; the cutoff in the Report's list meanings is `PRUNE_VIF`; the two
  dense expressions and the two-pass loop are plain or explained.
- Review findings declined or left:
  - `search.py`'s fits of a list left out, and its sentence "The Report's stage tables leave this
    comparison out.": both hold, and wait on the maintainer, since `search.py` is outside Files.
  - `_reduced_refusal_of` repeating the width check: sharing it means editing
    `_neighbour_lists_of`, which this ticket is told to leave to 54.
  - `_screen_lists_of`'s branches: `grid` reads a ranking and `stability` gives notes, so a table
    of screens would need as many special cases.
  - `LIST_MEANINGS` beside `SCREENS_CHANGE`: one says what every name means in the Report's table,
    the other what version 0.5 changed.
  - `_SearchRows` made with no pins, then replaced: reading a pin needs the record's own lists,
    and the record handed on is whole.
  - The byte check and the beginner reader are the finish phase's.
- Wording phase: the beginner reader's report is
  [reports/73-beginner-reader.md](../reports/73-beginner-reader.md), saved verbatim but for its
  absolute paths, written as `<user folder>` and `<scratchpad>`. Fixed: stops 5, 9, 12, 13, 14 and
  15; the wording of 6 (no total of the fits yet); in 10, kNN's links and what its count is of.
  Left, for the maintainer or the user: 1, 2, 3, 4, 7, 8, 11, the number of components in 10, and
  the sentences said to claim more than their numbers show. `eda_helper/guide.html` regenerated.
- Finish phase. Not committed: the two tests the fix phase names still fail, for the same cause in
  `eda_helper/search.py`. The byte check hasn't run, since it compares commits and the ticket has
  none: run it, and record its result here, once `search.py` is settled and the ticket committed.

- 2026-12-23, maintainer, answering the block. `eda_helper/search.py` is in Files: the maintainer
  left it out. Make the `distinct_lists` change, so a list that comes to the same Predictors asks
  for no fit, spends no budget and is never the runner-up, and drop the kNN reason's untrue
  sentence. dev, with 54, is merged into this branch: share the width check that
  `_reduced_refusal_of` repeats.
- 2026-12-23, maintainer, on the open stops. Do these here:
  - 1: the table says that a list leaves out the rote features where the stand-in turned them off.
  - 3: a list's Predictors can be read from the table (a collapsed row or a link), and two lists that
    score alike with different Predictors say so in a few words.
  - 4: the Run plan is given `suite.only`, so it counts the models that will be fitted. Test it.
  - 7: an interval's end too small to show keeps its sign ("above 0 but below 0.001").
  - 8: the best-of-several sentence appears only where a list other than `full` was taken, or says
    plainly that `full` was kept.
  - 10: `reduced` shows how many components it uses.
  - 11: find what `blanket` was meant to pin. If explore has a Markov blanket list to fit, fit it. If
    it has none, take the value out of the rules, the Dashboard and the Copilot file, refuse it
    with what to write instead, and say so in `CHANGES.md`.
  - "Shown better" keeps its stated rule and gives the interval beside it. The Run plan says "at
    most" where lists may turn out alike.
- Implement phase, second pass. `run_search` and `stage_fit_losses` take `distinct_lists`, so a
  list that comes to the same Predictors asks for no fit, spends no budget and is never the
  runner-up; both tests that were blocked pass. The stages table has the new columns `predictors`,
  `rote_features_left_out` and `components`, and the Report shows each: a "rote features" column,
  a line that opens to each list's Predictors, and `reduced`'s components. Those come from one
  more kNN fit, not scored, since a stage read from its Checkpoint keeps none. `_neighbour_lists_of`
  and the pin share `_reduced_refusal_of`. The best-of-several sentence names only the models that
  took a shorter list. A model that kept `full` for its smallest score says so.
- `blanket` (stop 11): explore has the list, the Markov blanket the Run plan finds on Training for
  each Target, so a pin is now fitted on it, without any Predictor left out since. It is refused
  with why where the plan found none. Choice: only a pin reads it, and no stage tries it, as the
  tests phase's counts of the stages' lists have no `blanket`.
- `suite.only` (stop 4): the Run plan reads `suite.only` and `suite.add`, which together say the
  models fitted; for "best", each Target's own. Consequence for the maintainer: a step's fingerprint
  enters every later one's, so a change to either now runs explore again from step 1, as a change
  to the budget does, where `suite.only` kept steps 1 to 6 before. Keeping them needs a way in
  `run.py` for a step to read a key that later steps don't inherit. The plan still isn't given
  `suite.pin`, `suite.settings` or `suite.interactions`, so in a run it counts pinned models as
  searched.
- Edits outside Files: `eda_helper/workflows.py` (the Run plan's two keys and its docstring);
  `docs/workflows.md`, `eda_helper/guide.html` and `eda_helper/dashboard.html`, regenerated;
  `eda_helper/dashboard.py` (the pin's help on `blanket`); `tests/toolbox/test_run.py` and
  `test_steps_explore.py`, whose tests that `suite.only` reruns from the models step now change
  the settings and the leaderboard's size; `test_workflows.py`, the Run plan's keys.
- Two of the screens' scaling tests, matched by a broad `-k`, failed at 2.59 and 2.74 times
  against 2.5; the ticket doesn't change `screens.py`. Not run:
  `test_changing_suite_leaderboard_reruns_from_the_models_step_on`, which needs the explore walk.
  `_with_search` was over the standard's length since the merge with 54: two helpers came out.
- Review fixes, second pass. Fixed: `reduced`'s components come from the stage's own fit
  (`_SearchRows.component_counts`), and a fit is made again only where the stage was read from its
  Checkpoint, as `_list_gain` does; the Report names at most 20 Predictors of each list and links
  the stages table's file in the Data packet, which names them all; the Search plan's caption says
  it doesn't read `suite.pin` or `suite.interactions`, counts a pinned model as searched and plans
  for the default interactions; Copilot files 08 and 16 say which `suite` keys rerun explore from
  its first step; a named `_ReducedRefusal` replaces the tuple, `other_names_of` is gone, and
  `held`, `own` and `_names_by_list` have names that say what they hold.
- `test_changing_suite_leaderboard_reruns_from_the_models_step_on` was run and passes.
- Edits outside Files: `copilot/08-choosing-models.md` and `copilot/16-a-model-warning.md`, A3,
  which the ticket's change to what `suite.only` reruns made untrue.
- Review findings declined or left, second pass:
  - Giving the Run plan `suite.pin` and `suite.interactions`: left to the maintainer, since a change
    to either would then rerun explore from step 1, and `test_workflows.py` holds that it reruns
    from the models step. `search_plan_artifact` still counts by both where its caller gives them,
    as it did for pins before this ticket.
  - `suite.only` rerunning explore from step 1: the maintainer asked for its cause (stop 4), and
    `CHANGES.md` says so. Whether the cost is right is the user's.
  - `distinct_lists` as a middle man: it is the function `search.py` takes, which wants the names
    alone.
  - A list's name in several places: each holds something different of it (its cost, its reason,
    its meaning, its guide entry), and the first pass's answers on `_screen_lists_of` and
    `LIST_MEANINGS` stand.
  - The byte check: the finish phase's, once this pass is committed, since it compares `HEAD`,
    which holds only the first part of the ticket.

- Wording phase, second pass: the second reader's report is
  [reports/73-beginner-reader.md](../reports/73-beginner-reader.md), verbatim, in place of the
  first reader's, which commit `0e9b1bd` holds and the first pass's stop numbers mean. Fixed: 3,
  12, 13, 14 and 15; in 1, how the caption and "Guided search" say what an emptied list becomes;
  in 2, the circular meanings of `relief`, `stability` and `mutual_information`; in 6, that kNN's
  row isn't the stand-ins'. Left for the user: the rest of 1, 2 and 6, all of 4 (a test holds its
  words), 5, 7, 8, 9, 10 and 11, and the sentences said to claim more than their numbers show.
  `eda_helper/guide.html` regenerated.
- Fix phase, second pass. kNN's and the stand-ins' reason says "the paired Validation interval for
  that difference" again, the predictors stage's rule's own words, which the wording phase had
  shortened. The Report's lists of Predictors step over the stage's trials as records.
- Finish phase, second pass. The byte check, `f6d15b1` against `ec16fbe`
  ([result](../../byte-check/f6d15b1-ec16fbe.md)): 58 of 3002 files differ. It names every file that
  differs, with the first difference in each. Those are: the pin values in each Dashboard page;
  kNN's stated cost; the search path of `order_value`, which reaches the same losses in two fewer
  fits (12 for 14 where its third loss is reached); the Run plan's search table; the stages
  tables' new columns and kNN's rows; and the reworded reasons and notes in the Model cards,
  profiles and Report. No leaderboard file is among them.
- Left for the maintainer: `docs/guide/markov-blanket.md`, outside Files, still says "Predictor
  search can try the blanket as a Predictor list", where only a pin reads it (the second reader's
  stop 5).

### Rows for the one-function table

| Task | The one function |
|---|---|
| Name the interactions stage's options, for the Run plan and the search | `run_plan.interaction_options_of` (0.5's 73) |
| Say whether a Target's smallest class is rare enough for class balance to be tried | `run_plan.has_rare_class` (0.5's 73) |
| Take the Training rows the search's stages fit on | `search.stage_rows_of` (0.5's 73) |

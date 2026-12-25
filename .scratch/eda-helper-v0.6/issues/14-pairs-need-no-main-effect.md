# 14: A pair needs no main effect to be tried

Type: task
Status: resolved
Blocked by: -

## What to build

[D15](../decisions.md#d15---what-the-search-may-refuse), measured in
[06](../research/06-planted-interactions-across-nodes.md).

- `interactions._screened_pairs_of` stops asking that either Predictor has a main effect. The ranking, the 10
  places and the proof on Validation don't change.
- `model_cards.with_interaction_columns` drops a kept pair of two categories, or one with a missing value that was
  filled. Both join the search. A pair that still can't be fitted is named in the Report with its reason, so
  that no pair is called kept that no model could use.
- The Report, guide and glossary stop saying that a pair needs a main effect.
- A **result change**.

## Files

`interactions.py`, `model_cards.py`, `steps_explore_interactions.py`, `steps_explore_search_candidates.py`, their
tests, the interaction guide entries, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: a planted pair with no main effect is offered and kept; a category pair and a filled pair reach a searched
  model; pure noise keeps nothing.
- On at least 40 synthetic Studies with no interaction, false keeps are counted, with their interval. 06 had 1 of 40.
- One more fit a search at most, counted.
- The byte check's differences are each a pair now offered, or wording. The beginner reader has read the change.

## Comments

- **Tests phase.** `test_interactions.py`, through `interactions.screen_of` (called without
  `main_effect_intervals`, which has no use left) and `test_interactions_of`: every pair ranked, one with no main
  effect offered, and the false keeps of 40 Studies counted. `test_steps_explore_search.py`, through the models step
  and the Report's sections (`lone_pair_study`): a pair of numbers, of categories and with a filled value kept and
  read by the winner, noise keeping nothing, a kept pair that can't be fitted named with its reason, the screen's
  caption, the search's choices, and two Studies added to the Model card refit test, which already pass and guard
  the refit once those pairs join.
- **Open: "one more fit a search at most" doesn't hold for every search.** In a throwaway trial, a Study whose only
  kept pair opens the interactions stage asked for 2 to 4 more distinct fits, since each of the 2 stand-ins tries the
  stage. 06's figure is an average, 21.0 to 21.8. The test pins one more choice for each stand-in; the average is
  still to be counted.
- **Implement phase.** The main-effect rule and its Training grid are gone, so every candidate is ranked.
  `with_interaction_columns` reads the fills the models read, joins a combined category at every level its Validation
  test read (rare levels aren't pooled again, or a small Study's pair would vanish), and also returns why an item
  can't join. The Report says that reason beside the interaction tests, through
  `tried_with_interactions_sentence`. An accepted pair the models with interactions read already is no longer
  offered to the search again: it was refused as a repeated column, which the Report would now have called unfitted.
  False keeps: 1 of 40 (95% Wilson interval 0.004 to 0.129).
- **Outside Files, routine.** Callers of `with_interaction_columns`: `steps_explore_search_lists.py`,
  `steps_explore_model_replay.py`. `eda_helper/guide.html` regenerated. `docs/guide/weak-heredity.md` deleted, as its rule is gone.
- **Left open.** `CHANGES.md` has a 0.6.0 section; `version.txt` is the user's. An accepted combined category still has
  its rare levels pooled by `model_rows_of`. The byte check is still to be run.
- **Fits counted.** 24 synthetic Studies (960 rows, 6 Predictors, 6 seeds of each: no interaction, a pair of numbers
  with no main effect, a pair with one, a pair of categories), search `default` at the tests' SMALL_BUDGET, rounds
  off, 10 places, at the base and with this change. Distinct fits a search: 9.08 before, 9.67 after, so 0.58 more on
  average, under one. One search varies: 18 asked for no more, and the 6 with a planted pair
  of numbers with no main effect, each now kept, asked for 2 or 3 more. Pairs kept in the 6 Studies with no interaction: 0 before, 0 after.
- **Review fixes.** An accepted pair now reads its filled values (`interaction_columns_of`), so it costs no rows, in
  the models step, its replay and its Model card; a test and the card refit's new Study hold it.
  `with_interaction_columns` returns a record, the Report's notes have their own function
  (`interaction_notes_of`), and the screen's caption writes its count with `count_of`.
  `report_explore_settings.py`, a caller, reads it.
- **Review, declined or left.**
  - `_filled_columns_of` replaying through `SearchFill`: a replay function belongs in `missing_data.py`, outside Files.
  - An accepted category pair's rare levels are pooled, as any category's are: keeping them needs the same change in
    `steps_explore_model_replay.py`, or the replay would differ from the fit. With few rows a level, it can read less than the search did.
  - `suite.search` "off" names no unfitted pair: no search then reads one, and an accepted pair that can't be
    fitted already gives the models step's warning with its reason.
  - The scaling run and byte check: the byte check reads commits, so it, the scaling run and the beginner reader
    wait for the finish phase.
- **Wording phase.** The beginner reader's report is [reports/14-beginner-reader.md](../reports/14-beginner-reader.md)
  (its absolute path written as `<user folder>`, as git holds no local path). Fixed: stop 2 (the guide's ratio example),
  3 (the test reads only complete rows), 4 (an unanswered pair is allowed), 8 (the change note in four bullets), 9 (an
  example), 10 (the first estimate is subtracted), and in part 5 (the limit and its setting) and 6 (a candidate can have
  several forms). `eda_helper/guide.html` regenerated.
- **For the user, as each changes a claim.** Stops 1 and 7: "no model could be fitted with it" should mean the guided
  search's models, say what to do next, and not be repeated where a Model card is refitted. Stop 5: "Every pair can go
  forward" would become "can be ranked". Stop 6: say what a rank with a `fast_score` of 0 means.
- **Fix phase, outside Files, routine.** `test_steps_explore.py`'s stop-and-resume test stubs `grid_of` in the grid
  step alone: the interactions step no longer imports it, as its Training grid is gone. What the test asserts is unchanged.
- **2026-12-24, the reader's open stops.** The maintainer decided stops 1, 5, 6 and 7, and the accepted category
  pair's rare levels. This settles "For the user" above. Sentences changed for a reader:

  | Where | Before | After |
  |---|---|---|
  | Report, a kept pair the search can't fit (stop 1) | "Validation kept the centered product interaction between load and staff, but no model could be fitted with it. The interaction 'load_staff_product_...' was skipped. [reason]" | "The guided search fitted its models without 1 interaction that passed on Validation. The centered product interaction between load and staff could not be added to the models. [reason] If you accept an interaction below, Explore tries it in the compared models that score best instead. Every model then leaves out the rows where it has no value, and the run warns you if it can't be fitted there either. If you reject it, the search stops trying it." |
  | Refusal, a Model card fitted again (stop 7) | "1 of the 1 interactions the search fitted could not be fitted again. Validation kept the ..., but no model could be fitted with it. The interaction '...' was skipped. [reason]" | "1 of the 1 interactions the search fitted could not be fitted again. The ... interaction between ... could not be added to the models. [reason]" The same in the replay's refusal. |
  | Warning, a saved combination that makes no column | "Interaction '...' no longer meets its Training conditions." | "The interaction '...' was skipped. It no longer meets its Training conditions." |
  | Guide, FAST screen (stop 5) | "Every pair can go forward, even if neither Predictor relates to the Target on its own." | "Every pair can be ranked, even if neither Predictor relates to the Target on its own. The highest-ranked candidates then go on to Validation, up to a limit." |
  | Guide, FAST screen (stop 5) | "Only the highest-ranked candidates within the limit go forward" | "Only the highest-ranked candidates within the limit go on to Validation" |
  | Guide, FAST screen (stop 6) | nothing | "A score of 0 means that no cut lowered the misses. Such a pair is still ranked, after those with a higher score." |
  | Report, the screen's caption (stop 6) | nothing | "A fast_score of 0 means the screen found no pattern for that pair beyond each Predictor on its own; the pair is still ranked, after those with a higher score." |
  | Guide, Interaction Feature (stop 1) | "When no model can be fitted with an interaction that passed, the Report names it and says why." | "When the search's models can't be fitted with an interaction that passed, the Report names it, says why and says what you can do." |
  | Report, beside the Proposals, when one is a combined category | nothing | "In a combined category you accept, the models read every level with fewer than 100 Training rows as one level. The guided search reads those levels apart, so models with the accepted category can predict less well than the search's did." |

  `model_cards._interaction_series_of` now fits one interaction and refuses with the reason alone, so the search's
  note no longer names the pair a second time by its column. `eda_helper/guide.html` regenerated.
- **2026-12-24, the interaction screen's scaling tests**, run alone (`-n 0 --full`, the four `test_fast_*` scaling tests of
  `test_interactions.py`), all passed on a busy machine:

  | Test | Measured | Bound |
  |---|---|---|
  | 50,000 to 100,000 rows, 20 Predictors | 1.90x the time | 2.5x |
  | 250,000 to 500,000 rows, past the 200,000-row sample | 1.06x the time | 2.5x |
  | 190 to 780 pairs (20 to 40 Predictors), 50,000 rows | 2.39x the time, 4.11x the pairs | 5.13x |
  | Peak memory, 190 to 780 pairs, 1,000 rows | 187.4 to 524.9 KiB | 951.2 KiB |
- **2026-12-25, tests.** `run_tests.py near` against the base passed but for two standards checks (a function body too long in
  `report_explore_settings.py`, one long test line). Both are fixed: the Decisions part is now
  `_interaction_decisions_html`. `near` was not run again after that; `tests/repo`, the search, card and interaction tests
  and the tests that read the Report's explore part were, and passed. The byte check is still to be run.
- 2026-12-25, maintainer. The [byte check](../../byte-check/ecea56e1-bc8b568b.md) finds 28 of 2,962 files different, all of
  the two explore runs: pairs now ranked and tested, the counts and Test ledger rows that follow, and wording. No model
  picked and no score changed. Profiled for 8 minutes beside the old code, the searched run spent its time in the same
  places at the same pace. "One more fit at most" stands as an average, 0.58; the search has no cap on its run time.

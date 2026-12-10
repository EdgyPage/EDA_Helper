# The search's path in the Report

Type: task
Status: resolved
Blocked by: 06, 36, 38

## What to build

D25 Q7 and D23 Q21: a Report section, "The search's path", so the person sees what was tried
and why the winner won.

- **One table per stage**: the options tried, each stand-in's Validation score with its
  interval, and the choice, with "(frozen)" after it.
- **The halving**: how many candidates entered each rung and how many went on.
- **The graph** of the best Validation score so far against the fits spent (06).
- **The winner's curse sentence**, with the count: "Choosing the best of 48 candidates on the
  Validation part flatters its score there; the Confirmation part's score, checked once, is the
  fair one."
- **Past the budget**: 36's warning, where the run went past it.

## Files

- `eda_helper/report_explore.py`, `eda_helper/steps_explore.py` (the path's Artifacts)
- `tests/toolbox/test_report_explore.py`, `tests/toolbox/test_steps_explore.py`

## Implements

D25 Q7; D23 Q21.

## Done when

- On the example at "default", the section shows each stage, the rungs and the graph, and the
  Report passes `report_checks` under 5 MB.
- The count in the sentence equals the candidates tried.
- `--full` (Report size). The section's sentences: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).
- 2026-12-09, tests phase: `test_steps_explore_search.py` (the split's home of the search's step tests, standing for `test_steps_explore.py`) pins the models step (`steps_explore_models.models`, on `interaction_study` within `SMALL_BUDGET`) making, per Target, `table:search-stages-<target>` (`stage`, `option`, `stand_in`, `validation_score`, `validation_low`, `validation_high`, `chosen`; checked against what `search.run_search` returns), `table:search-rungs-<target>` (`model`, `rung`, `entered`, `went_on`; checked against `run_halving`'s candidates' last rungs), `table:search-path-<target>` (`fits_spent`, `best_validation_score`, never rising) and `profile:search-<target>` (`candidates`, `past_budget`: the warning text or None). `test_report_explore.py` pins the Target part headed "The search's path" (`report_explore.explore_report`) on a path planted in the example's models step: a table per stage with "(frozen)" on each choice, the rungs' rows, the best-so-far graph, the winner's curse sentence with the count, and the past-budget warning; and (slow, not run here: a new walk of the full example at "default", `example_searched`) each Target's path on the example, its count equal to the first round's entries. No size bound is asserted: the user removed the Report's size bound (6f2c51f).
- 2026-12-09, implement phase: the models step (`steps_explore_models._search_path_artifacts`, ids in `steps_explore.py`) writes the four path Artifacts wherever the search runs. `_SearchRows` keeps each Validation loss the stages and halving request (`scores`; a repeat that reads a cached fit counts as a fit spent, as the halving charges it) and each candidate the halving scored (`halved`). The path table keeps only the fit counts where the best improved, plus the last. `run_search` returns no past-budget warning and `search.py` is outside Files, so `_searched_with_budget` records the warnings `run_search` gives, raises each again, and keeps the one that contains "past its budget of". A maintainer could instead have `run_search` return the warning. The Report's part "The search's path" is in `report_explore_models._search_path_html`, the split home of the models part. `report_explore.LATER_PARTS` places it after the model cards and shows it only when the search ran, so `PARTS` and the cards-after-models order stay as they were. The winner's curse sentence appears only when more than one candidate was tried. Test harness change: `written_with_path` in `test_report_explore.py` (tests phase) wrote only the page's text, so the new graph's packet files were missing. It now also writes the page's `charts`, as the runner does; no assertion changed.
- 2026-12-09, review fixes: Standards 1, the past-budget wording held twice: `_PAST_BUDGET` is now taken from `search.past_budget_warning` itself (its sentences after the first), so the wording is written once in `search.py`. The fuller fix, `run_search` returning the warning so no warnings are recorded and given again, needs `search.py`, outside Files: left for the maintainer. Standards 2: `_halved` is now `_halve` and `_validation_loss_of` `_score_on_validation`, verbs, with the docstrings saying what each keeps; both stay the callbacks `run_search` and `run_halving` call, so the recording stays where the search runs. A cached loss read again is logged on purpose (a fit spent, as the halving charges it), now said in the docstring. Standards 3: the `_later_part_html` stub and its guard are gone; a later part shows where `bodies.get(key)` holds something. Smells: `scores`/`halved` renamed `path_losses`/`halving_candidates`; `_search_path_artifacts` split into one function per table (`_search_stages_table`, `_search_rungs_table`, `_search_path_table`), each building named-column rows, not positional tuples; the graph's id is `artifact_id_of("graph:search-path", target)`, as most graphs' are. Declined: a `search_artifacts_of` helper (each of the eight lookups reads a different Artifact once; a helper would only move them); a column list shared with `_stage_as_shown` (it reads the columns by name, so a drift fails the tests at once); rebuilding `SearchPath` from the table (the Report reads only Artifacts, and `search_path_chart`, 06's, takes a `SearchPath`); renaming `found` (the name the whole `_SearchRows` code uses, beyond this ticket). Spec (b): the curse sentence's `count > 1` condition stays: "the best of 1 candidates" says nothing true. The beginner reader's report and the Status are the finish phase's.
- 2026-12-09, review fixes: the slow `test_the_example_at_default_shows_each_target_s_search_path` passed (`--full`): on the example at "default" each Target's path shows its stages, rungs and graph, the count equals the first round's entries, and the Report passes `report_checks`.
- 2026-12-10, wording phase: the [beginner reader report](../reports/39-beginner-reader.md), saved with its two local paths written as `<user folder>` and `<scratchpad>`. Fixed in `report_explore_models._search_path_html`: the intro names the measure (the leaderboard's first, counted so smaller is better), says the smallest score is frozen even where the intervals overlap, says the best third, rounded up, goes on in each round, and links the guide's Guided search and Successive halving (stops 1, 2, 5, 9); the rungs table's headings read round, candidates entered, went on (stop 3); a sentence under the graph says what fits spent counts and that its scores come from different rows, so it is not steady progress (stop 7 and the graph's claim); the `LATER_PARTS` comment is split into two sentences (stop 11). Stop 10 stays: "test result" is the kind every step profile has (`MODELS_PROFILE` too). Left for the user: the winner's curse sentence's "checked once, is the fair one" and its count (the ticket's own words); stop 4 (what the stage options count and stage names); stop 6 (one id for the three stage tables); stop 8 (06's "checkpoints" caption in `charts_models.py`, outside Files); the graph's units; the planted fixture freezing ols "10" over a lower "25" (the tests phase's).

# 06: Transforms are chosen in explore

Type: task
Status: resolved
Blocked by: 02, 05, 30

Design decisions · [D37](../decisions.md#d37---q2), [D41](../decisions.md#d41---q6)

## What to build

**In the one search:** the first moves of [the one search](../map.md#the-one-search), and the plain model every branch starts from.

**Revise transform ownership.** Apply D27 and D29 together. Keep manual changes and older transformed datasets readable. Separate raw inputs, zero flags, raw ratios, breaks, local transformations and final model scaling. Protect the raw model throughout. Record exact domain, training units, invalid values and failed power fits. Keep the 0.6 straightening path until 09 compares it. Test both new and legacy preparation and replay.

[D09](../decisions.md#d09---transforms-are-chosen-in-explore-provisional) and [D27](../decisions.md#d27---transforms-leave-prepares-proposals).

- prepare shows each column's shape and proposes no transform. A person can still add one by hand, by today's functions.
- explore makes features in the order 02 settled: raw columns, zero flags, ratios, shape against the Target, then the scaling
  inside each model.
- A Clean dataset that already holds a transformed column works as before, and explore doesn't make the same column twice.
- 0.6's search stage for straightened columns stays until 09 shows whether the new funnel replaces it.
- The guide and prepare's notebook say plainly why: linear models ask for normal errors, not normal Predictors.

- `suite_transforms.fitted_power_of` can fail on a made column (SciPy's `BracketError`, found by 02). Leave that candidate out and log it.

## Files

`steps_prepare.py`, `suite_transforms.py`, `steps_explore_features.py`, `steps_explore_models.py`, prepare's notebook, `run_file.py`,
`dashboard.py`, `replay_recipe.py`, tests, the guide, `CHANGES.md`.

## Done when

- Replay raw, flagged, transformed and legacy inputs in their original order. Log a failed transform without assigning it a successful fit. A missing input required by the chosen equation has an explicit row-level reason.
- Tests: prepare proposes none; one added by hand still replays; a dataset made before 0.7 runs unchanged.
- The beginner reader has read prepare's new pages.

## Comments
- 2026-12-30, maintainer, before the tests phase, **what is ready.** `moves.Move` is where a kind of idea plugs into the search, each fit has a number (05), and `option_offered`, `option_refused` and `option_chosen` are the log's rows for one (30). A power that can't be fitted is an `option_refused` row with its reason, and takes no number.
  - *In this ticket:* prepare stops proposing a transform; explore keeps 0.6's `straightened` as a move and adds the zero flag as one. The raw column always stays on offer. Ratios are 07's, shapes and breaks 09's and 10's: make no stand-in for them, and leave the order they take in one named place.
  - *Every Training row* scores and fits a flag or a power ([D65](../decisions.md#d65---patterns-and-segments-are-looked-for-on-every-training-row)). Where today's stage reads a sample of 50,000 to choose a model's list, leave it, and say in the log's row which was read.
  - *Built beside this one:* 13 and 31, which also touch `replay_recipe.py`, `run_file.py` and `dashboard.py`. Keep edits there small and in your own functions.
  - On data with no zeros and no transform proposed, a run's choices are those of today: the byte check is mine to run after.
- 2026-12-30, tests phase. **The tests**, each through a step, the search or a script, on data they make: `test_explore_transforms.py` (new; its docstring sets the interface: the move and pin `zero_flags`, the column `<name>_is_zero`, a power's refusal, the rows read, Replay and new rows), `test_moves.py` (the moves' order), `test_steps_prepare.py` (no transform proposed, one added by hand, one accepted before 0.7, the pages' reason) and `test_suite_transforms.py` (a shape shown where no power fits).
  - *By hand* is a Decision `transform:<column>` in the Run file's `decisions`, as `test_replay_prepared.py` already writes. `run.decide` refuses an id with no Proposal, and `run.py` isn't in Files, so no test asks it to take one.
  - *Pass before the build, as guards:* prepare's table of shapes, a transform accepted before 0.7, and the pin "off". `test_moves.py`'s `SAVED_BEFORE` holds a search with no zeros to today's fits.
  - *For the builder:* many walks read `distance_km_log` and others of the example's proposed transforms, so their shared `prepared_study` must now add those by hand. `_stage_of` skips a stage whose first entry is no offer, so a refused power must not hide the stage. Prepare's page of transforms leaves out the table of shapes where nothing is proposed.
  - *Left for the finish phase:* the new file's time in `tests/file_seconds.json`.
- 2026-12-30, implement phase. **Built:** prepare shows shapes and makes a `transform:` Proposal only for a column the Run file holds a Decision on; explore has the move `zero_flags` (`steps_explore_search.MOVES` is the one place for the order), kept only on a paired interval; a power is fitted on every Training row, and a failed one is an `option_refused` row.
  - *Choices left open:* a flag needs 20 zeros and 20 other values on Training (`FEWEST_ZEROS`); a missing value is flagged 0, not zero, even where the model reads it filled with 0; a move with nothing to offer that is new here leaves the Checkpoints' fingerprints as they were (`Move.is_silent_when_idle`). The table of shapes names its columns `would_help`, `lambda_used` and `used_as`, since nothing there is proposed.
  - *Every row for a pair's power too:* `fitted_power_of` lost its `seed` and sample, so `straighten_columns` and the pair steps did. `replay_script.write_script` drops the `seed` an older recipe gives them.
  - *Two tests of the tests phase corrected, neither a changed expectation:* the by-hand test unpacked `lineage_of`, which also holds the source column's type entry, so it now keeps the made column's; the Replay test read every row of the log, and the models step ran twice after its Decisions, so it now reads `standing_rows`.
  - *Edits outside Files:* `moves.py`, `search.py`, `search_comparisons.py`, `rules.json` and the `steps_explore_search_*` modules (the move and its pin); `model_cards.py`, `steps_explore_run_log*.py`, `run_log/actions.py`, `replay_functions.py`, `replay_script.py` (what a card, the log and a script need to make a flag again); `interactions.py`, `predict_learned.py`, `test_interactions.py` (the changed signature, and a failed power there leaves the pair raw); `report_prepare_types_and_split.py`, `report_explore_leaderboards.py`, `workflows.py`, `docs/workflows.md` (prepare's page and step title, the flags' caption); `copilot/20` (the pin's name, which a repo test asks for); `docs/main-readme.md` (the tutorial's `late` reads `distance_km_log`, so its step 6 now asks for it by hand); `explore_walks.py`, `test_predictions.py`, `test_report_prepare.py` (the log added by hand); `dashboard.html` and `guide.html` built again.
  - *Not run here:* the README's walk and the end-to-end files, so the README's explore counts aren't checked against the new move.
- 2026-12-30, fix phase. `test_steps_prepare.py`: two expectations older than this ticket now follow it (step 6's new title; the finished example's Clean dataset holds no `order_value_log`). The two timing failures (`test_steps_explore_links.py`'s datasets, `test_screens.py`'s mutual information) passed on one rerun with no code change; this ticket touches neither `screens.py` nor `steps_explore_dataset.py`.
- 2026-12-30, review-fix phase. **Fixed:** Standards 1 to 5, and Spec 1, 2, 3, 6 and 7.
  - *A failed power, everywhere it can fail:* a pair's is logged too, in the `interactions_read` row's `not_straightened`. A transform asked for where none was fitted has no λ, and prepare refuses to make it until the Decision gives one; it was made at λ 1, as if fitted.
  - *A run from before 0.7 replays on its own rows:* the steps that fit a power take an optional `seed` again, and with one they read 0.6's sample of 200,000. A new log says `power_rows`, "every Training row"; a log without it gets the seed. `_drop_unread_seeds` is gone. `test_replay_functions.py` tests both. A pre-0.7 Model card holds its fitted powers and has no `zero_flags`, which `design_of` reads as none.
  - *What a power was fitted on:* each entry of a Model card's `straightened` has `fitted_on`: the numbers it takes, the units (the column's own), the values read and those passed over as no number. A pair's record keeps the transform's name and λ alone: the name says which numbers it takes.
  - *Scaling:* `test_making_a_pair_in_both_forms_scales_with_rows` failed on memory, since a power now reads every Training row: 107 bytes a row at its peak, where the bound was 37 for 0.6's sample. That is what this ticket asks (D65), about 107 MB for each million rows and one column at a time, so its bound is 110. Its time bound passes (1.90 times for twice the rows), and so does `test_a_fit_on_straightened_columns_scales_with_the_rows`. Both run with `--full`, workload unchanged.
  - *Smells taken:* `search.LIST_STAGES` names the stages that compare Predictor lists; a move with nothing to offer returns `Offer(refused=...)`.
  - *Declined, the flags' caption on `Move`:* the Report's page has a stage's name and no `Move`, and one sentence for one stage needs no field on every move.
  - *Declined, the literal `"zero_flags"`:* a saved key is written as a literal beside its neighbours in the same records (`"lists"`, `"interactions"`, `"features"`).
  - *Declined, Spec 5 (`would_help`, `lambda_used`, `used_as`):* "proposed" would be untrue in a table that proposes nothing. The words are new, the values the same.
  - *Left for the finish phase, Spec 4:* the beginner reader, on prepare's new pages.
  - *Edits outside Files:* `CONTEXT.md` ("Zero flag"); `replay_functions.py`, `predict_learned.py`, `replay_script.py`, `run_log/actions.py`, `steps_explore_run_log*.py`, `interactions.py`, `steps_explore_interactions.py`, `model_cards.py`, `search.py`, `moves.py` and the `steps_explore_search_*` modules (the fixes above); `test_interactions.py` (the bound, a new test), `test_replay_functions.py`, `test_steps_explore_search.py` (new checks); `tests/repo/test_readme.py` (the README's example now has `decisions`, whose keys are Proposals); `guide.html` and `dashboard.html` built again.
- 2026-12-30, wording phase. The beginner reader's report is [reports/06-beginner-reader.md](../reports/06-beginner-reader.md), word for word but for its local path, written as `<user folder>`.
  - *Reworded:* stops 1 to 3, 7, 9, 11, 13 and 14, and parts of 4 to 6. A transform asked for by hand always says so first in its evidence. The table of shapes' caption says which λ is used where none lies inside, what `lambda_used` and `used_as` are, and that `reason` says why. The README says that the Step 6 stop doesn't list the log. The guide explains the Decision's keys and what λ 0 is on a column with zeros. The flags' caption, the Dashboard and the Run file text give the 20 zeros and 20 other values, so `FEWEST_ZEROS` is now in `moves.py`, beside that caption.
  - *Left, since the fix changes what a sentence claims:* `would_help`'s "much less skewed" (stop 5), and the report's six sentences that claim more than they show.
  - *Left, a change to code or to a file outside this ticket:* a warning for λ 0 on a column with zeros (7), `run.decide`'s refusal (6), the Report's "no transform was offered for it" (8), a reason under the flags' table (10), the step's title (12), and new names for `lambda_used` and `used_as` (4), which the review-fix phase settled.
  - *Edits outside Files:* `moves.py`, `steps_explore_search_moves.py`, `steps_explore_run_log.py` and `docs/main-readme.md` (the wording above); `guide.html` and `dashboard.html` built again.
- 2026-12-30, finish phase. The new test file passes with `--full` (19 tests), and its time for CI's shards is measured: 141.8 seconds.
  - *Edit outside Files:* `tests/file_seconds.json` (that time).

**Rows for the one-function table.**

| Task | Function (tickets) |
|---|---|
| Where a number column is zero, as the flag a model reads | `suite_transforms.zero_flag_of` (0.7's 06) |
| Adding zero flags to the rows a model reads, for the search, a Model card and a later step | `model_cards.with_zero_flags` (0.7's 06) |
| The transforms a person asks prepare for, as Proposals | `suite_transforms.asked_transform_proposals` (0.7's 06) |
- 2026-12-30, maintainer, **checked and merged.** Byte check, 37ba21a8 to 34586660: 443 of 3,785 files differ, from the new `zero_flags` setting and column, prepare's table of shapes, and the columns no longer proposed. Built again and compared: every model on all 10 leaderboards has the same score, to the last digit. A power now peaks at about 107 MB for each million rows, one column at a time, which the work computer has room for.

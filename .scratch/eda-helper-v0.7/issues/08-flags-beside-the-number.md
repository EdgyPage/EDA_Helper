# 08: Yes/no flags beside the number

Type: task
Status: resolved
Blocked by: 05, 06, 53

Design decisions · [D41](../decisions.md#d41---q6)

## What to build

**In the one search:** the flag move, at zero and the median. 10 adds the searched place.

**Separate flag execution from cut discovery.** Own zero, Training median and supplied threshold execution. A value equal to the threshold stays on the lower side. Keep missing distinct and offer the number beside the flag. Ticket 10 supplies any searched place. Remove duplicate cut finding here. Test immediately below, equal, immediately above and missing on new rows.

[D10](../decisions.md#d10---flags-provisional).

- Three flags for a number column: is zero, where Training holds enough zeros; above its median; and above a searched point,
  whose search is 03's and arrives with 10.
- Each is offered beside its number, never in its place, and kept only where Validation shows it helps.
- The median is Training's. A value equal to it counts as not above, and the guide says so.
- The guide says what a flag alone costs: in the probe, a median flag alone caught 74% of a straight line.

## Files

`features.py`, `steps_explore_features.py`, `replay_functions.py`, `replay_recipe.py`, `run_file.py`, tests, the guide, `CHANGES.md`.

## Done when

- The same rule and equality side must be visible in the log, Report, batch predictor and Replay. Preserve full-precision endpoints separately from display rounding.
- Tests: a pile of zeros that matters is found; a flag that adds nothing is not kept; new rows are flagged by Training's median; a
  missing value stays missing.

## Comments
- 2026-12-30, by [D63](../decisions.md#d63---where-the-search-breaks): a flag at the median can matter only together with another. 53 says whether and how such pairs are offered.
- 2026-12-31, by [D76](../decisions.md#d76---the-search-is-built-from-53s): build 53's flags that count together too, by its section 10 (08): pairs of yes/no columns and of numbers above their median, threes of yes/no columns, and a bound that needs no draws. The set is one category for 14's splits; until 14, it is offered as a column.
- 2026-12-31, maintainer, before the tests phase, **what is ready.** `moves.Move` is where a kind of idea plugs in, and 06's `ZeroFlags` in `steps_explore_search_moves.py` is the nearest to this: a flag beside its number, on every Training row, kept only on a paired interval, logged by `option_offered` and `option_chosen`. The zero flag is done. This ticket adds the median's flag, and flags that count together.
  - *Flags that count together* are read from what the model leaves, by the sum in 53's section 10 and its bound, `2 × looks × exp(-t²/2)`. The working code is `moves.py` on the branch `research/v07-53-moves`: read it with `git show`, carry the arithmetic over and not the file.
  - *Until 14* there is no split to group the set's levels, so the set is offered as one column of its cells. Leave a named place for 14.
  - *What a flag is* is held once: the zero, the median and a supplied threshold share one function, with equal to the threshold on the lower side and missing kept apart.
  - *False finds:* on empty tables with 20 and 40 more yes/no columns, and with four rows a Unit, a set is taken in at most 5%.
  - *Built beside this one:* 26, which changes the gates of bins and splines in `steps_explore_features.py`, and 45. Keep edits there small.
- 2026-12-31, tests phase: `tests/toolbox/test_explore_flags.py` pins the interface its docstring lists: `features.number_flag_of`, `features.flags_together_of` and `features.flag_cells_of`, the moves `median_flags` and `flags_together` (their pins too) through `search_branch` and Replay, and one small walk for the log, the Report, both scripts and new rows. `test_moves.py`'s `MOVE_NAMES` holds the two new moves. On model rows a filled value's flag is 0, and `<column>_was_missing` tells it apart; the flag function itself leaves it missing. The searches for sets with nothing planted allow 3 of 60 tables; a scratch version of 53's sum found 0 of 100 in each of the four cases.
- 2026-12-31, implement phase: built the two moves on one shape with `zero_flags` (`_Flags` in `steps_explore_search_moves.py`), 53's sum in `features.flags_together_of`, and Replay's `add_flag_above` and `add_flags_together`. `features.number_flag_of` is the one flag, so `suite_transforms.zero_flag_of` is gone. *Choices left open:*
  - What the model leaves is what each Predictor alone leaves unsaid on every Training row, by the interaction screen's own fit (`interactions.missed_by_each_alone_of`), since a move makes its offer before any fit it could read. It is asked only for a number or yes/no Target.
  - A flag of a set needs 20 Units and 4% of the rows on each side, where 53 asked 60 Units: 60 found nothing in Training parts of 60 Units, and the bound holds at any number.
  - Yes/no columns are those typed so. The set keeps every level Training holds. The place for 14 is the category `FlagsTogether` makes.
  - *Cost,* one thread, 20 yes/no columns and 8 numbers: 100,000 rows 2.2 s and 200,000 4.8 s, and 3.3 and 6.7 s with 4 rows a Unit, in at most 25 MB beyond the columns. With 40 yes/no columns there are some 7 times the sets. The scaling tests weren't run.
  - *Tests changed:* `predictions_of` gives the script a new folder, as `predicted_alone` asks; `test_moves.py`'s check of what an earlier run saved leaves the median's move out, since that move is new to nearly every run, so a search stopped before it starts again.
  - *Outside Files:* the moves, their names, pins and words (`moves.py`, `steps_explore_search*.py`, `search_comparisons.py`, `rules.json`, `dashboard.py` and its page); a model's rows and card (`model_cards.with_flags`); the residual (`interactions.py`); the log, the Report and the script's words (`steps_explore_run_log.py`, `report_explore_cards.py`, `report_explore_leaderboards.py`, `replay_script.py`); the zero flag moved out of `suite_transforms.py`; and `standards.md`'s rows for these functions.
- 2026-12-31, fix phase, *outside Files:*
  - `run_plan.py`: the Search plan counts the median's flags as a stage, since nearly every search is now offered them and the plan promised more halving fits than the search made. The flags at zero and those that count together aren't counted.
  - `copilot/20-the-guided-search.md`: R2 names both new pins. Four phrases say the same in fewer words, to keep the file under its limit.
  - *Expectations changed:* tests that count another stage's fits, or compare kNN's own lists, search without the median's flags (`explore_searches.leave_out_median_flags`). The two Run plan tests in `test_steps_explore_search_lists.py` keep them, one counting 4 more fits. In `test_run_log.py` the made features include the search's flags, a flag's stage keeps "off" unless "on" is shown better, and the check for cells of the data passes over a median flag's cut: the ticket asks for it in full, and the median of an odd number of rows is one row's value.
  - *Found, not changed:* kNN reads the flags its stand-in chose. On `mixed_study`, OLS took the median's flags, and kNN's searched fit then scored 0.393 on Validation (the median miss) on every Predictor and the flags, where without them it scored 0.384 on its reduced space. kNN never compares its lists without the flags.
- 2026-12-31, review-fix phase. Fixed: the plan and the search share the median (`features.median_cut_of`) and the rule for enough rows a side (`moves.has_both_sides`); one check for a yes/no column (`suite_transforms.is_yes_no_column`); names, plain loops and the sentence that says why a set is offered; the rows in `standards.md` are below instead.
  - *Scaling,* `tests/toolbox/test_explore_flags.py -k "search_for_a_set_scales or stop_growing" --full -n 0 -rP`: 250,000 to 500,000 rows took 2.04 times as long with a row a Unit and 1.67 with 4, and the peak grew 142 bytes a row; 4 to 8 numbers beside 20 yes/no columns 1.12 times, with a flat peak; 40 to 80 yes/no columns 1.19 times. Not the cost of making `missed_by_each_alone_of`, nor a whole Workflow's.
  - *What the sum reads* (Spec c2) stays what each Predictor alone leaves, since the offer comes before any fit. Measured on that input, with a number and a flag that matter alone: a set was offered on 0 of 200 tables of 600 rows in each of 8 cases (20 or 40 more yes/no columns, 1 or 4 rows a Unit, a number or yes/no Target).
  - *20 Units a side, not 60* (Spec c3) stays: those 0 of 1,600 use it. A planted pair of yes/no columns as strong as the noise was found on 60 of 60 tables at 240 and at 600 rows with either floor, and on none at 60 rows with either, so 20 showed no gain and no harm here.
  - *kNN reads flags its stand-in chose* (Spec c1), declined here: every move works so (interactions and rote features too), and kNN's own comparison is of lists, a step of the search by 40 and 52. kNN's plain fit, without flags, stays beside its searched one. Letting kNN compare each move by its own scores is a change to the search, for a ticket of its own.
  - *The plan's own rule of more than two values* stays in `_has_median_flag`: the search compares a flag with the columns it reads, which aren't made when the plan is.
  - *Outside Files:* `suite_models.py` and `predict_recipe.py` call the one yes/no check.
- 2026-12-31, wording phase. The beginner reader's report is [reports/08-beginner-reader.md](../reports/08-beginner-reader.md), word for word but for its local path, written as `<user folder>`.
  - *Reworded:* its stops 3 (not the order of the first 40), 4, 7, 9 to 13, 15 and 17, "neither" of stop 5, and the guide's half of stop 1, how to read a formula's coefficients.
  - *Waiting on the user,* since each changes what a sentence claims: stops 2, 5 (the 8 "combinations") and 6, and the six sentences under "claim more than their numbers show".
  - *Left:* stop 1's total for each cell on the card and stop 8's curves, which are code; stop 14, whose bracket every made Predictor's log row has; stop 16, since `copilot/20-the-guided-search.md` is 2 characters under its limit.
  - *Outside Files:* `moves.py`, `steps_explore_search_moves.py`, `replay_script.py`, `report_explore_cards.py` and `dashboard.py` for their words; `dashboard.html` and `guide.html` regenerated.

**Rows for the one-function table.** `standards.md` loses 06's two rows for functions that are gone; 47 leaves those two out of 06's Comments too.

| Task | Function (tickets) |
|---|---|
| What a flag of a number column is, at zero, its median or any cut, and as a model reads it | `features.number_flag_of`, `features.flag_read_of` (0.7's 08) |
| Where a number column is cut for its median flag, and whether a flag has enough rows a side | `features.median_cut_of`, `moves.has_both_sides` (0.7's 08) |
| Two or three flags that count only together, and the category they make | `features.flags_together_of`, `features.flag_cells_of` (0.7's 08) |
| What a flag says, in words, for the log and the Report | `features.flag_text_of` (0.7's 08) |
| What each Predictor alone leaves unsaid of a Target | `interactions.missed_by_each_alone_of` (0.7's 08) |
| Every flag a search offered, from its record | `moves.flags_made_by` (0.7's 08) |
| Adding flags to the rows a model reads, for the search, a Model card and a later step | `model_cards.with_flags` (0.7's 08) |
| Whether a Clean dataset's column is typed yes/no | `suite_transforms.is_yes_no_column` (0.7's 08) |
- 2027-01-01, maintainer: the standard suite ran whole, without a time limit: one failure. `test_the_path_shows_knn_s_own_lists_in_a_table_with_its_reason_under_it` compares kNN's own lists, and now searches without the median's flags, as the other tests that do so. The builder's two untested sentences are softened: why the median's flags are tried, and what flags say together on the Training rows.
  - *For a ticket of its own:* kNN reads the flags its stand-in chose and never compares itself without them (0.393 against 0.384 on `mixed_study`).

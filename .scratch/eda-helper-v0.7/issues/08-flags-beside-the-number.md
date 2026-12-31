# 08: Yes/no flags beside the number

Type: task
Status: open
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

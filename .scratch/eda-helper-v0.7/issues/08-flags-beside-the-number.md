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

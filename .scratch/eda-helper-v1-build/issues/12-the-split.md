# The Split

Type: task
Status: open
Blocked by: 01

## What to build

`eda_helper/split.py`: one three-part Split per Clean dataset (Training, Validation and
Confirmation parts, 60/20/20 by default), never at plain random, never reading the Target,
seeded, versioned in its name. Method `auto`:

- with three or more whole years, forward by whole years, 7 days dropped before each cut;
- with fewer (the usual two), whole weeks held out within each month-of-year so every part sees
  every month, the week never cut, 2 days dropped from fit on each side of a held-out week (the
  cost in Training rows stated, about 23%);
- with no date, Units shuffled within Segments;
- always grouped so a Unit sits in one part, and stratified on the Run file's Target-blind
  columns, a too-small stratum merged into its column's "other" with each merge listed.

Plus the other `split` options of research v1-26 §13 that v1-14 kept (`forward_cycles`,
`blocked_season`, `units_within_segments`, `stratified_random` only with no Unit key and no
date, `column` with the user's partition; `hold_out_units`; `cluster_strata` only when named;
no twinning). Floors of 100 rows and 5 Units per Segment in the Validation and Confirmation
parts where the Segment has them; stratum weights so overall scores estimate the real mix.
Redraws only under the rule written beforehand (every floor met, every standardized difference
at most 0.1, at most 20 draws), the count reported. The match checks, Target-blind, as sizes:
rows and Units per part and Segment, standardized mean difference, KS, one energy distance.
A new season extends a forward split; other shapes are redrawn as a new version. One plain
sentence per shape says what the Confirmation score means.

## Files

- `eda_helper/split.py`
- `tests/toolbox/test_split.py`
- `docs/guide/` the Split's entry is an Idea (v1-29 Q119) and is ticket 25's; none here

## Implements

v1-13 Q48 (the three parts, never plain random, by time, grouped by Unit, stratified by
Segment); v1-14 Q88-Q95 (all the Split's rules); v1-26 (allocation in pandas, not
scikit-learn; merges of rare strata; checks; the §13 options); v1-13 Q61 (the parts' names).

## Done when

- Tests hold, on synthetic two-year and three-year seasonal panels: the shape `auto` picks;
  no week is cut; no Unit spans parts; buffers dropped and counted; floors met where possible;
  the redraw rule and its count; the Target is never read (a test passes a Target column that
  raises on access); 1M rows split in seconds within the memory budget.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The sentence on what the
  Confirmation score means is what a user sees: the beginner reader reads it.

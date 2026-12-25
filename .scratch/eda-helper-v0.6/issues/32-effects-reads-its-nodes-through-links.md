# 32: Effects reads its Nodes through links

Type: task
Status: open
Blocked by: 16, 29

## What to build

Added 2026-12-24 by [D23](../decisions.md#d23---the-topics-left-open-join-06).

16 builds one reader for matching datasets as known before a row's cutoff. Effects still builds its own Unit table,
with its own time rules.

- Effects reads its Nodes through 16's reader: the Run file's links, the known-at columns and the fixed-values mark. A
  Node with no link named joins on the Unit key, as today.
- A dataset joined on several keys, such as staffing by site and day, can then measure a Node.
- One set of time rules. Where effects' rule and 16's differ today, list each case, and take the one that never reads
  what wasn't known. Each is a **result change**, named in `CHANGES.md`.
- The Unit table keeps its counts, happened and hours, and the counts of what was left out and why.
- Remove what the reader replaces.

## Files

`steps_effects.py`, `units.py`, 16's module, `run_file.py`, `report_effects_checks.py`, tests, the guide,
`CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: a Study joined on its Unit key gives the same bytes but for the differences listed; a planted effect of a
  site-and-day dataset is found; nothing recorded after the outcome is read.
- The scaling test of the Unit table passes at its bounds.

## Comments

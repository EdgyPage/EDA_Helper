# 68: Count the overview's file size and its padding together

Type: task
Status: resolved
Blocked by: -

## What to build

Ticket 12's first comparison found one extra space after Forecast's file
size notice. The display of MiB can change length because the pages contain
measured times and memory. `report_publish.finish_overview` reserves exactly
32 characters for the number and the trailing spaces together. Its padding
shrinks by one for every extra character of that number. The byte check
already excludes this measured total and misses its effect on padding.

Keep [D08](../decisions.md#d08---the-byte-check-is-the-gate) strict. In the
complete notice, account for only the spaces explained by the displayed
size. Changing its reserved width, wording, markup, other spaces, a line
break or an adjacent number must still fail. Keep existing checks, including
the check of an unpadded MiB value. No changes to Reports or the Toolbox.

## Files

- `tools/byte_check.py`, `tests/repo/test_byte_check.py` and this ticket.
- The map link.

## Done when

Two otherwise equal overviews whose numbers take five and six characters
and whose padding gives both the same 32-character field compare equal.
The controls for real changes still report a difference. Demonstrate the
width rule against the real publisher as well as the synthetic pair.

## Answer

The byte check now counts the displayed MiB total and the spaces after the
complete notice together. `report_publish.finish_overview` produced both test
pages exactly. The page showing `0.125` had 27 spaces and the page showing
`0.1251` had 26. Both fields took 32 characters and the comparison passed.
Keeping all 27 spaces with the longer number still reported a difference,
as did changes to markup, wording, other spacing, a line break or the row count.

All 9 focused cases passed. The nearby tests passed (568) and the standard
suite passed (10,202 passed, 7 skipped). Ruff passed on both Python files.
Only the dev check changed, so D08 required no Workflow comparison and
there was no user-facing change for the beginner reader.

## Comments

- Maintainer. Keep this with the existing noise definitions and explain
  the dependency there. No rounding allowance. No general whitespace
  normalization. This changes a dev check and no user-facing output.
- Tests at `16335d0`. The three new overview tests in `test_byte_check.py` exercise `byte_check.compare` and `without_noise`. With other pages of 130,900 and 131,000 bytes, `report_publish.finish_overview` matched both examples exactly. Two cases failed as expected. The check flagged 0.125 plus 27 spaces against 0.1251 plus 26, and missed the wider field when 0.1251 kept 27 spaces. Seven controls passed.
- Implementation. For the complete notice, the byte check adds one space
  after the notice per character in the original total. The existing spaces
  stay in place, so the comparison still sees a change in the combined
  width. The existing MiB rule still handles shorter notices. All nine new
  cases passed, as did Ruff on both Python files and `git diff --check`.
- Standards review. Added argument and return type hints to all three new
  tests. Their inputs and assertions are unchanged.
- Standards review. Named the padding in both overview helpers and used
  f-strings so the position of the spaces is explicit in each string.
- Spec review found no issues. The original test expectations remain intact.

# Beginner reader: build ticket 54

The beginner reader (`.claude/agents/beginner-reader.md`, Opus) read the user-facing wording
ticket 54 changed: the new warning in `units.py` (shown in an effects Report under "Warnings
about the data's times") and the guide entries `block-permutation-test`, `held-out-year-test`,
`calibration-curve`, `ols-hc3`, `logit` and `benjamini-hochberg`. Advisory only. "Fixed" or
"Left" after each stop is ticket 54's reply.

## Stops, costliest first

1. **Stuck: the keyless-rows warning** (`units.py`). "staffing has more than one row on 730 of
   its 731 days, so each Unit takes the last row of its day by time: a Node with no Unit key is
   read as one row a day." It hid that the dates carry no time, so "the last row" is the last in
   the file, whatever its site: a Unit may take another site's staff. **Fixed:** "... such as
   one per site. A Node with no Unit key is read as one row a day, so each Unit takes its day's
   last row (by time, then by its place in the file), whatever else that row holds: a Unit may
   take another site's value."
2. **Reread: "periods fits it too ... whose misses in each group find Leads"** (`ols-hc3`,
   `logit`): a lower-case Workflow name opening a sentence reads as a typo. **Fixed:** "The
   periods Workflow also fits it, ... as one of the models whose misses in each group point to
   Leads"; "The effects Workflow fits it ...".
3. **Reread: "the 5 Periods take 80% off one Period's cost"** (`block-permutation-test`): "one
   Period's cost" is defined far above. **Fixed:** "It is the search's own measure: the weeks are
   80% less spread out within the 5 Periods than with all the weeks as one Period."
4. **Reread: "adjusts each Node's estimates in the groups of a Grouping or Period column by
   it"** (`benjamini-hochberg`). **Fixed:** "The effects Workflow also uses it on each Node's
   estimates across the groups of a Grouping column or of Periods."
5. **Moment: "so the table shows each bin's rows; it gives no interval"**
   (`calibration-curve`), and "among each model's fit details" names no heading. **Fixed:** "The
   table shows each bin's rows but no interval, so read a small bin with care"; "in each model's
   collapsed "How this was computed" details". The reader also noted `charts_findings.py`'s
   docstring lists a calibration chart nothing calls. **Left:** drawing it is a listed feature
   (41's hand-on); it should then take the stratum weights (24's hand-on).
6. **Moment: "the frozen Periods"** (`held-out-year-test`): fine, defined earlier. **Left.**

## Claims past their numbers

- `held-out-year-test`: "2026's own boundaries agree with them" said more than the quote's
  "within 2 weeks". **Fixed:** "2026's own search put each boundary within 2 weeks of theirs."
- The keyless warning claimed less than it should: fixed in 1.

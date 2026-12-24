**Beginner reader report: ticket 84**

Scope: I read only what this ticket changes. That is `eda_helper/units.py`, `effects_models.py`, `steps_effects.py`, `docs/guide/total-effect-model.md` and `CHANGES.md`, in the worktree `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-84`. I printed the warnings and Lineage reasons by calling `unit_table_of` on small made-up data. I did not run a whole Workflow or read a finished Report. The two "weren't matched" sentences (stops 5 and 6) are put together from the code.

## Stops

**1. `units.py:833` against `units.py:1150`: two warnings, one after the other, that disagree. Stuck.**
- Quoted, first: "each Unit takes its day's last row (by time, then by its place in the file), whatever else that row holds"
- Quoted, next: "A staffing row stamped after a Unit's outcome isn't read for that Unit, since the outcome was already settled by then: 3 Units took an earlier row of the same day..."
- I expected the second to build on the first. The first says every Unit takes the day's last row, and the second says some don't. I had to work out that the second is an exception.
- "its day's last row, or the last one up to its outcome" in the first would fix it. The ticket says that warning "stays", so this is the user's call.

**2. `units.py:1136`, the dates-only warning. Stuck on what to do.**
- Quoted: "The times in stamped_at are only dates, so the order within the day isn't known: 5 Units took a staffing row from the day of the outcome, and that row may have come after it."
- "The times ... are only dates" took a second read.
- It names a column but not its Node. When the column is `shipped_at`, nothing says that it is the outcome's time and not staffing's.
- It gives no next step, such as attaching times or setting the lag to 1 day. With a one-day lag, the row comes from the day before.
- A staffing table with one dated row a day is the ordinary case, so many users will see this and not know whether to worry.

**3. `units.py:1127` and `1150`, with follow-up days. A reread, then a guess.**
- Quoted: "A staffing row stamped after a Unit's outcome or its 30 follow-up days isn't read for that Unit, since the outcome was already settled by then"
- "its" could be the outcome's or the Unit's. "After its 30 follow-up days" means after they end. I guessed that whichever comes first applies.
- The reason given doesn't fit the follow-up case (see Overclaims).

**4. `units.py:1146`, what "no value" does. A reread.**
- Quoted: "2 Units had no earlier row that day, so no value from staffing."
- I expected to learn whether those Units drop out of the estimate. Neither the warning nor the guide's "the Unit has no value from that Node" (`total-effect-model.md:65`) says so. The duration bullet just above in the guide does: "so it is left out of that column's estimate and of every estimate that holds the duration fixed".
- The counts have no total. The neighbouring warning says "6 of the 6 Units"; this one says only "2 Units".

**5. `effects_models.py:1319` with `units.py:1083`. A reread.**
- As it reads: "4.0% of the run's Units weren't matched at the end, because their keys seem to be written another way there, or hadn't reached it, so they aren't in this estimate, which holds for the Units that did."
- "that did" has nothing clear to point to: did match, or did reach it? The old sentence was clear. "which holds for the Units matched there" would work.
- "the end" isn't named. The Report's own Units paragraph says "ship, the last Node".

**6. `steps_effects.py:1497` and `1529`. A reread.**
- As it reads: "staff has a value only for Units that reached the end, so the Units that did and the Units that weren't matched at the end, because their keys seem to be written another way there, or hadn't reached it, can't be compared on it."
- There are two "it"s, one for the end and one for staff, and a long aside sits between subject and verb. Two sentences would be easier.

**7. `total-effect-model.md:69-71`, now out of step with the new bullet. A reread.**
- Quoted, unchanged line: "every Unit passing on one day shares its value, so the standard errors are clustered by day"
- The new bullet just above says two Units on one day can now take different rows. The module docstring in `units.py` was softened from "Every Unit there" to "Units there", but this line was not.
- I wondered whether clustering by day still applied. It does, but the reason given is no longer quite true.

**8. `total-effect-model.md:65-66`: "The Report counts both." A moment.**
- Both what? The sentence before names one case, Units with no value. The other, Units that took an earlier row, is never named as a case.
- "The Report counts the Units that took an earlier row and those left with no value" would say it.

**9. `total-effect-model.md:63`: "the last row of its day". A moment.**
- Which day is "its day"? It is the day the Unit was first at the Node that staffing points into, less the lag. The bullet doesn't say, and I first took it for the day of the outcome.
- The bullet also doesn't say that it applies only where an outcome time is named. The bullet before it does.

**10. `CHANGES.md:173-175`. A moment.**
- Quoted: "up to its outcome or the end of its follow-up days"
- It doesn't say "whichever comes first".
- It doesn't say that a Unit can now have no value, so an estimate may rest on fewer Units and change from 0.4's.

**11. `steps_effects.py:1154`, docstring. A moment.**
- Quoted: "its last row that day by time, as each Unit takes it"
- This is no longer true for a Unit cut at its outcome. The ticket's Comments already note it.

**Read without a stop:** the `_KeylessRows` docstring, the `has_unmatched_units` descriptions, and the Lineage reason, which repeats the warning in full. The one-day lag warning reads as before.

## Sentences that claim more than they show

- `CHANGES.md:173`: "**Effects no longer reads shared data from after the outcome.**" It still may where either time column holds only dates, and it does where no outcome time is named. The entry mentions neither.
- `units.py:1150-1151`, with follow-up days: "isn't read for that Unit, since the outcome was already settled by then". A row after the follow-up days end can come before the Unit's outcome, or the Unit may have no outcome at all. "Settled" is true only of the outcome cut.

I found no claim of cause and no "significant" without a size in the changed text. "seem to be written another way" and "may have come after it" are suitably hedged.

## The three costliest stops

1. **Stop 1:** the two staffing warnings that disagree about which row a Unit takes.
2. **Stop 2:** the dates-only warning, which names no Node and gives no next step, on what is probably the most common kind of staffing table.
3. **Stop 3:** "outcome or its 30 follow-up days ... already settled by then", which is unclear about which limit applies and gives a reason that fits only one of them.

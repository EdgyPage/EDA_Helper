# Beginner reader: ticket 85, events and outcomes with no time

**What I read.** The changed text in `CHANGES.md`, `docs/guide/total-effect-model.md` (copied into `eda_helper/guide.html`) and `eda_helper/units.py`, plus the unchanged Report code in `eda_helper/report_effects.py` that shows the new counts. All paths are under `<worktree>/`.

**What I ran.** I ran `units.unit_table_of` on the four-order test data with each gap put in, and read the warnings, Nodes' table, caption and Lineage it gave. I did not build a full Report page or read the whole cheat sheet. This covers only what the ticket changes.

## Stops

**1. A visit with no time turns into "never visited". Stuck.**
- `eda_helper/units.py:822`, shown in the Lineage: "How many pick events each Unit had before its shipped_at: 0 for a Unit with none. ... 1 pick event has no time, so it is left out."
- `docs/guide/total-effect-model.md`, the "Inspection: count" and "Rework: happened" bullets: "A Unit never there has a count of 0." and "A Unit never there has the value "no"."
- I expected a Unit whose only pick has no time to have a missing count, or to leave the estimate. I removed the end of u3's only pick. Its "pick: count" became 0 and its "pick: happened" became no, the same as u4, which was never picked.
- The warning says the event "is left out". I read that as "ignored", not as "this order now counts as never picked".
- Nothing in the warning, Lineage or new guide bullet says so. The user should at least be told. Whether 0 is the right value is the user's decision.

**2. The Nodes' table doesn't add up when a Unit is left out. Stuck.**
- `units.py:743` and the caption at `units.py:1067`: "its events, those naming no Unit, those left out for coming or ending after their Unit's outcome time ... and the Units with an event counted."
- With u1's outcome time missing, the order row reads: events 4, naming no Unit 0, left out for ending after the outcome 0, Units with an event counted 3. One event is unexplained.
- The ship row reads 2 Units counted but 3 in "Units shared with the Target's Node".
- The missing Unit is explained only in a warning above the table. The caption never says that left-out Units' events are in "events" but in none of the "left out" columns.
- If that Unit also has an event with no time, that event isn't counted either, and the "no time" column doesn't appear.

**3. The new guide bullet. Reread three times.**
- `docs/guide/total-effect-model.md:63`: "With an outcome time, what can't be placed in time is left out, and the Report warns of it with a count."
- It holds five rules in one paragraph. The first sentence is a flat rule, and the last contradicts it: "Where a Node's dataset has no time column at all, its events can't be checked: they all count".
- So one missing time drops an event, while a whole missing column keeps every event. I looked for a reason and found none.
- "unless the Run file names follow-up days: then an event with no time is left out" took two readings. I had to work out that the end of the follow-up days becomes the limit when there is no outcome.
- One short bullet per case, each with its reason, would have saved the rereads.

**4. "An outcome with no time". Reread.**
- `units.py:1031`: "1 Unit has an outcome with no time in shipped_at, so nothing shows which events came before it: it is left out of every estimate."
- I first took this for an order that hadn't shipped yet, since a blank `shipped_at` usually means that. The guide treats that as a different case, "A Unit that never reached the last Node", which is kept.
- The difference is whether the Unit has a row at the last Node. Neither the warning nor the guide says "row".
- If my shipping table lists unshipped orders with a blank date, they would all be dropped. The warning gives me no hint to check for that.

**5. The no-time-column warning doesn't say what was done. Reread.**
- `units.py:1016`: "pick has no time column, so its events couldn't be checked against the outcome or the edges."
- The two new warnings each end with what happened ("it is left out"). This one stops at "couldn't be checked", so next to them I guessed the events were left out too. They all count.
- The guide says so. The warning should add it, with the risk that some may have come after the outcome.
- The text is older than this ticket, but the ticket relies on it for its third case.

**6. "No time in pick_end" when the pick has a start time. A moment.**
- `units.py:756`: "1 pick event has no time in pick_end, so it is left out: an event counts only where its time shows it came no later than its Unit's outcome."
- The event does have a start, 12:00, before the outcome. "Its time" means its end here, and I had to go to the guide to learn that.
- The Lineage says only "1 pick event has no time", which is untrue of an event with a start. The same goes for the table's column, "events left out for having no time".
- "no end time" would fit where the end is what was checked.

**7. Left-out Units get a line of their own in one case and not the other. A moment.**
- `eda_helper/report_effects.py:485`: "started too late to be followed for the whole follow-up, and are left out."
- Units with no outcome time get no such line. They appear only in the warnings list, after any edge and loop warnings.
- "The run followed 3 Units" comes first, when I gave it 4, so I wondered where one had gone. The ticket already lists this for the maintainer.

**8. "or its 1 follow-up day". A moment.**
- `units.py:756`, with follow-up days: "it came no later than its Unit's outcome or its 1 follow-up day."
- An event can't come "no later than a day". I read it as "the end of its follow-up days, whichever is first", which the guide says for keyless Nodes. The phrase is older; the new warning reuses it.

**9. `CHANGES.md:178`. A moment.**
- "Effects leaves out what it can't place in time. Where you name an outcome time, an event with no time, and a Unit whose outcome has none, are left out and counted."
- "Left out and counted" sounded like a contradiction, because "count" elsewhere means "is used". "Left out, and the Report says how many" is clearer.
- "None" needed a look back to "time".
- The entry above it says an estimate "can rest on fewer Units". This one doesn't, though it is true here too.

## What read easily

- Both new warnings give a number, the column to look in and the reason.
- Singular and plural forms read correctly in the output I saw.
- With no gaps, no extra column or warning appears.

## Sentences that claim more than their numbers show

I found no claim of cause and no "significant" in the changed text. Three sentences say more than is true:

- `docs/guide/total-effect-model.md:63`: "what can't be placed in time is left out". It isn't for a Node with no time column, nor for a Unit that never reached the last Node when there are no follow-up days.
- `CHANGES.md:178`: "Effects leaves out what it can't place in time." The same overstatement, with no exception given.
- `units.py:822`, Lineage: "0 for a Unit with none". The 0 also covers a Unit that has an event with no time, so it states an absence the data doesn't show.

## The three costliest stops, most costly first

1. **Stop 1:** a Unit whose only event has no time is given a count of 0 or "no", the same as one never there, and nothing says so. It can change how I read an estimate.
2. **Stop 2:** the Nodes' table doesn't add up once a Unit with no outcome time is left out, and the caption doesn't say why.
3. **Stop 3:** the guide bullet packs five rules together, opens with one its last sentence contradicts, and gives no reason for the difference.

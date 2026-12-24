# Beginner reader: ticket 90, what effects can't count (second reading)

**What I read.** The working tree's diff against 689c9e47: `CHANGES.md`, `docs/guide/total-effect-model.md`, `docs/guide/adjustment-sets.md`, and the changed text in `units.py`, `effects_models.py`, `graph.py`, `run_plan.py`, `wording.py`, `report_effects.py`, `report_effects_read.py` and `steps_effects.py`. Paths are under `<worktree>/`. I also read the ticket's Comments and the first reader's report (`.scratch/eda-helper-v0.5/reports/90-beginner-reader.md`), so I came to some of these sentences knowing their history.

**What I ran.**
- Three full effects runs, with their Reports searched as text without tags:
  - the events Study with 100 Inspection, 50 Rework and 40 Delivery times blanked;
  - the sites Study;
  - the rework Study.
- `unit_table_of` on the five-order data with untimed picks.

**What I did not do.** I did not read the cheat sheet, every docstring or a Workflow notebook, or open a Report in a browser. For these I read only the code's wording: keys written two ways, late starters, dates-only staffing, a searched graph, and a column that opens a route.

## Stops

**1. The reasons under each estimate. Reread three times.**
- `eda_helper/effects_models.py:1313-1347`. Printed under all four estimates of the events Report: "Of the 2,324 Units in the Split parts this estimate reads, 31 Units had a visit to Inspection with no time, so their number of visits before the outcome isn't known. This estimate uses that number, so it leaves them out of its model. Of the 2,324 Units in the Split parts this estimate reads, 27 Units had ... Of the 2,324 Units in the Split parts this estimate reads, 239 Units were never at Picking ..."
- I expected one short account of who was left out. The same 14-word opening comes three times in one paragraph, and the paragraph comes four times.
- 31, 27 and 239 make 297. But 2,324 less the claim's n of 2,037 is 287, and the graph's source line says "287 left out". I had to guess that some Units are in two groups. No sentence says so.
- Suggestion: open once, list the reasons, and end with the total: "287 in all, as some Units have more than one reason".

**2. "Whether that was before the outcome isn't known. This estimate uses that". Reread twice.**
- `effects_models.py:1342-1347`: "27 Units had a visit to Rework with no time, so whether that was before the outcome isn't known. This estimate uses that, so it leaves them out of its model."
- The first "that" is the visit. The second is whether the Unit had been to Rework. I looked for one meaning for both.
- The count also covers only Units with no other visit that counts. A Unit with one timed and one untimed visit keeps its "yes", but the sentence doesn't say so.
- Suggestion: "27 Units had a visit to Rework with no time and none that counts, so whether they had been there before the outcome isn't known."

**3. "Rows dropped" contradicts itself across its two rows. Reread twice.**
- `eda_helper/report_effects_read.py:120-148`. Row 1: "left out of every estimate: 40 Units whose outcome has no time, as the Units section says". Row 2: "Units that hadn't reached Delivery, the last Node, have no Target value; reached the end is estimated for every Unit".
- "Every Unit" in row 2 can't include row 1's 40. I worked out that it means the 2,960 rows going in.
- Both rows also carry the same step name, so I first took the second for a repeat.
- Suggestion: "for every Unit left".

**4. `CHANGES.md` and the guide disagree on widened intervals. Reread.**
- `CHANGES.md:188-192`: "A level of a category is "higher" or "lower" than the best only where its interval leaves out 0. One estimate's interval isn't widened for how many estimates the run makes".
- `docs/guide/total-effect-model.md:140`: "Apart from that comparison of levels, an interval isn't widened ..."
- The exception is missing from `CHANGES.md`, straight after a sentence about levels, so I took it to cover levels too.
- The guide's "Apart from that comparison of levels" doesn't say what happens instead. Suggestion: "A category's levels are compared together, and their intervals are widened for that."

**5. The list of lost values, with several columns. Reread.**
- `eda_helper/units.py:1329-1339`. Printed: "Among all the run's Units, that leaves 2 Units with no value for weight, pick: happened, pick: duration in hours and staffing's staff and 3 Units with no value for pick: count."
- "and ... and" joins two lists, one inside the other. I ran "staffing's staff and 3 Units" together at first.
- A semicolon before "3 Units" would fix it.
- Naming `staff`, and saying which day it is read for, answers the first reader's costliest stop.

**6. The Nodes' table caption. Reread.**
- `units.py:1159-1175`. It is now nine sentences for ten columns, with every rule in one paragraph.
- "The events that count are the rest, so they add up, with those naming no Unit and those left out, to the Node's events" took two readings. The table did it faster: 0 + 2,936 + 51 + 99 + 3,543 = 6,629.
- "No other column counts them, except that the Units shared with the Target's Node include theirs" explains why Orders shows 3,000 beside 2,960. I understood it only with the numbers in front of me.
- Suggestion: "events = naming no Unit + the three left-out columns + events that count".

**7. "In the Split parts this estimate reads". A moment.**
- `effects_models.py:1313`. It doesn't name the parts. The caption elsewhere says "the Training and Validation parts".
- With the names there, 35 Units in the warning against 31 here would be plain at once. The guide explains it (lines 70-71), but I would meet the Report first.

**8. "That still closes every other route". Reread.**
- `eda_helper/graph.py:823`: "If the graph is right, that still closes every other route between wrap and the Target, and the estimate is only less precise."
- "Closes" and "route" are the graph's own words, and nothing near this sentence explains them. I needed the adjustment-sets entry.
- The sentence it replaced was easier to read but claimed more.

**9. The shared-cause reason. Reread (code wording only).**
- `graph.py:896-898`: "temperature is linked to "supplier" and the Target to "humidity", and each of these leads to reworked, so looking within reworked ties the two together."
- Naming the Nodes helps. "The two" could be supplier and humidity, or temperature and the Target. It means the second pair.
- Why looking within a group would tie anything together is not said here.

**10. The guide's untimed-event bullet. Reread.**
- `total-effect-model.md:66-71`: "the estimate says how many of the Units it reads that is. It reads only some parts of the Split, so that number can be smaller than the Report's."
- "How many ... that is" is hard to parse, and the estimate is itself in the Report. "Than the Units section's" would be clear.

**11. The Run plan's model_fits caption. A moment.**
- `eda_helper/run_plan.py:1636-1639`: "It is 0 for a column no such graph allows, and a graph the search found has no Segments estimated."
- "No such graph" points back to "a graph you drew", one sentence earlier.

## What read easily

- The Units add up: 2,960 followed and 40 left out make 3,000, in the Units section and in "Rows dropped".
- The untimed-outcome Units are now described once, with the advice on a blank date beside the count.
- "Shows no clear change in scrap: the estimate is 0.002" needs no lookup. Nor does "isn't clearly higher or lower than at site south".
- The Lineage now separates never there, there only after the outcome, and not known.
- The Run plan gives its reason first: "Where an exposure may change a column, the run won't estimate within that column's Segments: temperature within reworked or grade, under causal-graph-1 and causal-graph-5; wrap within grade, under causal-graph-1."
- The dates-only advice now says that a lag of one day changes the question.
- The guide gives a reason for keeping a Node that has no time column.

## Sentences that claim more than their numbers show

- `report_effects_read.py`, "Rows dropped": "reached the end is estimated for every Unit". It isn't for the 40 in the row above.
- `CHANGES.md:190-191`: "One estimate's interval isn't widened for how many estimates the run makes". The guide excepts the comparison of a category's levels.
- `effects_models.py:1346`: "27 Units had a visit to Rework with no time". By the code this is only those with no other visit that counts, so more Units may have had one.
- `CHANGES.md:188`: "Effects claims a change only where one is clear." The rule is only that the interval leaves out 0. The same entry then says a few can look clear by chance, so the bold line is stronger than its own text.
- `graph.py:823`: "the estimate is only less precise". This is conditional on the graph, but no number shows how much less, and "only" also assumes the model's straight lines hold.

I found no "significant" without a size in the changed text. The estimate claims I read all sit inside "If the drawn graph is right and complete".

## The three costliest stops, most costly first

1. **Stop 1:** three near-identical sentences under every estimate, whose counts add to 297 where the Report says 287 were left out, with no word on the overlap.
2. **Stop 3:** "Rows dropped" says 40 Units are left out of every estimate, then that one Target "is estimated for every Unit".
3. **Stop 2:** "This estimate uses that", where "that" changes meaning between two sentences, and the count leaves out Units with another visit that counts.

I changed nothing in the repo. My scripts, the Reports' text and one temporary run folder are in the session scratchpad.

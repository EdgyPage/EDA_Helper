# Beginner reader: ticket 90, what effects can't count

**What I read.** I read the uncommitted diff against 689c9e4: `CHANGES.md`, `docs/guide/total-effect-model.md`, `docs/guide/adjustment-sets.md`, and the changed text in `units.py`, `effects_models.py`, `report_effects.py`, `run_plan.py` and `steps_effects.py`. Paths are under `<worktree>/`.

**What I ran.**
- `units.unit_table_of` on the four-order test data, with gaps put in.
- Two full effects runs, reading their Reports as text without tags: the events Study with 100 Inspection, 50 Rework and 40 Delivery times blanked, and the rework Study.

I did not read the whole cheat sheet or every docstring, open the Reports in a browser, or run a searched graph or a yes/no Target. For those I read only the code's wording.

## Stops

**1. A Unit also loses its staffing value, and the warning doesn't say so. Stuck.**
- `eda_helper/units.py:1286-1291`. Printed: "1 pick event has no time in pick_end, so it is left out: ... That leaves 1 Unit with no value for weight and pick: count. An estimate that uses such a column leaves those Units out."
- I took "weight and pick: count" as the full list. In the table I printed, u3's `staff` had also gone from 9 to missing, and no warning named it.
- Staffing is read for the day a Unit was first at pick, and that day now comes only from events that count. u3's pick had a start time, 06:00 on 2 January, so the day looked known to me.
- The guide (`total-effect-model.md:80-81`) says "the day the Unit was first at the Node that staffing points into". It doesn't say that a left-out visit removes that day.
- An estimate that uses staffing would lose Units with no reason given. The loss may be older than this ticket, but the new sentence now reads as complete.

**2. The same gap has two counts. Reread three times.**
- Units section: "That leaves 35 Units with no value for Inspection: count" and "36 Units with no value for Rework: happened".
- Effect estimation (`effects_models.py:1340`): "31 Units had a visit to Inspection with no time" and "27 Units had a visit to Rework with no time".
- I looked for the missing 4 and 9 Units. My guess is that the estimate reads only the Training and Validation parts, but the sentence doesn't say so. "31 of the Units in the Training and Validation parts" would have settled it.
- The three reasons under one estimate are 31, 27 and 239, which sum to 297. The figure's source line says "287 left out". I had to guess that some Units are in two groups.

**3. "how many visits before the outcome that makes isn't known". Reread twice.**
- `effects_models.py:1340`: "31 Units had a visit to Inspection with no time, so how many visits before the outcome that makes isn't known, and they aren't in this estimate, which uses it."
- I first read "the outcome that makes" as one phrase. "It" at the end has no clear noun.
- Suggestion: "so their number of visits before the outcome isn't known. This estimate uses that number, so it leaves them out."
- These sentences repeat under each estimate, in a paragraph that already opens with the robustness value.

**4. The Nodes' table caption. Reread.**
- `units.py:1137-1143`: "no other column counts them, but the Units shared with the Target's Node. A Node's other events, neither naming no Unit nor left out, are the ones that count."
- "But" here means "except". I first read it as the start of a new clause.
- "Neither naming no Unit nor left out" is a triple negative.
- The arithmetic now works. For Inspection, 6,629 less 0, 2,936, 51 and 99 leaves 3,543 events that count. No column shows that number, and the next column, 2,330, counts Units, not events. I tried to match the two first. An "events that count" column would replace the last sentence.

**5. The Run plan's reasons. Reread.**
- `run_plan.py:2221-2227`. Printed: "Under causal-graph-1 and causal-graph-5, the run won't estimate temperature within the Segments of reworked, or temperature within the Segments of grade. Under causal-graph-1, the run won't estimate wrap within the Segments of grade. There, the exposure may change the column, the column is at the Target's own Node, or looking within it could tie the exposure to the Target another way ..."
- "There" has no place to point to.
- Three reasons are offered for three pairs, without saying which goes with which. "The Report gives each reason" helps, but I have to accept the plan before I see the Report.
- "Tie the exposure to the Target another way" meant nothing to me.
- "Temperature" is said twice where "within the Segments of reworked or grade" would do.

**6. The Units left out are said twice, with different advice. A moment.**
- `report_effects.py:482-488`: "40 Units reached Delivery, the last Node, with no time in dispatched_at ... They are left out, so the count above doesn't include them."
- Eight lines later, the warning at `units.py:1084-1091`: "40 Units have an outcome, a row at the Target's Node, with no time in dispatched_at ... If a blank dispatched_at means that the Unit hadn't got there yet, take its row out of that dataset".
- I checked whether these were the same 40. The first says flatly that they "reached Delivery"; the second says they may not have.
- The useful advice is only in the second, the last item in the list.

**7. "Rows dropped" doesn't show the 40. A moment.**
- `report_effects.py:351-363`, unchanged code. The table reads "rows in 2,960, rows out 2,960, rows dropped 0", while the Units section says 40 were left out.
- This is where I would look for them.

**8. "0 for a Unit with no event there that could count". Reread.**
- `units.py:835-848`, in the Lineage: "0 for a Unit with no event there that could count, and missing for a Unit that had one with no time".
- "One" seems to point back to an event "that could count", yet an event with no time doesn't count. I worked out that "could" means "might have".
- The guide's version, "A Unit never there has a count of 0", is clearer. But it leaves out the Unit whose only visits came after the outcome, which also gets 0.

**9. "Shows no clear change in". A moment.**
- `effects_models.py:1088`: "moving wrap from 4.731 to 6.302 ..., shows no clear change in scrap: 0.002 (95% interval −0.044 to 0.047; n = 3,965 Units)."
- This is much better than "changes scrap by 0.002".
- What the bare number after the colon is took a second. "Its estimate is 0.002" would say.
- The explanation is in the guide's effect-size section, which I found only because I was reading it anyway.

**10. The keyless-day advice. A moment.**
- `units.py:1309`: "Attach times of day, or set the Run file's effects.keyless_lag_days to 1, to read the day before."
- I first read both choices as ways "to read the day before". Only the second is.
- It also doesn't say that a lag changes the question, from the staffing that day to the staffing the day before.

**11. The guide's bullets. Reread once.**
- `total-effect-model.md:60-88`. One bullet per case is a clear improvement, and the reason for keeping a Node with no time column answers my old question.
- The bullet on a Node with no Unit key (lines 80-88) still holds about seven rules, and its last sentence, "A lag of one day reads the day before instead", reads as an afterthought.
- "A Unit whose only visits were left out for having no time" (line 52) doesn't cover a Unit with one untimed visit and one that came after the outcome. By the code, that Unit has no value either.

**12. `CHANGES.md:190-191`. A moment.**
- "The effects Run plan says once which exposures won't be estimated within which Segments, and that a graph the search found has none."
- None of what? I had to go to `run_plan.py` to learn that it means no estimates within Segments.

## What read easily

- The Units add up: 2,960 followed and 40 left out make the 3,000 orders.
- A missing count is now told apart from 0 in the table, the warning and the Lineage.
- "It ended no later than" now fits a pick that has a start but no end.
- The no-time-column warning now says "they all count".
- The keys warning quotes two real keys, "U-1" and "U-01", so I could see the risk.

## Sentences that claim more than their numbers show

- `CHANGES.md:188`: "Effects claims a change only where one is clear."
  - The rule is only that the interval leaves out 0. That interval isn't adjusted for the number of estimates, though the p-value beside it is, so some "changes" would still come from chance.
  - A category exposure's claim, level against level (`effects_models.py:828-870`), doesn't go through the new wording at all. By the code it still says "higher" or "lower", even where the interval holds 0.
- `report_effects.py:482`: "40 Units reached Delivery, the last Node". The data shows a row there with a blank time. The Report's own warning says they may not have got there.
- `units.py:1290`: "An estimate that uses such a column leaves those Units out." True, but it reads as the whole loss. Stop 1 shows another column lost.
- `graph.py:809`, unchanged and known to the ticket: "If the graph is right, the comparison is still fair, only less precise." It is conditional, but "fair" is a verdict with no number.

I found no "significant" without a size. The claims that say "changes" all sit inside "If the drawn graph is right and complete".

## The three costliest stops, most costly first

1. **Stop 1:** an untimed visit also removes the Unit's staffing value, and the warning that lists what is lost doesn't name it.
2. **Stop 2:** 35 and 31, and 36 and 27, for what looks like the same gap, with nothing saying which Units each number covers.
3. **Stop 3:** "how many visits before the outcome that makes isn't known" has to be parsed again under every estimate that uses a count.

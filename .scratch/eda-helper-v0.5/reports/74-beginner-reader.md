# Beginner reader: ticket 74, a Node's events as exposures

**How I read it.** I read the diff against `30b285a`: docstrings, refusals, Dashboard help, guide, Copilot file, `CHANGES.md` and `CONTEXT.md`. To see the Report's wording I ran the ticket's planted Study (`make_events_study`) in the scratchpad and read its pages. I changed nothing in the worktree.

**Not seen on a rendered page:** a yes/no Target's claim ("from 1 to 2"), the no-path claim, the "can't be estimated" sentence, and the Dashboard panel in a browser. I read those as source text only. The changed docstrings are on internal modules, not the public functions of the cheat sheet, so I did not reread the cheat sheet.

Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-74/`. "Report" means the run's pages.

## Stops

**1. Which Units a duration removes. Stuck.**
- `docs/guide/total-effect-model.md:43-45`: "It has no duration, so it isn't in that column's estimate."
- Report, Effect estimation, under Picking only (`eda_helper/effects_models.py:1216`): "A Unit that was never at Picking has no hours there, so it isn't in this estimate."
- I expected only the Picking estimate to lose the never-picked orders. The table shows n = 2,115 with 243 left out for all four exposures. Picking's hours are held fixed in the Inspection, Rework and Audit models, so never-picked orders drop out of those too. Nothing beside those three estimates says so.
- The guide's other warning, "adding a duration can change the Node's other estimates", gives a different reason (events not ended) and speaks only of the same Node.

**2. "Each further hour at Picking" is not only hours at Picking. Stuck.**
- Claim: "each further hour at Picking ... changes delivery_days by 0.303". Words in `eda_helper/graph.py:58-62`: "each further hour at {node}", "the hours at {node}".
- I read this as time spent picking. The Lineage in the Library says "the time between events included". In this Study a second pick starts six hours after the first, so much of the "hours at Picking" is waiting.
- The guide, the Dashboard help and `CHANGES.md` say "from the first start to the last end", but none says that gaps count.

**3. The duration's dates: "Nothing to fix", then a refusal. Stuck.**
- `copilot/06-the-causal-graph.md:103`: "Click Save the graph once the line above it reads "Nothing to fix"."
- The page's check (`eventColumnsRefusal` in `eda_helper/dashboard.py`) covers the last Node, a missing Unit key, and count with happened. It does not check that exactly two dates are ticked for a duration. From the code, such a graph would save, and the run would refuse it later (`eda_helper/steps_effects.py:1061`). Only the help paragraph warns me.

**4. The refusal defines the duration differently. A reread.**
- `eda_helper/steps_effects.py:1061`: "the hours from each start to its end, so it needs exactly two date columns attached ... Attach those two alone, or remove the name".
- Everywhere else it is the first start to the last end. "Each start to its end" sounds like a sum of the visits.
- "Remove the name" also held me: on the Dashboard I ticked a box and named nothing. The same phrase is in `eda_helper/rules.json:954-955`.

**5. The few-Units warning is missing where I read first. A reread.**
- Effect estimation says "Whether a Unit had been to Audit is the same for nearly every Unit here (only 11 of the 2,115 had not been there), so there is little to compare".
- That sentence is clear and useful. `overview.html` gives the Audit finding (−0.2764, interval −0.7788 to 0.2261) without it, and so does the Confirmation page. There I took the wide interval to mean "no effect found" rather than "11 Units to compare with".

**6. The added caption sentence. A reread.**
- `eda_helper/effects_models.py:106`: "An exposure made from a Node's events moves by one more visit there, from not having been there to having been, or by one more hour there."
- I first read it as one exposure moving three ways. It never says which goes with count, happened or duration. It appears four times across Causal structure and Effect estimation.
- On Causal structure it also splits "each number in a Node's box is..." from "But a number marked (a check)...", so "But" no longer follows what it contrasts with.

**7. The guide's new paragraph. A reread.**
- `docs/guide/total-effect-model.md:36-45` packs the names, how to tick them, the outcome rule, the unended-event rule, the meaning of a visit, the step sizes and the both-named rule into one bullet.
- "A Unit never there has a count of 0 and no for whether it happened" needed two reads: "no" looks like "none" until you see it is the value.
- "Visit" is defined in the middle, just before its first use there, but the Report uses it with no definition.

**8. Where the yes/no step starts. A reread.**
- `docs/guide/total-effect-model.md:96-98`: "the claim also says which visit or hour, such as "(from 1 to 2)", since the share of yes moves by a different amount from another start."
- I expected to learn why 1 to 2 and not 0 to 1. The step starts at the median (`_one_step_contrast_of`), and no user text says so.

**9. "Only events before the Unit's outcome count". A reread.**
- Guide line 40, `CHANGES.md:98-99`, and the Dashboard's "up to its outcome" state it without condition.
- The Lineage has another case (`eda_helper/units.py:833-837`): "events weren't checked against each Unit's outcome: no outcome time is named". A reader who left `outcome_time_column` empty would believe the filter ran.

**10. Dashboard help paragraph. A reread.**
- `eda_helper/dashboard.py:6367`: seven instructions in one paragraph above the boxes. "Left out of all this Node's columns" and "Then tick it again below" each took a second read.
- The boxes read "Inspection: count", and the help's bracketed words (count), (happened), (duration) do match them.

**11. Copilot step 5. A reread.**
- `copilot/06-the-causal-graph.md:98-100`: "you can tick its events' count or happened, never both. If you tick duration, tick the start and end too and no other date; events not ended by the outcome then don't count."
- It never says what count, happened or duration mean, so a person sent here by Copilot must guess.
- Line 147, "opens as in R7", replaced the actual words "If the drawn graph is right and complete", so I had to look R7 up.

**12. "The same value ..., or none". A reread.**
- `eda_helper/effects_models.py:625`: "Every Unit here has the same value for the number of visits to Inspection, or none, so there is nothing to compare."
- "Or none" could mean no visits, no value or no Units.

**13. Two names for one thing. A moment.**
- Sentences say "the number of visits to Inspection"; tables, charts and the pointers say "Inspection: count". I matched them by the Node's name. Nothing states the match.

**14. "Ended" for an event with one time. A moment.**
- Lineage: "2,986 Inspection events that ended after their Unit's outcome are left out." Inspection has only `inspected_at`, so I looked for an end time.

**15. "Over the same step as before (having been to Rework, on the Training and Validation parts)". A moment.**
- `eda_helper/steps_effects.py:1647`. "Step" is odd for a yes/no change.

**16. `CHANGES.md:97`. A moment.**
- "what each further visit, having been there or each further hour changes": the three subjects run together before the verb.

**Read without a stop:** the refusals for the last Node, a missing Unit key, both names on one Node, and a dataset column with the same name. Also the count and happened claims, and the Lineage sentences for count, happened and duration (apart from stop 14).

## Sentences that claim more than their numbers show

- "each further hour at Picking, with items, ... held fixed, changes delivery_days by 0.303". The number is per hour from first start to last end, gaps included, not per hour at Picking.
- "having been to Audit, ... held fixed, changes delivery_days by −0.3 (95% interval −0.8 to 0.2; n = 2,115 Units)". "Changes" is stated although the interval holds 0, and n = 2,115 hides that only 11 Units had not been there. The verb is the existing pattern, not new here. The planted effect is zero.
- "It has no duration, so it isn't in that column's estimate." (guide) This understates the loss: those Units leave every estimate that holds the duration fixed.
- "Only events before the Unit's outcome count." (guide, `CHANGES.md`) True only where an outcome time is named and the Node has a time.

I found no "significant" without a size in the changed text, and every effect claim I read sits inside "If the drawn graph is right and complete".

## The three costliest stops

1. **Stop 1:** a duration silently removes never-there Units from the other Nodes' estimates, while the guide and Report say it affects only its own.
2. **Stop 2:** "each further hour at Picking" includes the time between visits, which only the Lineage says.
3. **Stop 3:** the Dashboard can say "Nothing to fix" for a duration without exactly two dates, and the run then refuses it.

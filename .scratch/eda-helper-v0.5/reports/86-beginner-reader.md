# Beginner reader: ticket 86

**What I read.** I read the diff from `d81eb66`, the two changed guide entries, the `CHANGES.md` line, and the changed docstrings. The changed docstrings belong to modules, records and functions; I found neither `node_effects_of` nor `why_no_estimate_within` in `eda_helper/__init__.py`, so the cheat sheet looks unaffected. I didn't reread the whole cheat sheet, or open a Workflow notebook, since neither is in this diff.

**What I ran.** I ran effects on the ticket's own synthetic oven and rework Study and read the changed parts of three Reports:
- graphs 1 and 5, with `reworked` and `grade`;
- graphs 1, 3 and 4, with all four Grouping columns;
- a searched graph alone.

All output went to the scratchpad. I edited nothing in the repo.

**Overall.** The main reason reads well on first pass: "temperature comes before reworked in the drawn graph, causal-graph-1, and may change it." I knew why there was no number and which graph said so. The stops are around it.

Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-86/`.

## Stops

**1. The exposure's own Node: two sentences pull against each other. Stuck.**
- `eda_helper/graph.py:892` (`order_not_drawn_note`), as shown under "among Units in the Segment mode = fan":
  > "oven" also holds mode, beside temperature. causal-graph-1 doesn't mark it as recorded before temperature, so it is left out of the effect model rather than held fixed in it beside temperature: if temperature changed it, holding it fixed could hide part of how temperature affects the Target. [...] If the graph is right, the comparison is still fair, only less precise. causal-graph-1 doesn't say which of temperature and mode came first, since both are at "oven": if temperature can change mode, this estimate could mislead.
- I expected one message. The older sentences say mode is not held fixed and the comparison is "still fair". But this estimate is only among `mode = fan`, which the guide says "holds that column fixed too". Then the new last sentence says the estimate could mislead.
- The warning that matters comes last in a long paragraph, after the reassurance.
- It doesn't say what I can do. Marking mode as recorded before temperature would settle it, but I had to infer that from the older sentence.

**2. The shared-cause reason. Stuck.**
- `eda_helper/graph.py:865`, as shown under causal-graph-3:
  > No estimate for temperature at oven (reworked): in the drawn graph, causal-graph-3, temperature and the Target are each linked to something that leads to reworked, so looking within reworked ties the two together.
- I read "something" as one shared thing. The graph has two: supplier (behind temperature) and humidity (behind scrap). Neither is named, so I had to go back to the drawing to find them.
- "Ties the two together" didn't tell me why. Only the guide's cool-oven example did, and the sentence doesn't point there.
- It also says "the Target" where the other reasons name their columns, and starts in lower case after the colon.

**3. The Run plan's sentences. Reread.**
- `eda_helper/run_plan.py:2199`:
  > Under causal-graph-1, the run won't estimate temperature within the groups of reworked. Under causal-graph-1, the run won't estimate temperature and wrap within the groups of grade. Under causal-graph-3, [...] As drawn, an estimate within those groups could show a difference the exposure doesn't make, often because the exposure may change the column. For a graph you drew, the Report gives each reason.
- With three graphs and four columns this is six near-identical sentences inside one long paragraph, between the detectable difference and the time estimate. I nearly missed them.
- "Often because" left me asking what the other cases are.
- "For a graph you drew" made me ask what other kind there is.

**4. The Run plan for a searched graph implies estimates that never come. Reread.**
- For the run with only causal-graph-4 (searched), the Run plan lists just `reworked` and `grade` as not estimated. I took that to mean `site` and `mode` would be, and the table agrees, with `model_fits` of 2 for `site`, `reworked` and `mode`.
- The Report then says (`eda_helper/report_effects_targets.py:85`):
  > The graph search found every graph here, so each estimate is made for every Unit on the Confirmation part, and none within a named Segment.
- That Report sentence is clear on its own. The Run plan is what misled me.

**5. The Run plan table's caption contradicts itself. Reread.**
- `eda_helper/run_plan.py`, `_effects_caption`:
  > once for each group, since an effects run estimates within every group, however small. It is 0 where the drawn graphs rule out estimating every exposure within the column's groups.
- "Within every group" is no longer true, and the next sentence takes it back.
- "Rule out estimating every exposure" can also mean "not every exposure is estimated". `reworked` has one exposure ruled out and shows 2, so I had to work out that it means "none can be estimated".
- The `grade` row still says it makes "how much each Node affects the Target in each group", beside a `model_fits` of 0.

**6. The label before each reason. A moment.**
- `eda_helper/report_effects_targets.py:366`:
  > No estimate for temperature at oven (reworked):
- I read "(reworked)" as a note on the oven. The estimates beside it say "among Units in the Segment reworked = yes", so I expected something like "within reworked". The rest of the sentence clears it up.

**7. Two rules in one reason for `grade`. A moment.**
- `eda_helper/graph.py:855`:
  > temperature comes before grade in the drawn graph, causal-graph-1, and may change it. grade is at "inspection", the Target's own Node. Comparing only Units with the same grade could show [...]
- The middle sentence is left hanging. It doesn't say why being at the Target's Node matters. The other version does: "so it may move with the Target".

**8. The guide's rule: "leaves a route open". Reread.**
- `docs/guide/adjustment-sets.md:46`:
  > If the exposure comes before the column, the column is at the Target's own Node, or the larger set leaves a route open, it makes no estimate there and says why.
- I expected that holding more fixed closes more routes. I had to go back to "a collider" at line 17, and "opened by holding fixed a collider" only comes at line 78. "Opens a route" would have told me which way it goes.
- "Comes before" here means "leads to along the arrows", not earlier in time. I guessed that.

**9. The guide's example. A moment.**
- `docs/guide/adjustment-sets.md:50`:
  > only humidity changes scrap. [...] Scrap then looks higher where the oven was cool
- "Higher" needs humidity to raise scrap, but the text says only "changes". It also needs heat and humidity each to make rework more likely.
- Otherwise this example is the best explanation in the change. It is what made stop 2 make sense.

**10. The guide's bullet in the total-effect entry. Reread.**
- `docs/guide/total-effect-model.md:28` is seven sentences holding three rules and an exception. It comes first in the list, before the bullets saying what model is fitted. I lost the thread at "The same column can be allowed for one exposure and not for another".

**11. Three words for one thing. A moment.**
- The Run plan says "the groups of reworked", the guide and table caption say "a column's levels", the claims say "the Segment reworked = yes", and `CHANGES.md` says "groups". I checked `CONTEXT.md` for Segment and Grouping column, which counts as a stop.

**12. A docstring sentence under the wrong heading. Reread.**
- `eda_helper/effects_models.py:25-31`: the new "Which Segments" bullet was put in the middle of the contrast bullet. "`difference_from_earlier_of` sets an estimate made again beside the earlier one" now reads as part of which Segments are estimated. It belongs to "The contrast" above.

## Sentences that claim more than they show

New or changed text:
- `docs/guide/total-effect-model.md:28`: "A Segment is estimated only where the graph allows it." By the code's own docstring, a column no Node holds is still estimated "since the graph says nothing of it", and so is one at the exposure's own Node. "Isn't estimated where the graph rules it out" is what happens.
- `CHANGES.md:167`: "Effects no longer estimates an effect within groups the cause can change." This calls the exposure "the cause" as a fact, and it is only the drawn graph that says what it can change. The `mode` estimates are also still made where the exposure might change the column.

Older text that the new estimates now sit beside:
- "If the graph is right, the comparison is still fair, only less precise", shown on the `mode = fan` and `mode = still` estimates, directly before "this estimate could mislead".
- "changes scrap by 0.01 (95% interval −0.07 to 0.09 [...])", for `mode = fan`, p = 0.801. "Changes" is stated though the interval holds 0. The Principal findings add "no direction is clear"; the Segment claims don't.

I found no overclaim in the refusal reasons. "May change it" and "could show a difference that temperature doesn't make, or hide one it does" are properly hedged.

## The three costliest stops

1. **Stop 1**, the exposure's own Node: "still fair" and "not held fixed" sit directly before "could mislead", on an estimate made within that very column.
2. **Stop 2**, the shared-cause reason: "something" hides two different Nodes, and "ties the two together" doesn't explain itself.
3. **Stops 3 and 4 together**, the Run plan: repeated sentences buried in a long paragraph, and for a searched graph they imply Segment estimates that are never made.

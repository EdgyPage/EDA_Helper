# Beginner read: ticket 28, effects that depend on another column

**What I read:** the changed CHANGES, CONTEXT, guide, docstring and refusal text. I also built the Report of the ticket's own synthetic Study (temperature changes scrap for grade B only) in the scratchpad.

**What I didn't read:** the whole cheat sheet, or a Workflow notebook from start to finish. This diff changes neither. None of the refusals or special-case sentences marked "code only" appeared in this Report; I read them in the source.

Paths are under `<worktree>/`.

## Stops in the Report

**R1. Stuck. The overview never mentions the find, though the Objective asks for it.**
- `overview.html` of the example run: "The Objective: Does temperature's effect depend on the supplier?" The findings are then the two average effects, scrap "0.6776 (95% interval 0.6110 to 0.7441)" and weight.
- I expected the answer: 1.11 with grade B and −0.26 with grade A. It is only in the Effect estimation page, under "Where an effect depends on another column".
- The overview also says "Only 2 of this run's results came with both a number and its interval". The dependence claim has both, so this now reads as untrue.
- On the Effect estimation page, the 0.68 comes first with no pointer to the find below it. The Confirmation page doesn't mention the find either, though the find's leading figure comes from the Confirmation part.

**R2. Stuck. The count of tests is wrong.** (`report._adjustment_group`; the ticket lists it as left undone)
- The average effect on scrap: "< 0.001 after Benjamini-Hochberg over 5 tests". The find: "after Benjamini-Hochberg over 2 tests".
- The same section says "Of the 4 pairs tried", and the guide says pairs are adjusted "apart from the estimates' own family" (`docs/guide/effect-dependence.md:52`).
- I tried to work out 5 and 2 and couldn't. In the ledger, each of those two p-values is adjusted over 1 test.

**R3. Stuck. The missed-difference sentence.** `eda_helper/report_effects_targets.py:140`
- "In the pair hardest to read, a difference between two groups smaller than 0.3166 could have been missed, so not finding one doesn't mean there is none."
- "Hardest to read" sounded like hard to understand. I think it means the pair with the least precise estimate.
- The sentence leaves out the 80% that defines the number. I read 0.3166 as a line above which nothing is missed. Only the guide (lines 69-71) says a difference of that size is found 80% of the time.
- It names neither the pair nor, here, a unit.

**R4. Reread. Which 4 pairs?** `report_effects_targets.py:131` and `:117`
- "Of the 4 pairs tried on scrap, 1 showed a dependence". The three without a find aren't named; I had to open the table.
- "Pairs that weren't tried" lists temperature by wrap. The table shows the swapped pair, wrap by temperature, was tried. The reason doesn't say so, so I thought wrap had been skipped.

**R5. Reread. The find's first sentence.** `eda_helper/effects_models.py:2258`
- "on the Confirmation part, moving temperature from −0.6704 to 0.6578, its 25th to 75th percentile in the earlier estimate, with its adjustment set held fixed, changes scrap by 1.11 with grade = B and by −0.26 with grade = A, a difference of 1.37 (...)"
- It holds five ideas before the first result. "The earlier estimate" is mentioned before any earlier estimate has been given.
- The average effect's claim names what is held fixed ("with grade and moisture held fixed"). This one says only "its adjustment set", so I had to look it up.

**R6. A moment. "The change with grade = B less the change with grade = A was 1.39".** (just before `effects_models.py:2219`)
- I read "less" as "smaller" first. "Minus" would have been immediate.

**R7. A moment. "Exploratory" on a figure that comes from the Confirmation part.**
- I expected a find estimated again on set-aside rows to say whether it held up, as the average effects do ("Held up on the rows set aside for checking"). It gives no such verdict.

**R8. Reread. Table caption.** `eda_helper/steps_effects.py:552-556`
- "The difference is between the two groups of the column furthest apart for their spread." I couldn't tell what is spread, or whether the groups or the effects are far apart. The guide's line 62 repeats it. I think it means the largest difference compared with its standard error.
- "smaller than detectable could have been missed" doesn't read as a column name until you see the table.

## Stops in the refusals and special sentences (code only)

**F1. Reread.** `effects_models.py:1820`: "Its levels are compared within each named Segment instead."
- If the run names no Segment, nothing is compared. The example Report says "there is no named Segment here".

**F2. Stuck.** `effects_models.py:1919`: "one Unit alone fixes one of the model's coefficients, so its standard errors can't be worked out."
- I don't know what that means or what I could do about it.

**F3. Reread.** `effects_models.py:2095`: "the model can't tell how the exposure's change goes with this column from what is held fixed."
- "The exposure's change" and "goes with" could each mean two things.

**F4. Reread.** `effects_models.py:2229`: "it draws no path from ... to the Target but through ... Does grade act on scrap itself, or go with something not drawn?"
- I didn't know what to do with my answer. Do I add an arrow?

## Stops in the guide entry (`docs/guide/effect-dependence.md`)

**G1. Stuck, line 40.** "That holding the modifier fixed too leaves no route open... it holds the exposure's adjustment set and the modifier, and, where that opens a route, every measured Node that leads to any of the three."
- Which three? The code's docstring says the exposure, the Target and the modifier.
- "Opens a route" isn't explained here, and I expected holding more things fixed to be safer.

**G2. Reread, lines 22-26.** "unless more than 1 Unit in 100 was there after the exposure's Node by over an hour. The reason then asks whether..."
- It is one long condition, and "the reason" hasn't been introduced. It means the reason printed in the Report.
- The next bullet uses "at least 99 Units in 100", so I had to work out whether the two rules are the same.

**G3. Reread, line 28.** "never at a Node the exposure's leads to". The word "Node" is missing after "exposure's".

**G4. Reread, line 45.** "Not that relations are straight lines." In a list of what the method assumes, one bullet says what it doesn't assume.

**G5. Reread, lines 43-44.** "If the exposure goes with two columns and its effect depends on one, the other can be found too."
- This is a warning about false finds, but it sits among the assumptions. The Report doesn't pass it on beside a find.

**G6. A moment, line 34.** "A Node's time is read at the event its values come from." I had no example to picture it with.

**G7. Stuck, lines 86-101.** "cubic curve that may turn at its quartiles, with a step at each tenth", "Wald test", "some score of one's groups", "first canonical correlation".
- This is under "Going further", so I skipped it at little cost. The 0.5 rule for listing two columns as one find is only here, and the Report uses that rule.

## Stops in CHANGES, CONTEXT and the docstrings

**C1. Reread.** `CHANGES.md`, 0.6.0: "settled before it, by your graph's arrows, the Nodes' times or its mark".
- What mark? The guide explains it: the graph marks the column as recorded before the exposure.

**C2. Reread.** `CONTEXT.md:294`: "such as a supplier's grade that oven temperature's effect on scrap differs by". I had to untangle the grammar.

**C3. Reread.** `effects_models.py:1469`: "were its p-value the smallest of the family's". I couldn't see why the smallest p-value sets the bar.

**C4. Stuck.** `eda_helper/graph.py:974`, `adjustment_set_with`: the first sentence runs about five lines and has two fallbacks inside it.

**C5. A moment.** `effects_models.py:1569`, `effect_dependences_of`: no `>>>` example, so I couldn't picture `node_times`. This module, `graph.py` and `steps_effects.py` have none anywhere, so that may be the convention for internal functions.

## Sentences that claim more than their numbers show

1. **`effects_models.py:2219`:** "This says that the change differs between these groups."
   - It is added to every find. When the interval holds 0, it directly follows "That interval holds 0, so the Confirmation part alone doesn't show the difference." When the find couldn't be estimated again, it is still added. In both cases it is stated as fact.
2. **Overview:** "Only 2 of this run's results came with both a number and its interval". See R1.
3. **Report, adjustment counts:** "over 5 tests" and "over 2 tests". See R2.
4. **`report_effects_targets.py:140`:** "a difference between two groups smaller than 0.3166 could have been missed". It implies that anything larger couldn't be. See R3.
5. **`report_effects_targets.py:131`:** "1 showed a dependence". No size, and no "if the drawn graph is right", in the summary line. The claim below it gives both.
6. **Guide, line 97:** "Two groups' effects differ with about twice the standard error of the one figure for every Unit, so finding a difference of the same size takes about 4 times the Units."
   - It is stated for any two groups. As far as I can work out, it holds for two groups of about equal size and spread. With a small group it would be worse.

"Changes scrap by 1.11" is causal wording, but it sits inside "If the drawn graph is right and complete", so I didn't read it as an overclaim. "It doesn't say that changing grade would change it" was clear and useful.

## The three stops that cost the most

1. **R1.** The overview leaves out the answer to the run's own question and shows only the average, 0.68, which describes neither grade.
2. **R2.** "Over 5 tests" and "over 2 tests" contradict the text around them, and no reader could work them out.
3. **R3.** "In the pair hardest to read ... smaller than 0.3166 could have been missed" has no 80%, no pair name and an unclear phrase. It is the sentence I'd rely on when nothing is found.

I changed nothing in the repo. The example run is at `<scratchpad>/br/run/study/run-effects-delivery-1`.

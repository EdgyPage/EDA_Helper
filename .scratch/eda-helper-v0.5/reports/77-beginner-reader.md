# Beginner reader: ticket 77

**What I read**
- Every changed sentence in the diff.
- The Statistics guide entries around those sentences.
- A Report I built from the tests' synthetic Study of Nodes' events: its overview, index, Effect estimation and Confirmation sections, and its Lineage sentences.

**What I did not see rendered**
- The explore run's Confirmation caption. The full example walk passed my 10-minute limit, so I read that caption from the source.
- The Dashboard page in a browser. I read its text from the source.

Paths are relative to `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-77`. "Not new" marks text this ticket did not write.

## Stops

### Dashboard, Causal graph page

1. **`eda_helper/steps_effects.py:160-163`**, shown on the page after "An effects run would refuse this graph:" (`dashboard.py:5915`): "Attach those two alone, or untick or remove that name, in the next version of the graph."
   - I expected to be told to fix the drawing in front of me. "The next version" reads as if this one were already saved. It isn't, and Save is off, so I wondered whether I had to save it first.
   - "Those two alone" could also mean removing the Node's other, non-date columns.
   - The wording suits the run's refusal, not the page. **Reread.**
2. **`eda_helper/dashboard.py:5909`**: "Nothing to fix: ready to save as ..."
   - This still shows when the page hasn't read the dataset's `columns.json`, so the dates were never checked. `CHANGES.md` says so ("once it has read the dataset's `columns.json`"), but the page doesn't.
   - I would trust "Nothing to fix" and then be refused by the run. **Reread, after seeing CHANGES.md.**
3. **`eda_helper/dashboard.py:6402-6403`**: "every column of this Node then also leaves out an event that had not ended by it."
   - I had to find what "it" was (the outcome time) and what "also" added to the paragraph above. **Reread.**

### Effects Report

4. **`eda_helper/effects_models.py:1258-1259`**, rendered: "243 Units were never at Picking, or had no visit there that counts, so they have no hours there and aren't in this estimate."
   - "That counts" stopped me: counts by what rule? The rule (before the outcome time, and ended by it) is only in the guide. In a Report full of "Inspection: count" I first read it as the count column. **Reread.**
   - Under Audit's and Rework's estimates I also asked why Picking matters. The answer is that the hours at Picking are held fixed, but the sentence doesn't say so. **A moment.**
5. **`docs/guide/total-effect-model.md:47-48`**: "The Report says how many."
   - In the Report I built, Effect estimation says how many. The Confirmation section shows only "n = 578 Units" and never says how many were left out for having no hours. I went looking for it. **Reread.**
6. **`docs/guide/total-effect-model.md:50-52`**: "With an outcome time, naming the duration also leaves out, for every column of that Node, an event that started before the outcome and ended after it".
   - The sentence before says only events "before" the outcome count. I had to work out that, without the duration, an event is judged by its start alone. **Reread.**
7. **`docs/guide/total-effect-model.md:49`**: "(`outcome_time_column`)".
   - It doesn't say which section of the Run file holds it (it is `effects`). **A moment.**
8. **"each further hour from first start to last end at Picking ... with ... the hours at Picking ... held fixed"** (rendered; `graph.py:99` and `graph.py:102`).
   - The new step is clear. The shorter "the hours at Picking" in the other claims still sounds like time worked there, without the gaps. The ticket chose to keep it. **A moment.**
9. **`docs/guide/total-effect-model.md:107-110`**: "Where fewer than 1 Unit in 20 had been to the Node ... the Report warns".
   - The code warns only for "happened", not for a count or a duration. With a count I would wait for a warning that never comes. **A moment. Not new.**
10. **`docs/guide/total-effect-model.md:82-83`**: "A category exposure isn't estimated either".
    - The Toolbox's own code compares a category's levels with the best level, and the tests' Report shows "site east, the best site". I couldn't tell which to believe. **Reread. Not new, but it is in an entry this ticket edits.**

### Confirmation caption (`eda_helper/steps_explore_confirmation.py`)

11. **`:599-600`**: "The Bayesian network shares no complete Confirmation rows with these models, so it doesn't limit the rows they are scored on."
    - The "so" runs backwards for me. If every model needs shared rows and none are shared, I expected no rows left. The missing step is that the network is set aside because it shares none. **Stuck.**
12. **`:605-606`**: "The count also leaves out 40 rows the Bayesian network can't predict, whether or not this table lists the network."
    - Is "the count" the 440 or the 480, and are the 40 already out of the 440? The sentence before ends "those not marked left out, with ... present", which reads as a full account of the 440. I also wondered why a model that isn't in the table removes rows from it. **Reread, nearly stuck.**
13. **`:584-587`**: "those not marked left out, with value and the Unit key present and every Predictor of every list present."
    - Marked by whom, and where? "Every list" of what? Predictor lists (full, pruned) aren't mentioned in this caption. **Reread.**
14. **`:572-577`**: "How the models picked on the Validation part score on the Confirmation part, beside the baseline."
    - I read "How the models picked" as a question about picking and had to restart. "Top slots", "plain fit" and "guided search" also arrive unexplained. **Reread.**
15. **`:572-577` beside `:78-83`** (`RANKED_SENTENCE`).
    - The caption lists the picked models twice in slightly different words: "each other kind of model (family)" and "each other family". Only one list includes the Segments' best. I compared them line by line to find the difference. **Reread.**

### Report index (`eda_helper/report_topics.py`)

16. **`:228`**: "Another Workflow can cover it: the explore or describe Workflow."
    - "Can" is honest, but it doesn't say what decides it. **A moment.**
17. **`:250`**: "Look for why in the warnings the notebook showed as the run was made."
    - It is awkward to read, and someone sent only the Report has no notebook to look in. **Reread.**
18. **`report_effects.py:95`**, rendered: "No what-if scenarios were requested. Name one in effects.what_if to cover it."
    - It never says `effects.what_if` is in the Run file, or what "naming" a scenario looks like. **A moment.**

### Statistics guide

19. **`docs/guide/approximate-kernel-svm.md:64-65`**: "To keep the model out of the search as well, list it in `suite.pin`".
    - "List it" made me picture `["approximate_kernel_svm"]`. Elsewhere `suite.pin` is an object (`"pin": {"logit": {...}}`). The entry shows no example and doesn't say what to write if I only want it pinned. I couldn't act on this sentence. **Stuck.**
20. **`docs/guide/approximate-kernel-svm.md:62-64`**: "it may not try the top of both ranges together. The plain fit has no such limit."
    - Three settings are listed above, so I had to work out that "both" means `rows` and `components`. "Plain fit" isn't explained in this entry. **Reread.**
21. **`docs/guide/approximate-kernel-svm.md:86-87`**: "A lower error is better, and so are a higher AUC and a higher skill."
    - Calibration is in the list just above, but this sentence doesn't say which way is better for it. **A moment.**
22. **`docs/guide/intrinsic-dimension.md:35-36`**: "The reduced list may then keep too few components".
    - This entry never introduces "the reduced list". That name is defined only in the kNN entry. **Reread.**
23. **`docs/guide/intrinsic-dimension.md:41-42`**: "the rows vary in about three ways. It doesn't say how much of the variation three components hold."
    - These sound contradictory at first, and then I asked why the search caps the components at that number. The entry doesn't say why the two differ. **Reread.**
24. **`docs/guide/leaderboard.md:63-65`**: the Report says "within each other's intervals", and the guide says "That means only that the intervals overlap: a tied model's score can still lie outside the winner's interval".
    - The guide is correcting the Report's own sentence. I reread to see which was right. The ticket leaves the Report's half for 66. **Reread.**
25. **`docs/guide/leaderboard.md:81-82`**: "the search could still have made a gain or a loss, as large as either end of the interval."
    - I needed an example with two numbers, such as an interval from -0.3 to 0.8 minutes. **Reread.**
26. **`docs/guide/shuffle-test.md:33`**: "The Target gate uses it where swapping whole Units finds nothing."
    - "Target gate" isn't explained or pointed to here. I looked it up in `CONTEXT.md:357`. **Reread, one lookup.**
27. **`docs/guide/shuffle-test.md:47-49`**: "a p shown as 0.050 may lie just above 0.05 and not pass."
    - With the default 99 copies, every p is a whole number of hundredths, so this can't happen. I tried to build a case and failed until I assumed more copies. It needs "with more copies". **Reread.**
28. **`docs/guide/robust-regression.md:33-37`**: "Compare its coefficients with OLS's before you use them."
    - Compare for what? Robust regression is proposed because its coefficients differ from OLS's, so a difference tells me nothing about whether the fit stopped early. The ordered Logit and quantile entries say "don't rest a conclusion on them", which I can act on. **Stuck.**
29. **`docs/guide/robust-regression.md:33-35`**: "there is no usual miss to measure the large ones against, and the standard errors are missing."
    - I reread to link zero misses to the solver stopping. **Reread.**
30. **`docs/guide/elastic-net.md:43-47`**: "If that was a fit on the five folds, which choose how hard to shrink (the penalty's strength), another strength might have been chosen."
    - It is hard to parse, and it doesn't say what to do about it. **Reread.**

### CHANGES.md

31. **`CHANGES.md:107-121`**, the Effects item.
    - One paragraph holds the feature, the outcome time, who is left out and the Dashboard's check. I lost track at "naming the hours leaves out". **Reread.**
    - "The Dashboard says when the hours lack their start or end date" also omits that the check fires for a third date. **A moment.**

### Read without a stop

- The few-Units warning on the overview, in Effect estimation and in Confirmation ("only 11 of the 2,115 had not been there ... the estimate rests on those few").
- "came after its Unit's outcome" and "ended after its Unit's outcome" in the Lineage.
- The one-Factor sentence in the index.
- The new index order.
- The random forest paragraph.
- "That is not a 1% chance that the relation is noise."
- The new 15-column explanation.
- The ordered Logit and quantile convergence paragraphs.

## Sentences that claim more than their numbers show

None of the ticket's new sentences does. These sit beside its changes and are not new:

- **`docs/guide/leaderboard.md:79-80`**, quoting the Report: "the search's gain wasn't confirmed: the plain fit does about as well on the Confirmation part". An interval that includes 0 doesn't show the two are about equal. The new sentence right after says so, and contradicts the quote.
- **`docs/guide/leaderboard.md:63-64`**, quoting the Report: "the top 6 are within each other's intervals". Overlap doesn't show that, as the new text says.
- **`docs/guide/total-effect-model.md:126-127`** and the rendered Report: "the two differ by no more than chance alone gives with this many Units in each part". For Audit the difference is -0.4 (95% interval -2.0 to 1.1), resting on 2 Units in Confirmation. The numbers show only that a difference wasn't detected. The Report's next lines soften this, but the sentence alone reads as a finding.

## The three costliest stops

1. **Stops 11 and 12, the Bayesian network sentences in the Confirmation caption.** One has a "so" that runs backwards. The other leaves it unclear whether the 40 rows are already out of the 440.
2. **Stop 19, "list it in `suite.pin`".** It is the only fix offered for keeping the model out of the search, and I would have written the wrong shape in the Run file.
3. **Stop 28, "Compare its coefficients with OLS's before you use them".** It is an instruction with no way to read the result, for a method chosen because it differs from OLS.

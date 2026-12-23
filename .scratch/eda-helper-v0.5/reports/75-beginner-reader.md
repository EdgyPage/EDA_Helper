# Beginner reader: ticket 75

**What I read:**
- the diff from 30b285a, including the `CHANGES.md` entry and the entry before it
- the changed private docstrings (no public docstring changed)
- the guide entries for Leads, skill against the baseline and the Unit-resampled interval

**What I ran:** the tests' two small three-year Studies (a number Target and a three-class Target) on the worktree's code, with reduced resamples, to see the real caption and table. Study files went to a scratch folder and no repo file was edited. I did not run a whole Workflow notebook or build a full Report. No guide or Copilot text changed.

The number Study's caption, new part:

> The why_scored column says why each model is scored here: "chosen" for the models checked from the Validation part, "for the Leads" for any other model with a Segment table, and "baseline" for the baseline where it is neither. Where at least two models have Segment tables, Confirmation checks whether each Lead's gap persisted for those same models. 2 other models were compared on Validation only.

## Stops

Line numbers are in the worktree `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-75`. Stops 1 to 8 are on text this ticket wrote or moved. Stops 9 to 11 are on older text beside it.

1. **`eda_helper/steps_explore_confirmation.py:88`**: `"chosen" for the models checked from the Validation part`
   - Expected: "chosen" to mean chosen as best on Validation, and to match `compared_for_first`.
   - Confused by: "checked from the Validation part" does not say who chose, or for what. In the number Study, `knn (full)` is `chosen` but `compared_for_first` is False, while two other `chosen` models are True. I had to go back to the caption's first sentence and on to its last one to work out that knn is there as a Segment's best. "Chosen" covers two reasons, and the column that promises "why" does not separate them.
   - Held me: a reread, nearly stuck.

2. **Same file, line 89**: `"for the Leads" for any other model with a Segment table`
   - Expected: a reason in plain words.
   - Confused by: "Lead" and "Segment table" are not explained here. The purpose comes only in the next sentence, and nothing links the two. I looked up Lead in `CONTEXT.md` (a counted stop) and the Leads guide entry. "Any other" also hides that a `chosen` model may have a Segment table and be used for the Leads too, so I first read the check as using only the "for the Leads" rows.
   - Held me: a reread and a lookup.

3. **Same file, lines 539-541**: `Where at least two models have Segment tables, Confirmation checks whether each Lead's gap persisted for those same models.`
   - Expected: whether it happened in this run, and where to see the answer.
   - Confused by: it is conditional, although the run knows how many models have tables. "Gap" (misses more there than overall) and "persisted" (seen again in the latest year) are not explained, and it does not point to the Leads table.
   - Held me: a reread.

4. **`CHANGES.md:56-57`**: `Scoring fewer models changes no score of a model still scored, no Lead and no claim.`
   - Expected: a comparison with 0.4, since the sentence before it is about 0.4.
   - Confused by: the entry just above says its own change "can change which models win and which Leads appear". Read in order, the two seem to contradict each other. The second means this change alone. "No claim" is also a Toolbox word I had to guess at.
   - Held me: a reread.

5. **`eda_helper/steps_explore_confirmation.py:543-545`**: `2 other models were compared on Validation only.`
   - Expected: which two, and why they were left out.
   - Confused by: they are not named, there is no pointer to the Leaderboard, and no reason is given. I wondered whether they had failed. The reason ("not chosen, and no Segment table") has to be inferred from two sentences earlier.
   - Held me: a moment.

6. **Same file, line 553, the table's title**: `value's chosen models on the Confirmation part`
   - Expected: every row to be a chosen model.
   - Confused by: the table now has a column where only some rows say `chosen`; the others say `for the Leads` or `baseline`. The title is older, but the new column makes it contradict the table.
   - Held me: a moment.

7. **Same file, lines 533-534, from the code, not seen rendered**: `The Bayesian network shares no complete Confirmation rows with the other models, so its Confirmation score is unavailable.`
   - Expected: the network to be one of the models needed here.
   - Confused by: in a long history this now appears even when the network was not chosen and has no Segment table. The same caption then also counts it among the models "compared on Validation only". That gives two different reasons for one missing row. The sentence about the Leads' check also disappears in this case, with no word on whether the check ran.
   - Held me: a reread.

8. **Same file, lines 319-321, from the code, not seen rendered**: `A long history treats a fitted network the same way even where the network itself isn't scored`
   - Expected: the caption to tell me if a model that is not in the table reduced the rows.
   - Confused by: only this private docstring says so. A user would see a lower `rows` count with no explanation, and the caption's row sentence counts only Training and Validation rows.
   - Held me: a reread.

9. **`eda_helper/suite_models.py:976-978`, older text in this caption**: `480 of 480 training rows and 480 of 480 validation rows. The rest were left out.`
   - Expected: the count of Confirmation rows, since this is the Confirmation table.
   - Confused by: that part is not mentioned, and "the rest" is zero rows here.
   - Held me: a moment.

10. **`eda_helper/steps_explore_confirmation.py:522-527`, older text**: `The models checked from the Validation part (...): each leaderboard's winner and the best of each other family in its top slots, and the best model of each Segment, scored together on the Confirmation part, on one set of resamples, with the baseline for their skill and ...`
    - Expected: a short opening sentence.
    - Confused by: it is one very long sentence. "Family", "top slots" and "skill" are unexplained, and it does not say which named model met which rule. I needed it to decode `chosen`.
    - Held me: a reread.

11. **The caption as a whole**
    - Expected: two or three sentences above a table.
    - Confused by: it is one unbroken paragraph of a dozen sentences. The explanations of the two neighbouring columns, `compared_for_first` and `why_scored`, are separated by two other sentences, and come in the opposite order to the columns.
    - Held me: a reread.

`CHANGES.md:54-60` otherwise read clearly on what is scored, what 0.4 did and where to look. "The table can be shorter" was useful.

## Sentences that claim more than they show

- **`CHANGES.md:56-57`**: "Scoring fewer models changes no score of a model still scored, no Lead and no claim." It is stated as a certainty. The ticket's tests support it on small Studies, and it holds for this change alone, but beside "0.4 scored every model" it reads as "your Leads will match 0.4's", which the entry above denies.
- **`CHANGES.md:55-56`**: "the models with Segment tables, which show whether each Lead's gap persisted". The caption limits this to at least two models with tables, and the guide limits it to a repeat under the same rule on later data. "Show whether" is a little strong.
- **Caption, line 540**: "Confirmation checks whether each Lead's gap persisted". This is not an overclaim about a result, but "persisted" sounds permanent when it means "seen again in the latest year".

I found no causal claim and no "significant" without a size in the changed text. The claims under the table give an estimate, an interval and n.

## The three costliest stops

1. **Stop 1:** `chosen` does not say chosen for what, and seems to disagree with `compared_for_first` (`knn (full)`: chosen, False).
2. **Stop 2:** `for the Leads` needs the glossary and the guide, and "any other model" hides that chosen models may serve the Leads too.
3. **Stop 4:** "no Lead" changes, directly after an entry saying which Leads appear can change.

## Wording that would have saved me the stops (advice only)

- **Caption:** "The why_scored column says why each model is here. "chosen": it was picked on the Validation part, to compete for first place or as a Segment's best. "for the Leads": it was not picked, but it has a Segment table, and every model with one is used to check whether each Lead's gap shows again in the latest year. "baseline": the yardstick. 2 other models on the Leaderboard were neither picked nor given a Segment table, so they were compared on Validation only."
- **`CHANGES.md`:** "This change on its own alters no score of a model still scored, no Lead and no claim; the change above can."

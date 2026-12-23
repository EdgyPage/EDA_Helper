# Beginner reader: ticket 76, the Predictor record

**What I read**
- The docstrings and sentences of `eda_helper/predictor_record.py`, the two new guide entries, the four new `CONTEXT.md` entries, and the "Mutual information" and "The shuffle test" entries they lean on.
- No Workflow imports the module yet, so there is no notebook or Report to read. I ran `predictor_record_of` on the test file's synthetic data and read the sentences it returned. Screens, comparisons and importances were made-up inputs, so the numbers quoted below only illustrate the wording.
- I did not reread the rest of the Toolbox's docstrings or the cheat sheet. I changed no file.

Paths are relative to `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-76/`.

## Stops

### Sentences the record prints

1. **`eda_helper/predictor_record.py:445-448`, class "noise". Stuck.**
   - Quote: "It didn't show a relation with the Target on its own, or together with another Predictor (...), and no fitted model was shown to rely on it."
   - I expected "noise" to mean every reading came back empty. The same row also printed "Whether ols (pruned) relied on it for the whole Target is uncertain: the fall in its score ... was 0.01 (95% interval −0.1 to 0.1), and the interval holds 0."
   - So one row says both "noise" and "uncertain", and "uncertain" is also the name of a different class. I had to read `_class_of` to learn that an interval holding 0 still counts as noise.

2. **`predictor_record.py:406-448`, a class that ignores the second question. Stuck.**
   - The class never looks at `comparisons`. From the code, a row could say "adding it to the same other Predictors improved the Validation score by 0.4 (95% interval 0.2 to 0.6)" and still be classed "noise".
   - The module docstring's definition of "noise" (lines 17-18) doesn't mention this. I expected such a gain to rule noise out, or a sentence saying why it doesn't.

3. **`predictor_record.py:421-422`, evidence for "interaction-only". Reread.**
   - Printed: "Together with left it tells more about the Target than the two do apart: interaction information 0.5414, p = 0.007, adjusted p = 0.050."
   - Nothing says whether 0.5414 is large, or gives its unit. The guide says not to compare it between Targets, but gives no way to judge it within one.
   - `left` is a Predictor's name, but reads as an ordinary word. Names have no quotes or code marks.
   - An adjusted p of exactly 0.050 made me check whether the limit is "below" or "at or below". The sentence doesn't state the 0.05 cutoff, while the near-copy sentence does state its 0.8.

4. **`predictor_record.py:373-375`, "not relied on". Reread.**
   - Printed: "the fall in its score when this Predictor was shuffled was −0.1 (95% interval −0.2 to −0.01)."
   - A negative fall is a rise. I had to work out that the model scored better with the Predictor shuffled.

5. **`predictor_record.py:314-318`, whole lists compared. Reread.**
   - Printed: "In ols, using the list with it instead of the list without it left it uncertain whether the Validation score improved: the gain was 0.01 (...), for the class late."
   - "it" is the Predictor twice, then a filler word. "for the class late" comes after the numbers, where it reads as part of the interval, and "late" isn't marked as a level's name.
   - "The two lists also differed in 1 other Predictor" doesn't name it.

6. **`predictor_record.py:332-335`, "Validation score by 0.4". Reread.**
   - No unit and no score name (error in minutes? AUC?). The same holds for "its score fell by 0.3". I can't tell whether 0.4 is big.

7. **`predictor_record.py:277-287`, the association sentence. A moment.**
   - Printed: "On its own, over the whole Target, the test grid didn't show a relation ... and mutual information didn't show a relation".
   - "On its own" attaches to the test grid, not to the Predictor. "over the whole Target" puzzled me until I found that other readings can be of one class.
   - It gives p-values only, with no size of the relation and no pointer to one.

8. **`predictor_record.py:482-485`, "uncertain" where a relation was found. Reread.**
   - Printed: "It relates to the Target on its own, and the chosen list does without it but holds no near-copy of it. The closest is lead: Pearson r = 0.6335 ..."
   - The class is "uncertain", but nothing in the sentence says what is uncertain. I expected "why it was left out isn't known".

9. **`predictor_record.py:441`, "It can't be classed". A moment.**
   - It does have a class, "uncertain". "how far ridge (full) relied on it" as an item of missing evidence also took a second read.

10. **`predictor_record.py:604-605`, the shuffle sentence. A moment.**
    - Printed: "its values were shuffled over single rows 139 times from seed 41".
    - "over single rows" made me stop; "one row at a time" is what I took it to mean. 139 is an odd number with no reason given.

### Docstrings

11. **`predictor_record.py:205-212`, `predictor_record_of`. Stuck.**
    - There is no `>>>` example. It takes `ModelRows`, `Screen`, `ListComparison` and `ModelReliance`, and I couldn't build a call without opening the test file.
    - "`grid` and `mutual_information` are the two screens' results" doesn't say which functions return them. `screens.mutual_information` I found only through the guide.

12. **`predictor_record.py:205-212`, "pick", "chosen list", "chosen model's list". Reread.**
    - Three names for one thing. The argument is `pick`, the field is `in_pick`, and the sentences say "chosen list". None is a `CONTEXT.md` entry.

13. **`predictor_record.py:127-132`, `PredictorRow.kind`. A moment.**
    - "`kind` is its class", while elsewhere "class" also means a level of the Target (`covers` "names the class"). Two meanings of "class" in one module.

14. **`predictor_record.py:111-114`, `isolated`. Reread.**
    - "`isolated` is False where the model's score fell only when the Predictor was shuffled together with others." I expected it to describe the Predictor. It is also True for "not used" and "not measured", where nothing was isolated.

15. **`predictor_record.py:22-26`, "I(y; X, Z) - I(y; X) - I(y; Z)". Reread.**
    - The formula comes before any plain example. The guide's oven example made it clear. The docstring doesn't point to the guide entry.

16. **`predictor_record.py:28-29`, "a missing indicator goes where its Predictor goes". Reread.**
    - I read "missing indicator" as an indicator that is absent. It means a column that marks missing values.

### Guide: `docs/guide/interaction-information.md`

17. **Lines 44-46, the example. Reread.**
    - "Together with sheet_thickness it tells more about the Target than the two do apart: interaction information 0.21, p = 0.005, adjusted p = 0.02".
    - "it" is never named (oven temperature, I guessed). The section is headed "how to read it", yet it doesn't say whether 0.21 is a lot. The 0.69 maximum that would help is three sections later, and only for one kind of Target.

18. **Lines 33-36, "The Toolbox draws at least 99 copies, and more for a larger family, so that one Predictor alone can still pass." Reread.**
    - I needed "The shuffle test" (1 / (copies + 1) against alpha / k) to follow why.

19. **Lines 37-40, "Where too few Units have the same number of rows for that". Reread.**
    - Why Units must have the same number of rows isn't explained here. The answer is in "The shuffle test", which this bullet doesn't cite.

20. **Lines 62-64 and 70-72, "Going further". Reread.**
    - "nats" isn't explained here; "Mutual information" explains it.
    - A negative value is explained, but not what the record says when the largest value is negative.

21. **Line 5, "Runs as: `predictor_record.predictor_record_of`". A moment.**
    - Both new entries describe it as something the Toolbox runs. No Workflow calls it yet, so a reader would look for it in a Report and not find it.

### Guide: `docs/guide/redundant-predictor.md`

22. **Lines 36-37, "One near-copy is enough, but only one is looked for at a time." Reread.**
    - The two halves seem to disagree. The next sentence cleared it up: Predictors are compared one by one, never as a combination.

23. **Line 23, "associated with it at 0.8 or more, or at -0.8 or less". Reread.**
    - The same 0.8 applies to Pearson r, the correlation ratio and Cramér's V. I don't know whether 0.8 means equally close on all three, and the entry doesn't say. "Going further" explains 0.8 only for r.

24. **Lines 30-32, "such as the correlation ratio or Cramér's V". A moment.**
    - Both have their own guide entries, but there is no "(see ...)" as there is for VIF.

### `CONTEXT.md`

25. **"Redundant Predictor": "left out of the chosen list, which holds a near-copy of it." A moment.**
    - "near-copy" has no definition here. The 0.8 is only in the guide.

"Interaction information" and "Interaction-only" read cleanly.

## Sentences that claim more than their numbers show

- `predictor_record.py:420` and `:459`: "It relates to the Target on its own". The evidence is one adjusted p-value of 0.05 or less from either screen. The association sentence's "showed a relation" is the more careful wording. No size is given.
- `predictor_record.py:421`: "Together with left it tells more about the Target than the two do apart". Stated as fact on an adjusted p of 0.050. Line 420's first half ("didn't show") is careful; this half isn't. The ticket's own comments report 4% of pure-noise Predictors classed this way.
- `predictor_record.py:62`, the class name "noise". It states that nothing is there, where the evidence is only that nothing was shown. The guide says it can't tell you "That there is nothing to find", but the record's sentence doesn't.
- `predictor_record.py:362`: "relied on it for the whole Target: its score fell by 0.3 (...)". Fair, since size and interval are given, but the score isn't named.
- `docs/guide/interaction-information.md:46`: "says that the pair tells something about failures that neither tells alone." Certain, on adjusted p = 0.02.
- `docs/guide/interaction-information.md:58`: "A near-copy of the partner would score almost as high." Stated without "usually", and with no number.
- `docs/guide/redundant-predictor.md:63`: "a redundant one would be useful if its near-copy were missing." A prediction the record never tests; "could be" is what it supports.
- `docs/guide/redundant-predictor.md:14`: "left out because something else carries it". Gives a cause for the model's choice. The record shows only that a near-copy is in the list.

I found no bare "significant" and no claim that a Predictor causes the Target.

## The three costliest stops

1. **"Noise" beside contrary readings in the same row (stops 1 and 2).** A row can say noise, "uncertain" reliance and, from the code, an improved Validation score, with nothing to reconcile them.
2. **`predictor_record_of` has no example (stop 11).** I couldn't call it without reading the tests.
3. **Interaction information has no scale (stops 3 and 17).** Neither the printed sentence nor "how to read it" lets me judge whether 0.54 or 0.21 is large.

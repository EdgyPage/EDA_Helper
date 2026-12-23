# Beginner reader: ticket 76, the Predictor record (second read)

**What I read**
- The docstrings and sentences of `eda_helper/predictor_record.py`, and the two docstrings made public in `eda_helper/screens.py`.
- The guide entries `docs/guide/interaction-information.md` and `docs/guide/redundant-predictor.md`, plus "The shuffle test" and the first half of "Mutual information", which they lean on.
- The new `CONTEXT.md` entries.

**How I read it**
- No Workflow calls the module, so there is no notebook or Report to read. I ran `predictor_record_of` on the test file's synthetic data and read what it returned.
- The screens, comparisons and importances were made up, so the numbers quoted below only illustrate wording. The interaction values were computed.
- I didn't reread the cheat sheet or the rest of the Toolbox. I changed no file.
- I saw the first reader's report, so I wasn't fully fresh. The stops below are ones I found in the current text.

Paths are relative to `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-76/`.

## Stops

### Sentences the record prints

1. **`eda_helper/predictor_record.py:496`, the opening of "uncertain". Stuck.**
   - Printed: "Whether it tells anything about the Target is uncertain. Together with the Predictor right, it showed more about the Target than the two do apart: ... adjusted p = 0.025, where an adjusted p-value of 0.05 or less counts as shown. Some evidence was unavailable: the result of the test grid and any fitted model's importance."
   - The first sentence says nothing is known, and the second says something was shown. What is uncertain here is whether it also relates on its own, so "interaction-only" can't be given. I had to read `_class_of` to learn that.
   - "Whether it tells anything about the Target is uncertain. A fitted model relied on it: ols (pruned)." has the same clash. I expected the reason: the readings disagree.

2. **Lines 516 and 427, one row with opposite answers. Reread.**
   - One row printed "adding it to the same other Predictors improved the Validation score by 0.4 (95% interval 0.2 to 0.6)" and "ols (pruned) read it but didn't rely on it".
   - Each is clear alone. Nothing says that a gain between two lists and a shuffle in one fitted model can disagree. My inputs were made up, so this pairing may be rare.

3. **Lines 367-371, a whole-list gain beside "noise". Reread.**
   - From the code, a "noise" row can say "using the list with this Predictor instead of the list without it improved the Validation score", then "its own part was not isolated".
   - The evidence for "noise" never mentions that gain. A score fall shared with other Predictors does rule out noise (line 522), but a gain shared with other Predictors doesn't. I expected the same treatment, or a reason for the difference.
   - "1 other Predictor" isn't named.

4. **Lines 535-544, the interaction sentence. Reread.**
   - Printed: "interaction information 0.5414, where the largest possible for this Target is 1.386, p = 0.007, adjusted p = 0.025, where an adjusted p-value of 0.05 or less counts as shown."
   - The scale helps, but it sits between the value and its p. "1.386, p = 0.007" first read as the p of the 1.386. There are two "where" clauses in one sentence.
   - "than the two do apart" can mean each alone or the sum of both. The formula says the sum.

5. **Line 331, "With it read on its own, for the whole Target". A moment.**
   - Awkward opening. It gives p-values only, with no size of the relation and no pointer to one.

6. **Lines 384 and 415, "the Validation score by 0.4", "its score fell by 0.3". Reread.**
   - No score name or unit, so I can't judge the size. The ticket already records this as left, because the inputs don't carry it.

7. **Lines 498-505, "noise" evidence. A moment.**
   - It now reads honestly. The last sentence, "For ols (pruned), the interval of the fall in the score holds 0, which doesn't show reliance and doesn't rule it out", took a second look: "the fall" hasn't been introduced yet, since shuffling is only mentioned in the reliance sentence.

8. **Line 742, "single rows traded its values 139 times from seed 41". A moment.**
   - 139 looks arbitrary. The guide says more copies are drawn for a larger family, but the sentence doesn't.

9. **Lines 465-469, "(the test grid: adjusted p = 0.001 and mutual information: adjusted p = 0.001)". A moment.**
   - Colons inside an "and" list read badly.

### Docstrings

10. **Lines 241-249, `predictor_record_of`. Stuck.**
    - There is still no `>>>` example. It needs `ModelRows`, two `Screen`s, `ListComparison` and `ModelReliance`, and I built a call only by borrowing the test file's helpers.
    - It names the functions behind `grid` and `mutual_information`, but not what makes a `ModelRows`.

11. **Lines 143-148, `PredictorRow`. Reread.**
    - `partner` is "the Predictor it copies or matters together with". For "noise" it is None, yet `interaction_information` holds a number and the evidence names the Predictor it was measured with. Someone reading the fields can't tell whose value it is.
    - Where a found interaction ends as "uncertain", `partner` is also None.

12. **Lines 19 and 127, "uncertain" used twice. Reread.**
    - It is a class of a Predictor and also a state of a reliance reading. A "noise" row can hold an "uncertain" reading. The docstring's "An interval that holds 0 doesn't show reliance" explains it only once you know both uses.

13. **Lines 29-33, "quartile bins", "the entropy of its bins". Reread.**
    - The guide says "quarters", the docstring "quartile bins". "Entropy" isn't explained here. The guide's "all there is to know about the Target" is what made it clear.

14. **Lines 39-44, "its time grows up to the cube of the Predictors". A moment.**
    - I wanted a time I could plan with. The ticket has measured ones (some two minutes for 40 of 50 left out), but the docstring has none.

`training_positions_of` and `predictor_column_of` in `screens.py` read cleanly.

### Guide: `docs/guide/interaction-information.md`

15. **Lines 48-52, the example. Reread.**
    - "in the row of oven_temperature" assumes a table I haven't seen.
    - The example gives "some 30% of the most any pair could". It doesn't say whether 30% is a lot in practice, or that a small share can still pass the test.

16. **Lines 35-39, the family and the copies. Reread.**
    - "with too few copies, even the lowest possible p-value wouldn't" needs the rule 1 / (copies + 1) from "The shuffle test". It is cited, but one worked number here would save the trip.

17. **Lines 80-82, a negative value. A moment.**
    - It explains what a negative value means, but not what the record says when even the best partner gives one.

18. **Line 5, "Runs as". A moment.**
    - Both entries describe something the Toolbox runs, but no Workflow runs it yet. This ends when ticket 53 calls it.

### Guide: `docs/guide/redundant-predictor.md`

19. **Lines 34-35, "The same line is used for every measure." Reread.**
    - It doesn't say whether 0.8 on the correlation ratio or Cramér's V is as close a copy as r = 0.8. Lines 59-61 explain 0.8 only for r.

20. **Lines 21-23, both conditions. A moment.**
    - A near-copy that showed no relation on its own isn't "redundant". That follows from the rule, but I had to work it out.

### `CONTEXT.md`

21. **"Predictor record", "the chosen list". A moment.**
    - "Chosen list" is used in three entries and defined in none. I took it to be the list of Predictors the chosen model reads.

## Sentences that claim more than their numbers show

- `docs/guide/redundant-predictor.md:64`: "a redundant one would be useful if its near-copy were missing." The record never tests this. "Could be" is what it supports.
- `docs/guide/redundant-predictor.md:63-64`: "An irrelevant one shows no relation to the Target wherever you put it". Fair as a definition, but no test here shows it.
- `docs/guide/redundant-predictor.md:14`: "left out because something else carries it". This gives a reason for the model's choice. The record shows only that a near-copy is in the list.
- `docs/guide/redundant-predictor.md:49`: "It relates to the Target as its near-copy does". At 0.8, about a third of its variance is its own (line 60), so "much as" would be fairer.
- `docs/guide/interaction-information.md:65`: "A near-copy of the partner would score almost as high." Certain, with no number. "Usually" is missing.
- `eda_helper/predictor_record.py:521`: "a fitted model relied on it". The evidence sentence gives no size or interval. The reliance sentence in the same row does.
- `eda_helper/predictor_record.py:516-518`: "adding it alone improved the Validation score of ols, with the gain's interval wholly above 0". It gives a direction with no size. The contribution sentence has the size.
- The class name "noise" still says more than "no relation was found", but its evidence sentence now corrects that.

"It showed a relation to the Target on its own" and "it showed more about the Target" are now worded to match their evidence. I found no bare "significant" and no claim that a Predictor causes the Target.

## The three costliest stops

1. **"Whether it tells anything about the Target is uncertain", followed by evidence that it does (stop 1).** The sentence doesn't say what is uncertain or why the class isn't something else.
2. **`predictor_record_of` has no example (stop 10).** I couldn't call it without the test file.
3. **The interaction sentence packs a value, its maximum, two p-values and a cutoff into one line (stop 4).** I had to reread it to see which number belongs to which.

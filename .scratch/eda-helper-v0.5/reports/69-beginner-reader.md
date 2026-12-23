# Beginner reader: ticket 69, the screens module

**What I read:** the diff against 8e998b8 in the v05-69 worktree. That covers the three new Statistics guide entries, the docstrings in `eda_helper/screens.py`, the new `CONTEXT.md` entry, and the existing shuffle test and VIF pruning entries they lean on. No Workflow runs the screens yet, so there was no Report to read and I ran nothing. The change adds no refusals or printouts.

All paths below are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-69/`.

## Stops: guide entries

### `docs/guide/relieff.md`

1. **Lines 10-14. Stuck.** "Take one order and the ten orders most like it. If two of them had different packing times, which Predictors differ between them?"
   - "Two of them" reads as any two of the eleven. Line 21 and "Going further" show that each pair is the drawn order and one of its ten neighbours.
   - The next sentence ("differs more between look-alike rows whose Target differs than between those whose Target is the same") took two rereads.
   - A tiny worked example with one order and two neighbours would have carried me through.
2. **Lines 41-44. Reread.** "machine differed 4 percentage points more often where the Target differed than where it didn't."
   - This works for a category Predictor and a yes/no Target. The entry's running example is packing time, a number, where "where the Target differed" has no plain meaning.
   - Nothing says how to read a score for a number Predictor, or what a negative score means.
3. **Lines 35-37. Reread.** "the nearest rows of an order all come from its own site. Site then never differs between them, scores 0 and isn't kept, however strongly it relates to the Target."
   - I expected a strong Predictor always to be found, so this is an important warning. It is the last of three bullets.
   - "Few Predictors and many rows" has no number, so I can't tell whether my data is at risk.
4. **Lines 22-24. A moment.** "a number its difference divided by the distance from its 1st to its 99th percentile, at most 1."
   - I had to work out that the cap applies to the result, not to the distance.
5. **Lines 56-62. Reread.** Relief, ReliefF and RReliefF arrive in three lines, and then "The Toolbox uses RReliefF's form for every Target".
   - The entry is titled ReliefF, so I wondered which one I was getting.

### `docs/guide/stability-selection.md`

6. **Lines 56-61. Stuck.** "the mean number of noise Predictors kept is at most q² / ((2t - 1) p). The Toolbox sets t = 0.75 and wants at most 1, which gives q at most the square root of p / 2."
   - Here `p` is the number of Predictors. In the sibling entries `p` is a p-value.
   - "Wants at most 1" doesn't say 1 of what. It means one noise Predictor kept on average.
   - I had to do the algebra myself to reach the square root of p / 2.
7. **Lines 24-25 with 29-30. Reread.** "A Predictor is kept where at least 75% of the halves chose it at one strength."
   - The rule is incomplete here, because only some strengths count. That arrives five lines later and is explained only in "Going further".
8. **Lines 20-21. Reread.** "a lasso at 12 strengths of penalty".
   - Lasso is explained at line 10, but "penalty" never is. I guessed that a stronger penalty sets more coefficients to 0.
9. **Lines 38-39. A moment.** "A fit that hasn't settled after 1,000 steps counts as it stands, and the screen's result says how many did".
   - "How many did" can be read as how many settled, the opposite of what is meant. It also doesn't say what to do if the count isn't 0.

### `docs/guide/mutual-information.md`

10. **Lines 11-12 against 54-55. Reread.** The entry says it sees "a Predictor that changes only how much the Target varies", then "a pair whose separate patterns are flat is missed."
    - I took "flat" to mean a flat average, which contradicts the first statement. It must mean flat in both average and spread.
11. **Lines 43-45. Reread.** "Order size: score 0.21, adjusted p = 0.004".
    - I couldn't tell whether 0.21 is large. The scale (at most about 0.69 for an even yes/no Target, 2.30 for ten bins) is only in "Going further", lines 63-65.
12. **Lines 37-39. A moment.** "Equal values on the edge of a bin are dealt at random".
    - I needed a second look to see that this is about ties, for example many orders of size 1.

### In more than one entry

13. **`mutual-information.md:33-34`, `relieff.md:30`. A moment.** "get the Benjamini-Hochberg adjustment".
    - I know the name only. The entries point to "The shuffle test" but not to the Benjamini-Hochberg entry, which exists.
14. **`mutual-information.md:53`, `relieff.md:52`. Reread.** "VIF pruning then looks for that overlap."
    - The VIF pruning entry says nothing is dropped until a Decision accepts it. The screen returns a `pruned` list with the drops already made, and no entry says the screen gives two lists.

## Stops: docstrings in `eda_helper/screens.py`

15. **All four public functions (lines 90, 101, 131, 171). Stuck.** None has a `>>>` example, and each takes `rows: ModelRows`.
    - Neither the module nor the functions say how I get a `ModelRows`. I had to open `suite_models.py`, where the class docstring says `model_rows_of` makes it.
    - Most Toolbox modules have no `>>>` example either, so this may be intended for internal functions. However, the guide names these as what it "Runs as".
16. **Line 8 against line 132. Reread.** "asks whether rows alike in every Predictor but one differ in the Target".
    - The function's docstring asks the reverse: does this Predictor differ more where the Target differs? The guide says nearness sums over all the Predictors, so "every Predictor but one" isn't what is computed.
17. **Lines 177-179. Stuck.** "at most the square root of (2 x `CHOSEN_SHARE` - 1) x `MOST_FALSE_KEEPS` x the Predictors judged."
    - Three constants to look up, and it is unclear how far the square root reaches. The guide's example (32 Predictors, a mean of 4 or fewer) is much easier.
18. **Lines 75-81. Reread.** The `Screen` docstring puts five fields in one paragraph.
    - "Both lists hold a filled number's missing indicator beside its Predictor; the evidence doesn't" made me look up missing indicators.
19. **Line 91. A moment.** "`ranking` is the Target's `table:tests-ranked`".
    - I guessed this is a Report table's name. Nothing says where to get it as a DataFrame.
20. **Line 3 against `Screen.kept`. A moment.** "the Predictors it keeps" could mean `kept` or `pruned`. The docstring doesn't say which one a model should use.

`CONTEXT.md:352` (**Predictor screen**) read cleanly, apart from "judges each Predictor whole", which needs the module docstring's "never its 0/1 columns" to make sense. A moment.

## Sentences that claim more than their numbers show

- `docs/guide/stability-selection.md:63-64`: "Shah and Samworth showed that the limit holds for such pairs of halves too, however many pairs are drawn." Lines 33-35 and 59-61 call the limit only "a guide" here, so this last word sounds firmer than the entry's own caveats.
- `eda_helper/screens.py:178-179`: "That is what bounds the noise Predictors kept to `MOST_FALSE_KEEPS` on average." It is stated as fact. The guide says the assumption isn't checked and the limit is only a guide.
- `docs/guide/relieff.md:35-36`: "With few Predictors and many rows, the nearest rows of an order all come from its own site." "All" is a certainty; it can happen, but the text shows no numbers for when.
- `docs/guide/mutual-information.md:52-53`: "Two Predictors that repeat each other are both kept". This is only true if they pass the test at all.
- `docs/guide/mutual-information.md:44-45`: "says that order size tells something about packing time beyond what shuffled copies show". Mild: at adjusted p = 0.004 it is strong evidence, not proof.

I found no causal claims and no bare "significant". The "What it can't tell you" sections are clear and helped me.

## The three costliest stops

1. **ReliefF's opening explanation** (`docs/guide/relieff.md:10-14`, stop 1). It is the core idea, and "two of them" sent me the wrong way. The score example (stop 2) doesn't rescue it for a number Target.
2. **The limit in stability selection** (`docs/guide/stability-selection.md:56-61`, stop 6, and the same formula at `eda_helper/screens.py:177-179`, stop 17). `p` changes meaning, "at most 1" has no noun, and the algebra is left to me.
3. **No way in to the functions** (`eda_helper/screens.py:90-171`, stop 15). There is no example, and nothing says where `ModelRows` comes from.

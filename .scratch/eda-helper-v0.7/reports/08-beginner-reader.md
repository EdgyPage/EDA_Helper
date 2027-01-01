# Beginner reader: ticket 08, flags beside the number

**What I read**
- The diff in `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v07-08`: guide, `CHANGES.md`, Copilot file 20, Dashboard help, docstrings, script wording and Report wording.
- One explore Report, Model card and Replay script, from the ticket's own small walk (`flagged` in `tests/toolbox/test_explore_flags.py`). Both new choices are pinned `"on"` there.
- The run log sentences of the same file's unpinned searches: something planted, and nothing planted.
- I wrote only to the scratchpad. I did not read the whole cheat sheet or any unchanged docstring.
- "Card" below is the Model card of `cost-ols-searched-1`, in the walk's `library.html`.

## Stops

### Stuck

**1. The Model card's formula and coefficient table**
> "7.791 × [is_rush = True] - 7.877 × [is_gift = True] + 15.99 × [is_rush_is_gift_together = is_rush no, is_gift yes] + 0 × [... is_rush yes, is_gift yes] + 0 × [... is_rush yes, is_gift no]"

- **Expected:** a coefficient for each way the two flags meet, readable as "this combination costs this much more".
- **Confused by:** a gift seems to lower cost by 7.9, then "no rush, gift" adds 16. I had to add terms by hand to find that a gift alone is about +8, a rush alone about +8, and both about 0. Two of the three levels have blank coefficients, because the set repeats the two columns beside it. The general note ("repeats what other terms say") is there, but nothing says a set of flags always does this, or that `is_gift`'s coefficient can't be read alone.
- **Would help:** one line per cell with its total against the first cell, or a sentence saying to add the three terms.

**2. `docs/guide/guided-search.md:149-151`**
> "looks for two or three flags that count only together. For example, a rush order and a gift order may each cost the usual amount, and an order that is both may cost much more."

- **Expected:** a definition of "count only together".
- **Confused by:** if only orders that are both cost more, rush orders cost more on average too, so a rush flag does say something alone.
- `CHANGES.md:95-96` says "say little alone", which is a weaker claim than "only". The card then says "The model leans on is_rush" (importance 3.761) and gives the set 0.8504, which reads as the opposite of "only together".
- The phrase is also in the Dashboard help (`dashboard.py:512-514`), `run_file.py:131-132` and the script, with no definition in any of them. It isn't in `CONTEXT.md`.

**3. `docs/guide/guided-search.md:151-155`**
> "The search takes what each Predictor alone leaves unsaid of the Target, on every Training row, and asks which pairs of flags, and which threes of the first 40 yes/no columns, it follows."
> "A set is offered only where the chance of one as clear, with nothing there, is at most 3% for all of them counted."

- **Expected:** "it looks at the residuals", then a p-value.
- **Confused by:** "leaves unsaid" is a residual, a word I know, and it isn't used. "It follows" has no clear subject. "First 40" doesn't say in what order. "For all of them counted" took three reads to become "after allowing for how many sets were tried".

### Reread

**4. `docs/guide/guided-search.md:151` against `:156`**
> "The flags are the yes/no columns and each number above its median."
> "A number in the set is cut where it says most"

- Is the cut at the median or not? The docstring at `features.py:590` settles it: found at the median, then moved. The guide and the Report never say it moved.

**5. Run log, reason for offering a set (`steps_explore_search_moves.py:257-261`)**
> "The search compared 8 combinations of columns, and where no columns count only together it offers one in at most 3% of datasets."

- The study had two yes/no columns and one number, so I expected 3 pairs. I couldn't work out 8. The docstring says these are sums weighed, for the level and for each slope, so they aren't "combinations of columns".
- The guide says "hundreds or thousands of sets", which made 8 look wrong.
- "none of them" for two columns should be "neither".

**6. Run log, reason for offering the median flags (`steps_explore_search_moves.py:237-238`)**
> "1 number column of the dataset can have a level of its own above its median, which a straight line can't follow."

- I read this as something found in my data. The same sentence appears where nothing was planted. It only means the column has enough rows on both sides.
- It is also the reason given to gradient boosting, which isn't a straight line.

**7. Card and run log, the shown cut (`features.py:563`)**
> "dose_above_median is 1 where dose is above −0.1617, its median on the Training rows"

- The script has `cut=-0.16165000000000002`. A dose of −0.16168 is above the number shown but gets a 0. The Report doesn't say the cut is rounded or where the exact one is. The page explains which side an equal value falls on, so I took the number as exact.

**8. The model curves of `dose` and `dose_above_median` (`model_evaluation.html`)**
> "dose_above_median: 0.05263, Predicted cost: 54.35"

- A yes/no flag is drawn as a sloping line through values it can't take.
- The `dose` curve keeps "each row's other Predictors at their original values", so the flag stays put while dose moves. The step of about 7.2 is therefore missing from the graph where I would look for it. I infer this from the caption and coefficients; I didn't measure the drawn line.
- The curve code isn't part of this diff. The flags make it matter.

**9. `docs/guide/guided-search.md:141`**
> "`on` adds a flag beside each number column"

- Not each one. A column needs 20 Training rows on each side, and a flag that repeats another column isn't made. The zero flags paragraph gives its limits and this one gives none, so a missing flag would look like a fault. The caption (`moves.py:51`) and the Dashboard help have the same gap.

**10. `docs/guide/guided-search.md:144` against `:156`**
> "Where `orders` is missing the flag is 0"
> "a missing value a side of its own"

- There are two rules for a missing value, one paragraph apart, with no sentence saying they differ on purpose.

**11. `eda_helper/run_file.py:130-132`**
> "`median_flags` is the same for a flag that says where a number is above its Training median, and `flags_together` for one category of two or three flags that count only together."

- "The same" as what: `"off"` and `"on"`, or also the 20 zeros in the sentence before?

### A moment

**12. `docs/guide/guided-search.md:10-13`.** "What it is" lists "a flag where a number is zero" and not the two new stages, so I didn't expect them further down.

**13. `docs/guide/guided-search.md:145`.** "the mark of a filled value, tells it apart". From what? I took it to mean from a value that is truly not above the median.

**14. Run log.** "Made from is_rush and is_gift (flags together), so a model can read it." The bracket reads like a stray note, not a kind of Predictor.

**15. Replay script, step 6.** "The run found them, and the cut of each number, on Training rows", above `cuts={}`. With no number in the set, I looked for a cut that isn't there.

**16. `copilot/20-the-guided-search.md:33`.** `median_flags` and `flags_together` are named with their values and no meaning, so I couldn't tell Copilot which one I want.

**17. Card, the flags paragraph.** Three flags' sentences run together in one block under the Predictor list. One line per flag would be quicker to find.

**What read easily**
- "A value equal to the median counts as not above it" is worded alike in the guide, log, card and script.
- The Validation comparison ("3.708 lower on these rows, 0.3184 against 4.027 ... from 3.649 to 3.81, wholly above 0") needed no study.
- `orders_above_median` explains itself.

## Sentences that claim more than their numbers show

1. **Run log:** "is_rush and is_gift say something together about the Target that none of them says alone." This is stated as fact before Validation has scored it. It is a screen on Training rows, with no size given.
2. **Run log:** "where no columns count only together it offers one in at most 3% of datasets." This is a guarantee with no condition. The docstring says the bound needs misses "as likely up as down"; neither the log nor the guide says so.
3. **Guide, line 154:** "A set is offered only where the chance of one as clear, with nothing there, is at most 3% for all of them counted." The same condition is missing.
4. **Run log:** "1 number column of the dataset can have a level of its own above its median, which a straight line can't follow." It sounds like a finding, and nothing was tested.
5. **Guide, lines 146-147:** "in a test where the Target rose in a straight line, a median flag alone caught 74% of what the number itself did." 74% of what measure, on what data, and how many tries? It reads as a general rule.
6. **Script, step 6, and the caption's words for the set:** "a few columns meet, which count only together". A set chosen by a screen is described as a settled fact.

## The three costliest stops

1. **The card's coefficients for a set of flags (stop 1).** The main result of the feature can't be read without adding terms by hand, and a quick reading gives the wrong sign for `is_gift`.
2. **"Count only together" (stop 2).** It is the feature's name for itself, it isn't defined, its example doesn't fit it, and the card's importances seem to contradict it.
3. **How a set is found and what the 3% means (stop 3, with 4 and 5).** "Leaves unsaid", "it follows", "for all of them counted", the median that then moves, and the 8 combinations each needed the source code.

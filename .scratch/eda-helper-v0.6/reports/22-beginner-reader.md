# Beginner reader: 0.6 ticket 22, two fits that stop short

**What I read:** the changed text in `CHANGES.md`, the guide entries `quantile-regression.md` and `bag-of-words.md`, and the changed docstrings. I also read the unchanged Model card and interval sentences that these entries send me to.

**What I did not do:** run a Workflow, so the card sentences are quoted from source, not from a rendered Report. I did not read the regenerated `guide.html`. The diff changes no public docstring, refusal or Copilot text.

All paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-22/`.

## Stops

1. **`docs/guide/quantile-regression.md:35-43`, against `eda_helper/report_explore_cards.py:236-246`. Stuck.**
   - Guide: "when it converges, no other line has a smaller loss" and "The solver can stop early at its iteration limit, or where rounding hides its next step."
   - Card: "A fit converges when more iterations would barely change it". It also says a solver can stop early "where its steps stop improving the fit or start to repeat, or where a number it needs can't be worked out. The model's Statistics guide entry says when."
   - I expected the entry to explain the card's reasons. It gives a different one, rounding, and a different meaning of "converges". I couldn't tell which applied to my model.
   - "Rounding hides its next step" also means nothing to me at this level. I would need only "rounding error left it unable to tell which line is better".

2. **`docs/guide/quantile-regression.md:36-40`. Stuck.** "Where several lines share the smallest loss, it takes the one whose predictions of the rows it read add up to the most. ... Where those sums are equal too, it compares the lines' coefficients in the order of the Model card's table, and takes the line with the larger one at the first that differs."
   - I expected a method's assumptions and got two tie-break rules, in the paragraph that also tells me when not to trust the fit.
   - I couldn't tell whether ties are common, or whether taking the higher line pushes my median up. Nothing says how much it matters.
   - The second rule belongs in Going further.

3. **`docs/guide/quantile-regression.md:37-38`. A reread.** "With one group of 40 rows, say, the median is the upper of the two middle values."
   - "One group" is not explained. I think it means a model with no Predictors, or one level of a category.
   - I was taught that the median of an even count is the average of the two middle values. The entry doesn't say that it differs from that, or why either is allowed.

4. **`docs/guide/quantile-regression.md:75-78`. A reread, twice.** "They need the spread of the misses' middle half. Where those misses are all 0, ... the Toolbox uses the Target's standard deviation instead, and statsmodels gives no standard error."
   - The last clause first read as "so there is no standard error", the opposite of what is meant. "Where statsmodels would give none" is clearer.
   - It sits under Sources, which I would skip. It changes how the interval on a mostly-zero Target is worked out, so I expected it at lines 27-29, where standard errors are described. It also doesn't say whether such an interval is rougher.

5. **`docs/guide/quantile-regression.md:64-66`. A reread.** "Some line with the least loss passes through as many rows as it has coefficients. The solver, a form of the simplex method, goes from one such line to a better one".
   - "Some line" was odd until I saw that it means "at least one of the best lines".
   - "Passes through a row" means that the row's miss is 0, which isn't said.
   - "Simplex method" is only a name to me, but the rest of the sentence carries it.

6. **`CHANGES.md:10-11`. A reread.** "takes the one whose predictions add up to the most, then the one with the larger coefficients."
   - "Then" reads like a second choice made every time, not one made only when the sums tie.
   - "The larger coefficients" is not the guide's rule, which is the first coefficient that differs.
   - A change note could say only "a stated rule settles ties" and point to the guide.

7. **`CHANGES.md:12-16`. A reread.** "A few of those intervals had one shared width because a fit didn't converge. Their width can now differ from row to row."
   - I had to work out that "one shared width" is the plainer interval: the prediction plus or minus one half width.
   - The bullet holds about six separate changes in one paragraph. I had to list them myself to see which touched my Study.

8. **`CHANGES.md:17-19`, against `docs/guide/bag-of-words.md:18-19`. A reread.**
   - The notes say "Text that uses few words". The guide says "when the rows hold only a few different texts".
   - These are different conditions. A form with five fixed long sentences uses many words but few different texts. The guide's version matches the code; the change note's does not.
   - "The first one's size" is also undefined: size of what?

9. **`docs/guide/bag-of-words.md:18-19`. A moment.** "(fewer when there are 20 terms or fewer, or when the rows hold only a few different texts)".
   - The aside splits the main sentence, and the reason is missing. "Since a few texts can only differ in a few ways" would do.
   - Nothing says that a component was left out, so seeing `tfidf_1` to `tfidf_4` would send me looking for the other 16.

10. **`eda_helper/suite_models.py`, `least_loss_line_of` docstring. A moment.** "at a place the last digit sets". I guessed this means rounding in the last decimal place. This is internal, so few users will meet it.

## Sentences that claim more than their numbers show

- `docs/guide/quantile-regression.md:35`: "The Toolbox solves the fit exactly: when it converges, no other line has a smaller loss". This is true only for the rows it read, at most 50,000, and to within rounding. "Exactly" beside a percentile of the Target could be read as an exact answer about the process.
- `docs/guide/quantile-regression.md:39-40`: "So the order of the rows never changes the answer." This has no condition. It can't be promised for a fit that stopped early, which the next sentence describes.
- `CHANGES.md:8`: "The Toolbox now solves it exactly." It doesn't mention that a fit can still stop without converging, which the guide does.
- `CHANGES.md:12-13`: "Their width can now differ from row to row." This implies that the fits that failed now converge. The ticket says the Linux failure was not reproduced and still needs CI's Linux jobs, so this isn't shown yet.

I found no causal claim, and no "significant" without a size.

## The three costliest stops

1. **Stop 1:** the Model card and the guide entry it points to disagree on what "converges" means and why a solver stops.
2. **Stop 2:** two tie-break rules sit in the middle of the paragraph on whether to trust the fit, with no word on whether they matter.
3. **Stop 4:** the changed standard error for mostly-zero Targets is under Sources, in a sentence that first reads as its opposite.

## Small things

- `CHANGES.md:11`, `docs/guide/quantile-regression.md:40` and `docs/guide/bag-of-words.md:19` run well past the line width of the text around them.
- `CHANGES.md` has a 0.6.0 section while `eda_helper/version.txt` says 0.5.0. `CHANGES.md:4` says the version is the one that file names. That may be expected during the build, and the version is the user's to raise.

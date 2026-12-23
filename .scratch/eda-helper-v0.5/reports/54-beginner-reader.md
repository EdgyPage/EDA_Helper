# Beginner reader, ticket 54: kNN refused by the shuffle test

**Read:**
- The user-facing text in the diff: `target_gate.py`, `search.py`, `steps_explore_models.py`, `report_explore_cards.py` and `CHANGES.md`.
- The guide entries `k-nearest-neighbours`, `relative-contrast` and `target-gate`.
- `CONTEXT.md`, for "Unit".

**Rendered on the tests' synthetic studies:** the refusal and the Model card for a number Target, a yes/no Target and a Target only a linear fit predicts. Also a searched kNN card and a card with class balancing.

**Not read or rendered:** the full cheat sheet, a whole Workflow notebook, a full Report page, a refusal on a sample of rows, and the "smaller is better" AUC sentence (source only).

No repo file was edited. The renders left two temporary folders in the session scratchpad, `tmpp_zduas8` and `tmpzkoijql0`.

Paths are relative to the worktree `v05-54`. Rendered values are in the quotes.

## Stops

**1. `eda_helper/target_gate.py:241-245`, with the evidence at 133-138 and 163-180 (the refusal). Stuck.**
> "To see what gains chance alone can give, it was measured again on 99 shuffles of the Training Target that swap whole Units and 99 shuffles inside each Unit, from seed 41. Of 99 that swapped whole Units (a Unit is, for example, one customer's rows), to see whether the relation shows between Units, 77 did at least as well as the real rows (p = 0.780, which counts the real rows as one more shuffle)."
- I expected one or two sentences: kNN did worse than guessing, so it was left out. I got about 12 sentences.
- The plainest fact is that kNN missed by more than the baseline (0.6971 against 0.6551). It is never said in words. I had to work it out from "here −0.042".
- "The gain is ... −0.042" stopped me, because a gain below 0 is a loss. A clause such as "below 0, so it did worse than the baseline" would fix it.
- The same paragraph appears under the leaderboard and again on the Model card.

**2. `eda_helper/target_gate.py:241-242`, beside the card's `eda_helper/report_explore_cards.py:141` (which columns were checked). Stuck, then a guess.**
> "a row's nearest Training rows did not show clear predictive evidence on these rows"
> "This model reads its 24 columns as is."
- Nearest on what? The refusal doesn't say which Predictor list, or whether it used columns or principal components.
- The code checks the list the search chose for kNN (`steps_explore_models.py:_neighbour_check_of`), but the card describes the plain fit, which reads every column. If the search chose a shorter or reduced list, the card's columns and the refusal's scores belong to different spaces, and nothing says so.

**3. `eda_helper/report_explore_cards.py:164-165`, a few lines above the refusal. Reread.**
> "These numbers only describe the rows this model keeps (its Training rows), and neither rules the model out."
> "The search refused k-nearest neighbours for value"
- On a refused model's card I read "neither rules the model out" as "this model is still in", then met the refusal.
- "Neither" means the intrinsic dimension and the contrast. I had to go back to find that.
- The refusal is the most important thing on this card, but it comes near the end, after the settings.

**4. `eda_helper/target_gate.py:198-201` (the chance-pass sentence, in a refusal). Reread.**
> "Up to about 1 Target in 10 with no relation to its Predictors also passes, by chance, and more often where a Unit's rows follow each other in time."
- "Also passes" has nothing to refer to, since this model did not pass. For a moment I thought it meant a 1 in 10 chance that the refusal is wrong.
- This is the error rate for keeping a model. For a refusal I want to know how often a useful kNN is refused. The only answer is "This check can miss a weak relation."
- "1 Target in 10" beside "p is at most 0.05" also made me stop. The reason (two tries at 0.05) is only in the guide's Target gate entry.

**5. `eda_helper/target_gate.py:244-245` (what to do). Stuck.**
> "To rank the model anyway, name knn under suite.pin in the Run file."
- I didn't know what to type. `pin` holds a dict for each model, and the docstring's example is `{"logit": {"predictors": "pruned"}}`. From reading the validator, I think `{"knn": {}}` works. An example in the sentence would settle it.
- It doesn't say what I give up. `run_file.py:84-85` says a pinned model skips the search and uses the plain fit's choices.
- The guide's Target gate entry says to set `rounds` to `off` "to leave the check out". The ticket says that doesn't turn off kNN's check. I would try it, and it wouldn't work.

**6. No guide entry explains the refusal. `docs/guide/k-nearest-neighbours.md:24-32`. Stuck.**
> "The Model card says which it read, with the intrinsic dimension and the relative contrast. Neither number rules the model out."
- I went here to learn why kNN was refused. The entry never mentions a check or a refusal.
- The refused card's links are k-nearest-neighbours, principal-component-analysis, intrinsic-dimension and relative-contrast. The Target gate and shuffle test entries, which do explain it, aren't linked.
- The Target gate entry doesn't say kNN has a check of its own.
- The ticket already records this entry as left for the maintainer.

**7. `eda_helper/report_explore_models.py:225-226` (the section's opening). Reread.**
> "The comparison leaves out fits with missing predicted chances."
- By the source, this sentence shows for a refused kNN too. It is the wrong reason, and a number Target has no predicted chances at all.
- Also already recorded in the ticket, but a reader meets it before the true reason.

**8. `eda_helper/target_gate.py:134` against the leaderboard and `eda_helper/search.py:243` (names for one measure). Reread.**
> "The median absolute error on Validation"
> "lowers the Validation loss (the median miss)"
- I had to work out that "median absolute error" and "median miss" are the same thing.
- For a yes/no Target the refusal uses the Brier score, while the leaderboard ranks by AUC. 0.5029 looks like an AUC of chance. The refusal doesn't say why it uses another measure.

**9. `eda_helper/search.py:244` (loss for a yes/no Target). Reread, source only.**
> "negative of AUC"
- The sentence would read "lowers the Validation loss (the negative of AUC) by 0.04, from −0.71 to −0.75". I would have to turn that round to see that AUC rose from 0.71 to 0.75.

**10. `eda_helper/steps_explore_models.py:1865-1866`. Reread.**
> "The search turned the rote features off for this model, so its list of every Predictor leaves them out."
- "Every Predictor leaves them out" contradicts itself on first reading.
- "Rote features" has no gloss here. `CONTEXT.md` defines it, but the card doesn't name one, such as `site_frequency`.

**11. `eda_helper/report_explore_cards.py:157-161` (relative contrast). A moment.**
> "For one row, it is how much farther away the farthest row is than the nearest, as a multiple of the nearest distance: at 1, the farthest row is twice as far as the nearest."
- The "at 1" example made this clear.
- "Near 0, every row is about equally far away. No value is good or bad by itself." The first sentence sounds like bad news for a nearest-row model, and the second says it isn't. I was left not knowing what to do with the number.
- On the class-balancing card the value was 1,633, and nothing helps me read one that large.

**12. `eda_helper/report_explore_cards.py`, the intrinsic dimension on the searched card. A moment.**
> "This model reads its 3 columns as is. ... The intrinsic dimension is 3.204: about how many separate directions the rows spread in."
- More directions than columns looks like a mistake. The card doesn't say the number is an estimate. `CHANGES.md` now does ("explore estimates").
- This wording isn't new in this ticket, but it sits in the edited paragraph.

**13. `CHANGES.md:89-94` (kNN reads fewer columns). Reread.**
> "The search then also offers kNN about that many principal components in place of the columns, or fewer where fewer hold 90% of the variance."
- "Fewer where fewer hold" took two readings.
- "its pick can differ": I couldn't tell whether "pick" means kNN's list, its settings or its place on the leaderboard.

**14. `CHANGES.md:95-98` (kNN is left out). A moment.**
> "predict Validation better than they do on 99 shuffles of the Training Target"
- I read this as better than all 99. The rule is p at most 0.05, so up to 4 shuffles may do as well.
- With a Unit key there are two sets of 99, and either can keep the model. The note doesn't say so.

**What worked:**
- The baseline, Unit and Brier score are each explained where they appear.
- "which counts the real rows as one more shuffle" explains why 77 of 99 gives 0.780.
- On the searched card, the model's own result comes first, with both losses.
- The class-balancing words appear only on the card where it ran.

## Sentences that claim more than their numbers show

- `CHANGES.md:95`: "**kNN is left out where its nearest rows show nothing.**" The check shows no clear evidence, not nothing. The refusal itself is more careful: "did not show clear predictive evidence" and "can miss a weak relation".
- `eda_helper/search.py:269-270`: "the relief list was shown better than the full list (every Predictor)". This rests on one interval, on the Validation rows also used to pick that list as the one with the smallest loss. The size and interval follow at once, so this is mild. "On these Validation rows" would cover it.
- `CHANGES.md:93`: "kNN's scores can move a little from 0.4's on any data". "A little" has no size.

I found no cause claimed, and no "significant" without a size, in the changed text.

## The three stops that cost the most

1. **The refusal's length and its unexplained negative gain (stop 1).** Say first, in words, that kNN predicted worse than the baseline, or no better than on shuffled Targets. Then give the evidence.
2. **No way to find out more or act on it (stops 5 and 6).** The kNN guide entry doesn't mention the refusal, the card doesn't link the entries that explain it, and the `suite.pin` advice has no example to copy.
3. **Which columns the check read (stop 2).** The card can describe one set of columns while the refusal's scores come from another, and neither says so.

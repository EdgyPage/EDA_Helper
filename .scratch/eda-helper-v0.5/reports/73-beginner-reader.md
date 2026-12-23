# Beginner reader, ticket 73, second pass: the Predictor lists where a user meets them

**What I read**
- The user-facing text in the diff from `f6d15b1`, uncommitted edits included: `CHANGES.md`, Copilot files 08, 16 and 20, "Guided search", the PCA entry, the Dashboard's pin help, the Run file docstring, the Run plan's caption, and the Report's captions and notes.
- The related guide entries: "Markov blanket", "ReliefF", "Mutual information" and "The search budget".
- The Report of the example Study's searched explore run, which I ran on this code in the scratchpad. It finished and wrote its Report. I also read the same Report section for one small test study.
- The ticket adds no public function, so I did not walk the cheat sheet or a notebook.

**What I read only in the code:** the pin warnings, the `blanket` refusals, the "every model is pinned" Run plan text, the "too wide" kNN message and the "no table" sentence.

Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-73/`. The Report is `<scratchpad>/v05/t73/reader-73b/study/run-explore-searched-1/report-d3s51010/`.

## What now works, against the first reader's stops
- kNN's reason no longer says its table is missing.
- The Run plan counts kNN and only the models I asked for, and it says "at most".
- `full` being 8 for one model and 35 for another is now explained by the "rote features" column.
- I could see that `relief` and `stability` score alike because one adds `items_quantile_bins`, a binned copy of `items`.
- `reduced` shows 3 components.
- A model that kept `full` says why.

## Stops

**1. `model_selection.html`, order_value, predictors table and its caption. Stuck.** (`eda_helper/report_explore_leaderboards.py:51-55`)
> `ols | full (frozen) | 60.29 | ... | 8 | left out | mutual_information`
> "...and a list that held nothing else is every other Predictor."

- I read the row as "mutual information kept all 8 Predictors". The opened list shows the opposite. It kept 9 rote features and none of those 8. With rote features off, its list was empty, and the search used everything instead.
- "Held nothing else is every other Predictor" took three readings, and I only understood it after comparing with gradient_boosting's list.
- I expected an emptied list to be reported as "nothing left for ols", as "relief kept no Predictors." is elsewhere. "Guided search" doesn't mention this rule at all. It says "A list that keeps nothing isn't tried" (line 72), which seems to contradict it.
- kNN's table repeats it.

**2. The same caption's length. A long reread.** (`report_explore_leaderboards.py:88-93, 155-160`)
> "The lists are full: every Predictor; pruned: those your pruning Decisions keep; elastic_net: ... relief: those ReliefF keeps; and stability: those stability selection keeps."

- It is now about ten sentences in one block above the table, repeated for each Target. The rote features part appears again above kNN's table.
- "relief: those ReliefF keeps" tells me nothing if I don't know ReliefF. The guide's bullets do explain it.
- `grid` ("one-Predictor tests") and `mutual_information` ("when read alone") still sound the same here. The guide's "by a curve as well as a straight line" separates them.

**3. The reason under each table. A reread each time.** (`eda_helper/search.py:267-278`)
> "For ols, the relief list has the smallest loss but was not shown better: its paired Validation interval is from −1.991 to 6.074, not wholly above 0. So the predictors stage kept the full list (every Predictor). The relief list lowers the Validation loss (the median miss) by 0.5738, from 60.29 to 59.71."

- The interval comes before I am told what it measures. "Its" sounds like the relief list's own interval, which the table gives as 53.62 to 62.8. I looked for −1.991 there.
- The number it belongs to, 0.5738, is two sentences later and not linked to it. "Lowers the loss by 0.5738 (paired interval −1.991 to 6.074)" would have been read once.

**4. Late, the same sentence for gradient_boosting. A reread.** (`search.py:284`)
> "its paired Validation interval is from above 0 but below 0.001 to 0.08341, wholly above 0"

- The sign is now clear, but "from above 0 but below 0.001 to 0.08341" reads as three numbers. The deciding end is still not a number.

**5. "Markov blanket" against "Guided search". A lookup, unresolved from the text.** (`docs/guide/markov-blanket.md:18`; `docs/guide/guided-search.md:69`)
> "Predictor search can try the blanket as a Predictor list."
> "No stage tries it: only a pinned model reads it."

- "Guided search" sends me to that entry, and it says the opposite. The ticket didn't change the first sentence.

**6. Run plan, the Search plan's caption (`data_quality.html`). A reread, then a guess.** (`eda_helper/run_plan.py:1272-1294`)
> "the plan reads it as 12 fits instead ... In all, the plan makes at most 95 model fits."

- I expected a budget of 12 fits to mean about 12 fits. The reason (the stages' fits are fixed and the budget doesn't stop them) is only in "The search budget".
- That entry says "The fits of the stages are fixed" (lines 21-22), while the plan now says the run makes fewer where lists come out alike.
- "whose options two stand-in models try for each Target" covers every stage row, then kNN's row is "one fit each". I had to exclude it myself.
- The caption is about 17 sentences. The one I'd act on, that a pinned model is counted as searched, comes near the end.

**7. "Rote features" and `order_date_day_of_week`. A reread.** (`report_explore_leaderboards.py:52-53`)
> "(they are Predictors made from a column, such as a category's frequency)"

- With rote features "left out", ols still reads `order_date_day_of_week`, which is plainly made from `order_date`. `order_date_month` is left out. Nothing says why one counts and the other doesn't.

**8. The opened lists of Predictors. A moment.** (`report_explore_leaderboards.py:234-246`)
> "gradient_boosting, full: site, channel, ... items_quantile_bins and more"

- `full` (35), `pruned` (25) and `elastic_net` (30) all stop at 20 names, so I can't see what the shorter ones dropped without opening the CSV. Naming what each list leaves out would be shorter and is the question I had.

**9. "gradient_boosting, the lists relief and stability score the same but hold different Predictors." A moment.** (`report_explore_leaderboards.py:223`)

- It is true, and it stopped me thinking it was a bug. It doesn't say what to make of it, for example that the extra Predictor added nothing to this model's score.

**10. "...so the score on Confirmation is the check." A moment.** (`report_explore_leaderboards.py:258-260`)

- There is still no link to that score.

**11. Stability selection's note. A moment.** (`eda_helper/steps_explore_models.py:2313-2317`)
> "...before they converged: 115. ... so what it kept, or that it kept nothing, is less certain."

- With no total, I can't tell if 115 is most of the fits or a few. "Or that it kept nothing" appears even where it kept a Predictor.

**12. The Data packet's caption for the stages table. A reread.** (`steps_explore_models.py:2104, 2114`)
> "predictor_count is how many Predictors a list has that model read"
> "Lists that have a model read the same Predictors are fitted once"

- I first read "a list has" as a complete phrase. "How many Predictors the model reads from the list" is plainer, and the Report's own caption already says it that way.

**13. The pin warning for `reduced` (code only). A reread.** (`steps_explore_models.py:2441`)
> "Its design has 9 columns here, and one of 15 columns or fewer is read as it is."

- "Design" isn't explained, and "one of 15 columns" first reads as "one out of 15". It doesn't say plainly that there is nothing to reduce.

**14. `docs/guide/guided-search.md:71, 91-93`. A moment each.**
> "The last four of the lists above are screens."
> "read through a few principal components in place of the columns, whose number the Report shows"

- `blanket` now sits between the bullets and "the last four", so I counted back.
- "Whose number" could be the columns or the components.

**15. `copilot/20-the-guided-search.md:41-43`. A moment.**
> `"stability"`, `"blanket"`, the Run plan's Markov blanket, which only a pin reads, and for `knn` alone `"reduced"`

- An explanation in the middle of a list of allowed values makes it look like another value. The Dashboard's help handles this better, with a sentence of its own.

## Sentences that claim more than their numbers show

- **Report, late:** "For gradient_boosting, the grid list was shown better than the full list (every Predictor)". The interval starts between 0 and 0.001, for the best of 3 lists. The best-of-several caution is a separate paragraph, and it doesn't say that the interval ignores how many lists were tried.
- **Report, order_value:** the row that gives `full` the other name `mutual_information`. For ols it suggests that mutual information endorsed those 8 Predictors. It kept none of them.
- **Report:** "The relief list lowers the Validation loss (the median miss) by 0.5738", straight after "was not shown better". It states a gain as fact where the interval runs from −1.991 to 6.074. "Lowered it on these rows" would match.
- **Guide, "Markov blanket":** "Predictor search can try the blanket as a Predictor list." No stage does.
- **Guide, "The search budget":** "The fits of the stages are fixed." The Run plan now gives them as a maximum.

`CHANGES.md` reads fairly to me. The `suite.only` line says clearly what the change costs.

## The three costliest stops

1. **Stop 1:** a list emptied by leaving out the rote features is shown as the same as `full`, so `mutual_information` looks as if it kept everything when it kept none of those Predictors.
2. **Stop 3:** the reason for each choice gives the interval before saying what it is an interval for. It appears under every table where another list scored lower than `full`, and on the Model cards.
3. **Stop 2:** the predictors table's ten-sentence caption, whose list meanings are partly circular.

# Beginner reader: ticket 13, a search for each category

**What I read.**
- The ticket's diff: `CHANGES.md`, `CONTEXT.md`, the guided-search guide entry, the Run file docs, the Dashboard field, the Run plan caption and refusals, run log reasons, card text and Replay script text.
- The Report, log, table, card and Replay script of one explore run. I made it in my scratchpad from the tests' synthetic orders (3,000 rows), with `routing="site"`, a small site `depot` and 60 rows with no site. Nothing in the repo changed.

**What I didn't see.**
- I did not read every public docstring or the cheat sheet, only what this ticket changes.
- The run had `ols` alone, plus the elastic net it proposed, and its packet had no `run-plan-category-searches` table. I read that caption in the source only.
- I read the refusals in the source and did not trigger them.

Paths are relative to the worktree `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v07-13`.

## Stops

### Stuck

**1. The all-rows model "serves" rows it can't predict.** `eda_helper/steps_explore_run_log_search.py:198`, in the log:
> "The rows where site is missing have no category to be searched with. So it has no search, and the all-rows model serves these rows."

- I expected a prediction for those rows. The same log row says `rows: training 0, validation 0, confirmation 0`, though 60 raw rows have no site.
- I ran the shipped `predict/model-23-predict.py` on four new rows. The row with no site got "no prediction, since site is missing". A site not seen in Training got "no prediction, since the model has no way to read site 'newsite'". A row from `depot` got a prediction.
- So "serves" is false here for missing categories, and it looks false for `unseen` ones too.
- Because naming the column makes the all-rows model read it, rows with no site drop out of the main model as well. No text I read warns of that.

**2. The comparison table is not in the Report, and neither is its caution.** `eda_helper/steps_explore_models.py:475-479`
- I named `site` to learn whether separate models do better. Model selection, Model evaluation and the overview never show `table:category-searches-order_value`. The only mention is in log rows on `how_this_run_decided.html`.
- The CSV gives `loss 7.903, all_rows_loss 8.084` with no interval. I read that as "the site's own model wins".
- The caution "its loss can look better than it is" is in the table's caption. I found that caption on no Report page and not in the packet, only in the run's `checkpoints/models.json`.

**3. The log's pointer to that table is wrong.** `eda_helper/steps_explore_run_log_search.py:340-342`
> "Each category of site with a search has a model of its own beside it, in table:category-searches, and no run chooses between the two yet."

- The id is `table:category-searches-order_value`. Searching for the quoted id finds no table.
- "Beside it" and "between the two" took a reread: between which two, when there may be many categories?

### Reread

**4. "Fewer than 400" with no count, beside a different count.** `eda_helper/steps_explore_run_log_search.py:71`
> "Fewer than 400 Training rows where site is north hold the Target, the fewest a search needs."

- I wanted to know how short north was. The row's `rows` says training 390. I counted 397 rows that hold the Target.
- The 390 is the rows the all-rows model reads, which is a different count from the one the limit uses. The sentence gives neither number.
- The wording is also hard: "where site is north hold the Target" reads as one tangled clause.

**5. The guide's bullet for a column name does ten jobs.** `docs/guide/guided-search.md:43-52`
- It covers what runs, what is learned, limits, outputs, what isn't chosen, cost, and time-to-event Targets, in one paragraph.
- "one such Validation row" and "40 Training rows and one Validation row of the rarer outcome" each took two reads.
- "powers" (line 45) was a guess: I took it as power transforms.
- "The Run plan's table" (line 51) has no name.

**6. The Run plan's cost covers only Grouping columns.** `eda_helper/dashboard.py:534`, and guide lines 51-52
> "The Run plan says what the searches cost for each Grouping column."

- `suite.routing` accepts any category column. If mine isn't in `columns.grouping_columns`, the plan gives no cost for it. No text says to add it there first.

**7. Two names for one model.** The guide, `CHANGES.md` and the overview say "the model of every row". The card, log and `CONTEXT.md` say "all-rows model". The Run plan caption says "the model of all rows". I checked `CONTEXT.md:688` to be sure they were the same, which counts as a glossary stop.

**8. "Branch" and `branch-2` with no key.** The names `order_value-branch-2-elastic_net-full` and `models/order_value/branch-2` don't say which site. I had to find "where site is Łódź" elsewhere. This was my second glossary stop (`CONTEXT.md:754`).

**9. Why is a category's fit called "every one offered"?** `how_this_run_decided.html`, a `model_fitted` row:
> "on 10 Predictors, every one offered."

- The named column was withheld from this search, and the sentence doesn't say so. The card's title, "on every Predictor offered, where site is Łódź", has the same gap.

**10. "Use the model of every row" with no name.** `eda_helper/predict_script.py:177`, shown on the overview:
> "a script that predicts for one category alone can't be written yet. Use the model of every row"

- Three all-rows models have predict scripts. I had to work out that it meant model 23.

**11. The Run plan caption is one very long paragraph.** `eda_helper/run_plan.py:2315-2335`
- Column definitions, limits, cost rules and budget rules run together. I had to hunt for `times_one_search`.

**12. "one with no categories" as a refusal.** `CHANGES.md:95`
- I guessed it meant an empty column. The refusal itself (`run_plan.py:576`, "a column of type {kind}, which has no categories") made it clear: it means a column of numbers or dates.

### A moment

- **13.** `eda_helper/steps_explore_run_log_search.py:243`, "Nothing in the data was asked whether to." I think it means the split was my choice and wasn't tested.
- **14.** `eda_helper/search.py:347`, "negative of AUC, so a lower loss is a higher AUC". From this, a yes/no Target's table should show losses such as -0.81. I'd have to stop and turn them round.
- **15.** `eda_helper/run_log/actions.py:528`, "not there where it is off". I had to parse that a blank means `"off"`.
- **16.** `eda_helper/replay_script.py:190`, "numbers the search each row is of". The grammar is awkward. The rest of that step explained itself well.
- **17.** Lineage in `library.html` now has two near-identical entries for each made column, one starting "For the search where site is Łódź:". The first doesn't say it belongs to the search of every row.

## Sentences that claim more than their numbers show

- "So it has no search, and **the all-rows model serves these rows**." False in my run for rows with no site (stop 1).
- "the model of every row **serves every row**" (guide, lines 50-51), "**that model serves every row**" (log) and "the all-rows model **serves every row**" (table caption). Same problem.
- "The model of all rows **serves any other**." (Run plan caption, `run_plan.py:2322`). Same problem.
- "says that the model of every row **serves it**" (`CHANGES.md:86`) and "the all-rows model **serves it**" (`CONTEXT.md:758`). Same problem.
- "**Each category's best model** has a number" (`CHANGES.md:87`). It is the one that ranks first on the same Validation rows that chose it. The guide's "leading model" is fairer.
- `loss 7.903` against `all_rows_loss 8.084`, with no interval, no words on whether the gap is real, and the caution left out of the Report. This is a table, not a sentence, but it reads as a win.

I found no causal claim and no "significant" without a size in the changed text.

## What read well

- The card's paragraph "It is the model of one category's own search..." was clear at once.
- So was the `"auto"` wording, "acts as "off" for now".
- The refusals name the column, say why, and say what to do instead.

## The three costliest stops

1. **Stop 1:** the all-rows model "serves" rows it gives no prediction for, and naming the column drops rows with no category from the main model without a warning.
2. **Stop 2:** the comparison I asked for is missing from the Report, and its caution appears nowhere I'd see it.
3. **Stop 3:** the log's only pointer to that comparison names a table id that doesn't exist.

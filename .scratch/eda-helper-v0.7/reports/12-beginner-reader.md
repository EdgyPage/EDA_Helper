# Beginner reader: 0.7 ticket 12

**What I read:** the changed text in `CHANGES.md`, `docs/guide/search-budget.md` (with its whole entry), `run_plan.py`, `segments.py`, `cache.py` and `steps_explore_model_rows.py`. The diff has no Copilot text. I printed the real Run plan on the tests' small synthetic Studies, in a temporary folder.

**What I did not do:** I did not run a whole Workflow or read a finished Report, the cheat sheet, or the unchanged docstrings. I read the table as data, not as a rendered page.

All paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v07-12/`.

## Stops in what a user sees

**1. Stuck: why a small dataset costs almost n searches**
- `eda_helper/run_plan.py:2251-2254`: "Each stage of a search reads at most 50,000 Training rows, so on a large dataset one category's search can take as long as the search on all rows, and n categories can add up to n times that search."
- I took this to mean the splits are cheap on a small dataset, since each category has fewer rows. The numbers say otherwise.
- For 3 sites with the default models, the most the table could show is 4 searches' worth. I got these `times_one_search` values:

| Rows per site | `times_one_search` |
|---|---|
| 100 | 3.99 |
| 300 | 3.96 |
| 1,200 | 3.87 |
| 12,000 | 3.36 |
| 120,000 | 3.41 |

- The smallest dataset is the nearest to the full cost, and the 50,000-row limit can't be the reason there. The caption gives no other reason.
- With `suite.only` set to `["ols"]`, the values ran from 2.06 to 2.92, so the models chosen matter too. The caption doesn't say that.
- `docs/guide/search-budget.md:52-54` has the same gap.

**2. Stuck: 20 minutes each, or 140 minutes?**
- `eda_helper/run_plan.py:2254-2255`: "Each search would have the whole budget, 20 minutes."
- With a finished run planted, the site row said 4 searches and `expected_minutes` 139.668569. I expected 4 x 20 = 80.
- I had to go back to the Search plan's caption, which expects 37 minutes for one search "against the 20 minutes asked for", and to the guide's "It never stops or skips work".
- The new caption never says that the budget is not a time limit, or that `expected_minutes` can pass it.

**3. Reread: which category is missing?**
- `eda_helper/run_plan.py:2248-2249`: "categories counts those with Training rows that hold the Target"
- The groups table lists four sites (north, south, east, new), and this table says `categories` 3. The sentence explains it once decoded, but nothing names the site left out or says that one was.
- The groups table also marks "new" `meets_floors` True, so I expected it to be searched.

**4. Reread: "n times" or "n + 1 times"?**
- `eda_helper/run_plan.py:2253-2254`: "n categories can add up to n times that search"
- `searches` and `times_one_search` both include the search on all rows, so the column can go up to n + 1. My 3 categories showed 3.99.
- I first read 3.99 as breaking the stated limit. "Add" means on top of the first search, which is easy to miss.
- The guide's "12 categories can add up to 12 times that search" (lines 53-54) reads the same way, where the table could show nearly 13.

**5. Reread: why am I being told this?**
- `eda_helper/run_plan.py:2246`: "No run makes these searches yet: this one searches all the rows together."
- I looked for a setting to turn the searches on, or a Decision to make. There is none. The guide says "this is only a cost to know", but the caption doesn't.
- The Proposal's evidence is worse: "table:run-plan-category-searches says what a search for each category of a Grouping column would cost." It never says that the run won't make them. Someone accepting the Run plan from the evidence alone could think they are agreeing to 140 minutes.

**6. Reread: will small categories get a search?**
- The groups table's caption says a group below the floors "uses the overall model". This table counts every category with at least one Training row, however small, and doesn't say so.
- I couldn't tell whether a site with 3 rows adds a search.

**7. A moment: `times_one_search`**
- I read the name first as "the time of one search". The caption's "the work of them all ... against the one search on all rows" needs a second read. An example would settle it, such as "3.8 means 3.8 times the work of the one search".

**8. A moment: "the stated costs"**
- `eda_helper/run_plan.py:2250`: "as the stated costs count it". The caption doesn't define it. The guide does, at line 44, but this caption doesn't point to the guide, and the Search plan's does.

**9. A moment: false precision**
- The caption calls `expected_minutes` "a rough figure", and the data holds 139.668569. The guide says the plan gives times to the nearest minute or hour (line 42). I did not check whether a page rounds it.

**10. A moment: "search each of its categories apart as well"**
- `docs/guide/search-budget.md:49-50`. "Apart as well" took a second read: it means separately, in addition to the search on all rows.

**11. A moment: the change note**
- `CHANGES.md`: "their work against the one search on all rows". "Work" has no unit here. "How many times the work of" would be clearer.

## Stops in docstrings

No Workflow calls these yet, so an analyst won't meet them.

**12. Stuck: `comparison_rows_of`**
- `eda_helper/steps_explore_model_rows.py`: "any other row no model reads is "incomplete"."
- The class above it says `excluded` holds every row that not every model can predict. The code agrees, since it uses `unread.any`. "No model reads" says the opposite: a row that one model of three can't read is also "incomplete".

**13. Reread: `ComparisonRows`**
- "The rows of one part that models trained on different rows are compared on". The two uses of "rows" and the trailing "on" made me start again.

**14. A moment: `RowsByLevel`**
- "Level" here means a distinct value of the column. The user-facing text calls the same thing a "category" or a "group".

**No stop:** the new refusal, "{column} isn't a column of numbers, so it has no range to keep.", and `RowIndex`'s docstring were clear.

## Sentences that claim more than their numbers show

- `run_plan.py:2251-2254`: "so on a large dataset one category's search can take as long as the search on all rows". It gives the row limit as the cause and large data as the condition. The plan's own numbers show nearly the full cost at 100 rows per site.
- `docs/guide/search-budget.md:52-53`: "On a large dataset, one category's search can therefore take as long as the search on all rows". "Therefore" makes the same claim.

I found no "significant" without a size. "Rough figure" and "No run makes these searches yet" are fair.

## The three costliest stops

1. **Stop 1:** the caption's reason for the cost doesn't match the table on small data.
2. **Stop 2:** a 20-minute budget for each search beside 140 expected minutes for four, with no word that the budget isn't a limit.
3. **Stop 5:** the Proposal's evidence doesn't say that this run won't make these searches.

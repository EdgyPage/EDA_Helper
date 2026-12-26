# Beginner reader: build ticket 31, the Search plan's budget

**What I read:** the diff against `d40f2945` in `.claude/worktrees/v06-31`: `CHANGES.md`, `docs/guide/search-budget.md`, the Search plan caption in `eda_helper/run_plan.py`, and the changed docstrings. I also read `CONTEXT.md` and the Copilot text on the budget.

**How I saw the captions:** I printed them with the `search_plan_at` helper in `tests/toolbox/test_run_plan.py`. The cases were a first run, far more, far less, OLS only, and pinned. The measured speeds were made up. I did not run a whole Workflow or read a full Report. I edited nothing.

## Stops

**1. Every Target's time is set against one Target's minutes. Stuck.**
- `eda_helper/run_plan.py:1551` and `:1578`: "The search's budget is 20 minutes. The search reads it as 60 fits for each Target ... the work planned here, over every Target, should take about 105 minutes (1.8 hours). That is far more than the minutes asked for".
- I expected both times to cover the same thing. Each Target has the whole budget, so three Targets that each use their 20 minutes come to 60, and the plan calls that "far more".
- I couldn't tell whether 20 minutes is for one Target or the run. The guide has the same gap: line 35 says "two Targets can take twice as long as one", and line 40 says "over every Target, beside the minutes you asked for".
- The run's "past its budget" warning is timed for each Target's search (`steps_explore_search_candidates.py`, `_searched_with_budget`). So the plan can say "far more" and the run then never warn.
- Would help: say "20 minutes for each Target, so 40 for your 2", and compare with that.

**2. The advice can name a setting that barely helps. Stuck.**
- `eda_helper/run_plan.py:1592`: "A smaller suite.budget wouldn't shorten it, since halving already tries only each model's default: name fewer models in suite.only."
- In my OLS case (1 Target, 200,000 Training rows) the plan expected 46,697 minutes. The table gave `models` a relative cost of 0.005 and `predictors` 0.92.
- OLS was also the only model, so there were none to remove. Following the advice saves about half a percent at most.
- `:1595` has a milder form: "Give a smaller suite.budget to try fewer settings" doesn't say how much of the time is the stages' fixed part.
- Would help: where the stages hold most of the cost, say so and name a setting that changes them.

**3. 60 fits for each of 2 Targets, but 64 in all. Stuck.**
- `eda_helper/run_plan.py:1552` and `:1560`: "60 fits for each Target" then "In all, the plan makes 64 model fits."
- I expected about 120. The table gave 8 + 28 stage fits, so 18 a Target. That leaves 42 a Target, but `models` shows only 14 each.
- I guessed that the settings drawn cost about three default fits each, from "Settings that make a fit cost more than the model's default count as more than one fit". Nothing says that this is why the total is lower, and running out of settings would look the same.
- "Fit" means a unit of budget in one sentence and a real model fit in the other.
- Would help: one sentence joining the two numbers.

**4. The glossary still gives the old rule. Stuck until I trusted the guide over it.**
- `CONTEXT.md:666-668`, **Budget**: "The run compares its earlier work's measured time with its stated cost to convert the minutes to an allowance of operations."
- I looked up "Budget" and found the opposite of the new caption and guide. This ticket made it untrue.

**5. "It" lost its noun. A reread.**
- `_rounds_text` in `eda_helper/run_plan.py`, above 25,000 Training rows: "...and cheaper ones as less. It fits a candidate again at each round it reaches."
- "It" used to follow a sentence about halving. The new sentence on settings now comes between them. "Halving fits a candidate again..." would fix it.

**6. "name one that has in suite.add". A reread, twice.**
- `eda_helper/run_plan.py:1600`: "none of the models searched has a setting to vary: name one that has in suite.add."
- `docs/guide/search-budget.md:46-47`: "so name one that has in `suite.add`".
- I read "has in suite.add" as one phrase. It also doesn't say which models have settings. Would help: "add a model that has settings, such as gradient boosting, to `suite.add`".

**7. The pinned caption describes a search that isn't there. A reread.**
- `eda_helper/run_plan.py:1588`: "since every model is pinned: it is the work of the lists that suite.pin names."
- The same caption still says "60 fits for each Target" and "Halving tries as many settings of the models as the budget leaves", then "the plan makes 0 model fits". I had to work out that those sentences don't apply.
- "It" in "it is the work of the lists" took a second look.

**8. The caption is one long paragraph. A reread.**
- `eda_helper/run_plan.py:1551-1571`. The new time and advice sentences are near the top, which is good. About fifteen more sentences follow with no break.
- "as the stated costs count them", "halving" and "stand-in" are used before they are explained. This was mostly so before the ticket, which adds up to six sentences.

**9. Two budget facts, two places. A moment.**
- `docs/guide/search-budget.md:25-27`: "K-nearest neighbours compares the Predictor lists itself, and those few fits are not taken off the budget."
- I didn't know why this mattered to me. It interrupts the explanation of how settings are counted.

**10. "a larger budget" as the cure for a late search. A moment.**
- `copilot/16-a-model-warning.md:45` (not changed here): "`past its budget`: a larger `suite.budget`".
- The guide now says plainly that more minutes means more fits, so a larger budget also makes the search longer. The two read as contradictory.

**Docstrings:** `allowance_of`, `candidates_bought` and `search_plan_artifact` read clearly. `search_candidates_of` took a reread for "A mixed search reserves the other models' turns at the original prices", but that is an internal comment that I would not normally see.

## Sentences that claim more than their numbers show

- `CHANGES.md:140`: "The Search plan counts the fits the search will make." and `:144`: "Now it counts as the search does." The guide says "The search's own fits can still differ a little". The ticket also lists class balancing, a refused kNN and failed fits as causes.
- `docs/guide/search-budget.md:37-38`: "can still differ a little". No size is given for "a little".
- `eda_helper/run_plan.py:1578`: "should take about 46,697 minutes (778 hours)". This rests on one earlier run's median speed, perhaps at another size, with five digits and no range. "Roughly" and fewer digits would fit better.
- `eda_helper/run_plan.py:1595`: "Give a smaller suite.budget to try fewer settings." It follows "far more", so I read it as a promise that the time will come down to what I asked for. It may not, where the stages cost most.

## What worked

- "in every run and on every computer" and "nothing stops it early" answered my questions straight away.
- The guide's 20 against 200 example made "far apart" clear.
- The first run's caption gives no expected time, so nothing there misled me.

## The three costliest stops

1. **Stop 1:** time over every Target compared with minutes that each Target gets whole.
2. **Stop 2:** advice to name fewer models when the stages are nearly all the cost.
3. **Stop 3:** 60 fits for each of 2 Targets, but 64 in all, with no sentence joining them.

Stop 4 is the quickest to fix, and it is an untrue statement rather than an unclear one.

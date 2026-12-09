# Beginner-reader report for ticket 36 (Search plan, budget, Run summary)

Worktree: <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b336, diff against 249d8ed.

What I read: the changed public docstrings in eda_helper/search.py, run_plan.py, run_summary.py and report.py, the new guide entry docs/guide/search-budget.md, and the glossary entries for Search plan, Budget, Stand-in model, Plain fit, Variant, Operation and Run summary. Each one I looked up counts as a stop. The explore Workflow doesn't read `suite.budget` or `suite.search` yet (the ticket says so), so no real Report shows the Search plan. To see what a user would get, I built it with the test helpers in tests/toolbox/test_run_plan.py on the synthetic Clean dataset, once with the default budget on a first run and once at "90 minutes" with one planted finished run. I also printed `past_budget_warning(20, 1500)`. The script lives in the scratchpad (<scratchpad>/show_plan.py). No repo file was touched.

Rendered Search plan, first run, default budget: the caption says "The search's budget is 20 minutes. ... the plan reads it as 60 fits instead. ... In all, the plan makes 60 model fits." The rows are missing_values 12 fits, rote_features 4, interactions 6, predictors 8, models 30. relative_cost reads 0.001903, 0.000634, 0.000952, 0.001269, 0.995242.
Rendered at "90 minutes (1.5 hours)" with a finished run: "it allows about 0.09 million operations ... In all, the plan makes 46 model fits." The models row has 16 fits.

## Stops

1. Two Search plans side by side (run_plan.py:1089 caption, :1136): "The search's budget is 90 minutes (1.5 hours) ... it allows about 0.09 million operations ... the plan makes 46 model fits". The default 20-minute plan makes 60 fits. I expected a budget 4.5 times bigger to plan more fits, but it plans fewer. I couldn't tell whether the budget does anything, or why fits read from a rate come out below the first-run fallback. Nothing tells me what to expect when I switch from "fits" to "operations". The planted rate is synthetic, but a real user sees exactly this after a slow first run. Held me: stuck.

2. docs/guide/search-budget.md:21-22 and :30-31: "The fits of the stages are fixed." and later "The budget is then split over the search's stages by each stage's share of the stated operations." If the stage fits are fixed, what does splitting the budget over the stages change? The plan table bears out the first sentence: the stage fits don't move between the two plans. So I couldn't work out what the split is for or where it shows up. Held me: stuck.

3. search.py:124, the warning: "Give a larger suite.budget for the search to plan for more time". The guide (line 55) says "A larger budget lets the search try more". So a bigger budget plans more work, and I'd expect that work to run past the clock again. I couldn't work out why the Toolbox suggests this: does it fix the overrun, or does it only make the warning go away? Held me: stuck.

4. Search plan table, the relative_cost column: values such as 0.001903 and 0.995242. The caption calls it "its share of the planned operations", and I expected a percent. Raw six-decimal fractions, with almost all of the cost on models, made me stop and convert them. That also leaves the four stage rows looking free. Held me: a reread.

5. run_plan.py:1136: "it allows about 0.09 million operations". The glossary entry Operation says counts are given "in millions or billions, such as '2.4 billion operations'". "0.09 million" is 90,000, and I had no way to relate it to the 46 fits printed beside it. Held me: a reread, plus a glossary lookup.

6. Search plan options column: "none, mean, median, mode, missing_level, iterative", "off, on", "0, 10, 25", "full, pruned, elastic_net, blanket". These are raw pin codes. I guessed that "0, 10, 25" counts interaction pairs, and couldn't guess what "blanket" or "rote_features on" mean. The stage names are snake_case too (missing_values, class_balance). Held me: a reread and a guess.

7. Words for the halving units. run_summary.py:152 names the pieces "<target>: rung N", and the Search-cost caption says "each rung of successive halving". The guide says "each round of successive halving" (search-budget.md:49), and docs/guide/successive-halving.md says "round" throughout. "Rung" is not in CONTEXT.md. I wasn't sure a "rung" in the Run summary is a "round" in the guide. Held me: a lookup, not found.

8. Words for what halving tries. run_plan.py:1089: "Halving tries as many variants of the models as the budget leaves". Guide line 22: "tries as many settings of the models". Glossary Variant: "a different way to fill missing values, a different set of Predictors or a different class weighting", which are preparation choices, not model settings. So is halving trying settings or variants? Held me: a glossary lookup and a reread.

9. Caption: "at least each model's default" next to models = 30 fits (first run) or 16 (90 minutes), with 11 models listed. I expected 11. I had to guess that the extra fits come from candidates refitted at later rounds, which the plan doesn't say. Held me: a reread.

10. Caption: "whose options two stand-in models try for each Target". Which two? I looked up Stand-in model in the glossary, which gives an example, not the two models. The guide entry doesn't name them either. Held me: a moment, plus a lookup.

11. search.py:94-96, allowance_of: "its seconds over `seconds_per_operation`, this run's measured seconds against its stated operations". The Allowance docstring (search.py:58) says the same: "at this run's seconds per operation". But search_plan_artifact and the guide (lines 25-27) say the rate comes from the latest finished run, before this run has counted anything. Which run's rate is it? Held me: a reread.

12. search.py:197-199, the run_search docstring: "Where its fits took longer than `budget_minutes`, a fit saved in an earlier sitting counted at the seconds it took then, it warns once, at the end". The middle clause has no "with" or parentheses, so I had to parse the sentence twice. Held me: a reread.

13. search.py:78: "The minutes of a checked `suite.budget`". Checked by whom, and what happens to an unchecked one? Held me: a moment.

14. docs/guide/search-budget.md:25-26: "seconds per operation: the seconds a step took divided by the operations its stated cost counts, the Toolbox's own formula for its work". The trailing appositive could attach to "stated cost" or to "operations". Held me: a reread.

15. docs/guide/search-budget.md:48-49: "A smaller loss means better predictions by the measure used for the Target." Which measure, for a revenue Target? Neither the glossary nor this entry says what "Validation loss" is. Held me: a moment, then a guess (some error measure).

16. docs/guide/search-budget.md:6: "Source checked: no". Is that a warning to me, the reader, that the entry isn't trustworthy? Held me: a moment.

17. The Search-cost table (run_summary.py:172) repeats the same budget_minutes value on every piece row. I first read it as a separate budget for each piece. Held me: a moment.

18. Section heading "Its effect size, and how to read it" over a budget. A budget has no effect size. The section actually reports the loss gain, and I had to map that onto the heading. Held me: a moment.

## Sentences that claim more than their numbers show

- run_summary.py:176 caption, and docs/guide/search-budget.md:44 and :47: "It bought a Validation loss of 0.31 for the best candidate, against 0.42 for the plain fit." and "what the search cost beside what it bought". "Bought" says the search caused the gain. But the best candidate was picked on that same Validation part, so part of the gap is selection. The caption gives no interval or caveat. The guide adds a caveat only later, at line 55.
- docs/guide/search-budget.md:39-40: "A search that stopped and carried on later counts the time its saved fits took in the first sitting too." The ticket's own comment says halving's Checkpoints are not recounted on resume, so this holds for only some of the saved fits.
- docs/guide/search-budget.md:13: "With no budget given, the search plans for 20 minutes." It is stated as settled. Ticket 36 calls DEFAULT_BUDGET_MINUTES a placeholder until 41 measures G15, and search.py:35-36 says the 20 minutes are "meant to keep explore within its 30 minutes", which the guide doesn't qualify.
- The Search plan caption says "relative cost ... as the models' stated costs count them", while the table shows 0.995 on models. That reads as a precise share of the time, but the figure is only a rough big-O count (glossary Operation: "not an exact one").

## The three costliest stops

1. Stop 1: the 90-minute budget plans fewer fits (46) than the 20-minute first-run plan (60). I couldn't tell whether the budget works at all.
2. Stop 2: the guide says the stage fits are "fixed", then says the budget is "split over the search's stages". I couldn't tell what the split does.
3. Stop 3: the past-budget warning tells me to give a larger suite.budget, while the guide says a larger budget makes the search try more. I couldn't tell what to do after an overrun.

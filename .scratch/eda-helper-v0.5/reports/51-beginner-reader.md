# Beginner reader, ticket 51: the Target gate

**What I read:**
- The diff's user-facing text: `target_gate.py`, `run_plan.py`, `run_summary.py`, `run_file.py`, `notebooks.py`, `dashboard.py`, the two guide entries and `CHANGES.md`.
- The Model selection text the Report writes for the test suite's synthetic study. I rendered it for a stopped number Target, a stopped yes/no Target, a passing Target and a Target that couldn't be checked.
- For context: the `shuffle-test`, `leaderboard` and `search-budget` guide entries, and Copilot files 08 and 20.

**What I did not read:** the whole cheat sheet, or a full Workflow run. I did not render the Run summary or the Dashboard, only read their source text.

Paths are relative to `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-51`.

## Stops

**1. `eda_helper/target_gate.py:98-100` (stopped sentence). Stuck.**
> "This check can miss a weak relation, one that neither model can use, or one that repeats in the same way in every Unit."
- I expected a plain list of what can go wrong. I could not picture a relation that "repeats in the same way in every Unit".
- "Unit" was also a stop. The same paragraph had just said "in dollars", so I first read it as unit of measure. I opened `CONTEXT.md` ("One thing followed through the Nodes of a Causal graph").
- Only the guide (`docs/guide/target-gate.md:63-66`) made it clear, with "each Unit is measured under the same settings".
- The guide also gives the useful sign: "a simple model's score far below the baseline's beside a large p". The Report leaves it out, and that is where I would need it.
- "Miss" also undersells this case. The guide says the check can "stop a strong relation".

**2. `eda_helper/target_gate.py:96-101` (stopped sentence). Stuck.**
> "The search stopped for value."
- "Stopped" sounds like something began and was cut off, or failed. The search never started.
- The paragraph doesn't say what I still have. The leaderboard above it still named a winner (`ols (full)`), so I wondered whether to trust or ignore it.
- The answer is only in the guide, line 22: "After a stop, the Target still gets its plain fits and any model `suite.pin` names."

**3. `eda_helper/target_gate.py:100`, `eda_helper/dashboard.py:412`, `eda_helper/run_file.py:81`, `eda_helper/notebooks.py:155` (the setting's name). Stuck, then a guess.**
> "To search anyway, set `rounds` to `off`"
- I expected `rounds` to be a number of rounds. The same Report section has a table called "The halving's rounds" and says "compare scores within a round".
- So `rounds: off` read as "turn off successive halving". Nothing says why a check before the search is called `rounds`.
- The Dashboard's label, "Check before the search", is clear, but the key beneath it is not.

**4. `eda_helper/target_gate.py:86-93` (the evidence, both outcomes). Reread.**
> "The gain is the baseline's score less the better fit's. In 99 shuffles of the Training Target from seed 41, 82 did at least as well as the real rows on this gain (p = 0.830)."
- The gain is defined but its number is never shown. I subtracted 0.7298 from 0.7434 myself to get 0.0136 dollars.
- 82 of 99 is 0.828, not 0.830. The reason, (1 + 82) / 100, is only in the guide.
- "Shuffles ... did at least as well" needs one clause on why anyone shuffles: it shows the gain chance alone gives.

**5. `eda_helper/target_gate.py:88-89`. Reread.**
> "for the linear fit and ... for the nearest-neighbour fit"
- "Two simple models" are announced, then named without a gloss. The baseline gets one ("which uses no Predictor").
- I guessed the nearest-neighbour fit. The guide explains it: the mean of the 25 most similar Training rows.

**6. `eda_helper/target_gate.py:86` (stopped yes/no Target). Reread.**
> "The Brier score on Validation (lower is better, 0 is perfect) was 0.5026 for the baseline"
- The Report doesn't say what a Brier score is or what a poor one looks like.
- The leaderboard just above ranks the same Target by AUC, where higher is better and 0.5 is chance. Seeing 0.5026 beside an AUC of 0.5, I briefly took them for the same measure.
- The guide (lines 90-91) says this is twice the more common form, so someone who knows the usual 0.25 will also stop.

**7. `eda_helper/target_gate.py:189-190` (could not check). Reread.**
> "Only Units with the same number of rows can be swapped, and these Units allow fewer than 20 different shuffles."
- Nothing before this says the check swaps Units, or why 20 matters. It is the first sentence of evidence in that paragraph.
- The guide gives the rule, but not why 20. I worked out that p could not get down to 0.05.

**8. `eda_helper/report_explore.py:340-342` (heading). A moment.**
> "The search's path"
- For a stopped Target, this heading sits over a paragraph saying there was no search.

**9. `eda_helper/run_plan.py:1226-1228` (Search plan caption). Reread.**
> "Where they don't, the search stops for that Target and its share of these fits isn't made."
- "Its share of these fits" made me look back for a share per Target. The table has rows by stage, and "relative cost" is already called a share.
- I think it means the total printed above is a maximum.
- It is also the last sentence of a long caption, and it doesn't name the setting that turns the check off.

**10. `eda_helper/run_summary.py:539-571` (Run summary caption). Reread.**
- The whole stopped paragraph, numbers included, is added to the end of an already very long caption about seconds and memory. With three stopped Targets it would appear three times in a row.
- I would miss it there. One short line naming the Targets and pointing to Model selection would do.

**11. `eda_helper/run_file.py:81-83`. A moment.**
> "to check each Target for a predictive signal before its search and stop the search where two simple models show no clear evidence of one, or \"off\" to search without the check"
- One long sentence, and "one" is far from "signal". The Dashboard's wording is easier.

**12. `docs/guide/target-gate.md:80-82`. Reread.**
> "having two tries earns the real rows no advantage, as long as the rows, or their Units, can be swapped. Rows that follow their neighbours in time can't be."
- "Can't be" what? I had to go back for "swapped". I also read it as "the Toolbox won't swap them", when it means the p isn't valid for them.
- Line 34 says the check "doesn't test for that", but no line says what I should do with time-ordered rows.

**13. `docs/guide/guided-search.md:18`. A moment.**
> "The explore Workflow will run the search with `suite.search` set to `\"default\"`."
- This line is unchanged, but the new paragraph follows it. "Will run" reads as a future feature, or as always running. The next paragraph then says it may not.

**14. Copilot files. A gap, not a stop.**
- `copilot/20-the-guided-search.md:33` lists `suite.search`, `suite.budget` and `suite.pin`, but not `suite.rounds`. A person who pastes in "The search stopped for value" gets no rule for it.
- That file's worked `suite` examples also omit the key, while its R4 says to copy `suite` whole.

## Sentences that claim more than their numbers show

- `eda_helper/target_gate.py:102-103`: "At least one of two simple models showed predictive evidence on these rows." It gives no size for the gain, and p = 0.05 would read the same as p = 0.01. The closing "About 1 Target in 20 ... also passes, by chance" helps, but nothing says that passing doesn't mean the relation is large or useful. The guide does say so (line 71).
- `docs/guide/target-gate.md:55`: "A gain of 0.1 is ordinary for shuffled rows, so the search stops." This is fair for the example's 30 of 99, but it reads as a general rule about 0.1.
- `CHANGES.md:42`: "When the evidence is weak, Explore shows the scores and skips the search for that Target." The evidence can be strong and still fail in the repeated-Unit case. "A weak relationship can go undetected" leaves that case out.

No sentence claims a cause. The stopped sentence does not say the Target is unrelated, and the guide says plainly that a stop "doesn't rule out every model".

## The three costliest stops

1. **Stop 1**, "one that repeats in the same way in every Unit". It needed the glossary and the guide, and it covers the one case where a strong relation is thrown away.
2. **Stop 2**, "The search stopped" with no word on what I still have, under a leaderboard that names a winner.
3. **Stop 3**, `rounds` as the name of an on/off check, beside "the halving's rounds" in the same section.

## What read well

- The guide's worked example (4.1, 4.0, 4.2, 30 of 99, p = 0.31).
- The unit beside the median absolute error.
- "(lower is better, 0 is perfect)".
- The link from the Report to the guide entry.
- "That skips this check for every Target in the run."

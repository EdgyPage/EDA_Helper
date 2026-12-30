# Beginner reader: the README walk and what 0.6 changed

## How I did it
- **Prepare (steps 1 to 14):** I ran the code of each step in a scratch folder, from scripts, not in Jupyter. All of it worked. My prepare run used the README's settings and seed.
- **Explore (steps 15 to 19):** I wrote step 15's values with a text editor's route, not the Dashboard, and ran explore to its step 6 stop. I did not click through the Dashboard or run `apply_edit`. I only checked that the Dashboard labels the README names exist.
- **The rest:** I compared steps 19 to 21 with the finished run in the finished Study. It has the same seed (2024) and exactly the library versions `requirements.txt` gives.
- **Scripts:** on copies of the packets I ran one Replay script each of explore, forecast and effects, and one predicting script. All three Replay scripts ended in "matches".
- Line numbers "README n" are `docs/main-readme.md`. "Overview" is a run's `overview.html`.

## Worst three, most costly first
1. The README's numbers for steps 19 and 21 don't match the run (stops 1 and 2).
2. "Held up" and "Did not hold up" on the effects overview (stop 3).
3. The run is promised as "under a minute" and "several minutes", and takes over an hour (stop 4).

## A. Likely to cause a wrong conclusion, or giving up

**1. README 721-737, step 19: the count of Proposals. Stuck.**
- Words: "In all, 31 Proposals... for `late` 6 new Predictors, 3 Interaction features and 1 model"; "`Proposals accepted in bulk: 31`"; "That 31 is what the run makes with each library at the version `requirements.txt` gives."
- Found: at those versions the finished run makes 29 at this stop. `order_value` has 8 + 8 + 5, as written. `late` has 5 + 3 + 0. The whole run holds 31 only if you add `run-plan` and the prune Proposal.
- The README prepares me for one "more or fewer" Interaction feature, not for a missing model.
- Would help: correct the numbers from a fresh run. `FLOOR_COUNTS` and `MODELS_ACCEPTED` in `tests/repo/test_readme.py` hold the same old facts.

**2. README 718-720, 827-836 and 986: `model:late:random_forest`. Stuck.**
- Words: "it proposes `model:late:random_forest`"; "The Proposal `model:late:random_forest` stays beside the check... Your Decision to accept it stands, so the random forest stays fitted and scored"; "the six model Proposals among them".
- Found: that Proposal never exists in this run. There are five model Proposals, and no random forest is fitted for `late`. "Model checks" does read `not proposed`, but nothing sits beside it. The `run.decide("model:late:random_forest", ...)` line has nothing to decide.
- A beginner would think they had skipped a step.
- Would help: rewrite the paragraph from the run, or say "if you see".

**3. Effects overview, Principal findings: "Held up" / "Did not hold up". Stuck.**
- Words: "Did not hold up on the rows set aside for checking: 48.22 (95% interval 43.30 to 53.14)", against 55.17 (52.19 to 58.15).
- "Held up on the rows set aside for checking: −1.885 percentage points", against −0.9279.
- I read the first as "the staffing effect on order value failed". It is still large, in the same direction and far from 0, only about 13% smaller. The one that "held up" doubled.
- The rule is only on the Confirmation page: does the interval of the difference hold 0 (−7, −13 to −1)?
- Would help: "Smaller on the rows set aside, by 7 (1 to 13), but still higher", with the rule in one line beside it.

**4. README 691 and the Run plan at step 17: how long explore takes. Stuck.**
- Words: "On this example it takes several minutes, longer on a smaller computer"; the Run plan prints "the Run plan estimates under a minute on the reference machine".
- Found: `How this run ran` says 49 minutes, plus 26 minutes on pieces run again. That is about 75 minutes. After accepting at the second stop it runs 48 more.
- The caveat "In all, this counts 3 of 9 steps; the model steps aren't estimated yet" comes several sentences later. The Report repeats "estimated under a minute... The steps took 49 minutes" with no reason.
- I would think it had hung, and stop it.
- Would help: "over an hour; about half an hour to the step 7 stop, then about 50 minutes". In the plan: "under a minute for 3 of 9 steps; model fitting, most of the time, isn't counted".

**5. README 568-569, step 15: the priority gap. Reread, then stuck.**
- Words: "on this run High's mean is above Low's by about 104 (95% interval about 96 to 113)".
- Found: the Report says 96.48 (85.77 to 107.18). From my own Clean dataset, 104.3 is the gap with the Training rows the Split left out counted in, and 96.48 the gap without them. The README has the old number.
- Would help: "about 96 (86 to 107)".

**6. Packet `README.md`, "Where to run it": a predicting script outside the Study. Stuck.**
- Words: "Where the packet isn't in the Study any more, name the Study's folder last".
- I did exactly that with a copied packet, for the picked `order_value` model. It printed "Nothing was predicted: The file gradient_boosting-searched 1.npz, which holds the model's weights, was not found."
- It worked (5 of 5 rows) only after I also copied the two weights files beside the script. The packet's README gives that step only for scripts that do not need the Study.
- Would help: say both are needed, or have the script look for the weights in the Study folder it was given.

**7. Explore overview, "About this run": which model won. Stuck.**
- Words: "gradient_boosting (searched 1) ranks first by the leaderboard in 16.4% of the Unit resamples on the Confirmation part, under the 50.0% that suite.winner_min_first_share asks for."
- This is among the first things on the page, before any finding. I couldn't tell whether the model is bad, or whether to stop using it.
- Would help: "Several models are about equally good here. The one picked came first in only 16.4% of repeats, so don't treat it as the best one."

**8. Every overview, "Prior exposure": the run lists itself. Stuck.**
- Words, on `run-explore-order-value-1`'s own overview: "Run run-explore-order-value-1, dataset clean-orders-1, Target order_value — possible".
- README 753 tells me to check whether "an earlier Report exposed held-out results". Here the earlier Report is this one, so I couldn't tell if my result is spoiled. It also sits beside "It was opened once for each Target, the once it is meant for."
- Would help: say why a run can list itself, or leave it out where it means only this publication.

**9. README 786-787, step 20: "every Lead is marked Partial". Reread.**
- Found: no Lead on the Report page says "Partial". They open "Lead that didn't pass every check". Only the packet's CSV says "Partial Lead".
- The interaction Leads, listed first on the page ("Lead for site = east and order_date in 2024-09..."), carry no such mark.
- Would help: use the page's words, and say the rule is for shared-gap Leads.

**10. Forecast overview: the largest site is missing. A moment, but a wrong conclusion.**
- Six sites were forecast. The findings show south, north, central, west and east. `harbour`, the largest (13,866), isn't there and nothing says so.
- Would help: "5 of 6 series shown; harbour is in Forecasts".

**11. Forecast overview: how good the interval is. Reread.**
- Words: "of the 13 Confirmation weeks held back to check seasonal naive, 8 fell inside its 80% interval".
- 8 of 13 is 62%. I couldn't tell if that is a failure. The caveat I needed is only in "How this run decided": "With only 13 weeks, these counts can't show whether either interval holds its share", and "The interval rests on 13 Validation weeks, so it can be far off."
- Would help: put that sentence on the overview. `CHANGES.md` says the first-week sentence now carries it.

**12. Effects overview: "Passing the checks leaves open whether the graph is right and complete." Reread.**
- I read that the graph passed checks. "Graph checks" says the graph "implies no pair unrelated and the data have nothing to check it against". No check was possible.
- Would help: say that on the overview.

**13. Explore "How this run decided", "What was left out": "by the person". Reread.**
- Words: "order_date, billing_date, supplier, late, distance_km_log... columns not offered, by the person, row 24".
- I never decided to leave these out; I followed step 15. And `order_date` is then used: "A Predictor is made from it".
- Would help: "not named in your Objective", and a note that `order_date` was still used for month, quarter, week and weekend.

**14. `CHANGES.md`, "The Run plan's checks read rows the Split left out". Reread.**
- Words: "In our example, the difference the data could show moved from 21.38 to 21.05."
- The Run plan of the README's example shows 5.407 and 15.12, neither of these. I would think my 0.6 was still wrong.
- Would help: say which example, or use the README's.

## B. Doesn't work as written, or isn't there

**15. README 270, step 7:** "then the run's 7 steps, none done yet". It prints "None of this run's 8 steps is done yet". Step 8 of the same page says "Step 1 of 8". A moment.

**16. README 778, step 20:** "Open 'Confirmation' for 'The Confirmation part'". That text is only a link in the page's contents, as "order_value — The Confirmation part". The heading itself reads "Median error of gradient_boosting (searched 1) for order_value on the Confirmation part: 49.66 ...". A reread.

**17. README 925, "The other two Workflows, in brief":** README 171 says there are seven. After prepare and explore, five are left. describe, experiment and forecast get no section, though 0.6 changed all three. Would help: "The other five", with a line each.

**18. README has nothing on predicting new rows.** Neither the packet's `predict` folder nor Reader notes (the Notes button on every page) is mentioned. "Replay script" appears once, at 803, in the middle of a paragraph on `rows.csv`. A new user wouldn't learn these exist.

**19. README 48, step 1:** compare `eda_helper/version.txt` with the top of the page. The file says 0.5.0, while `CHANGES.md` opens with 0.6.0, and the finished run's `versions.json` says 0.5.0. The version is the user's to raise. If exported like this, the Reports of 0.5 and 0.6 can't be told apart.

**20. README 115-127, the folder tree:** `practice/` also gets `typed-columns-orders-afed2b2439df/`, which isn't in the tree. I couldn't tell if I could delete it. A moment.

**21. README 955-961, "Estimate a sweep relative to a baseline":** needs a profile file a user doesn't have ("Ask whoever prepares the Toolbox release to generate one from the dev checkout"). "Sweep" is never explained. It sits just before the self-check, so it reads as part of the walk. Would help: move it last, headed "only if you were given a profile".

## C. Had to stop and study

**22. README 409-412 and the Split's warning, step 11.** The README explains it well. The printed warning is one sentence that repeats "below the floors of 100 rows and 5 Units" for each supplier, and the prepare overview shows it again in full. Would help: "6 suppliers fall short, the lowest 74 rows", then a table.

**23. README 703-737, step 19.** Two bullets hold two stops, the reasons for five models, VIF, the count and the library caveat. I read it three times. Would help: a short list of what to do, with the reasons after it.

**24. Run plan Proposal, step 17.** One paragraph holds the counts, the detectable difference, the time, the search and the leakage checks. The README's sentence to look for, "found no problem", is in the middle. "12 of the 12 listed are not known" (when each Predictor was known) sounds like a fault, and the README doesn't say whether to act on it.

**25. "How this run decided", explore: "What was left out" lists 8,612 Training rows "marked left out by the Split".** 29% of Training, and no reason there. The reason ("beside a held-out span") is only in prepare. Would help: that reason in the row.

**26. Same page: "choice withdrawn... The step ran again and no longer made this choice."** 37 rows. The Interaction features I had accepted are listed as withdrawn, so I thought my Decisions were undone. They weren't: the later run made them again. Would help: "replaced by the later run of this step".

**27. Same page, "each model's life".** Under "Its parameters" are raw lists such as `{"part": "validation", "measure": "median_error", "value": 44.26202713172834}` and names such as `order_date_month_order_date_weekend_product_3e8ea2dc769b`. The useful lines (Reads, Settings, Gain, Score) are above them. Would help: fold the parameters.

**28. Same page: "The paired Validation interval for that difference is from −0.0000000000005684 to 0.0000000000004832".** I couldn't tell what it means. It is no difference.

**29. Same page, "The model picked": "so the first is 0.609 lower, which is better. Their intervals overlap, so this doesn't show that the first is the better model."** "Better", then "not shown better". Would help: drop "which is better".

**30. Same page, "Leakage checked... no... effects.outcome_time_column names no outcome time".** It points an explore user to an `effects` setting. I couldn't tell whether to fill it in.

**31. Effects overview: "1 Proposal still open, each waiting for a Decision: graph_search:found-graph. See Decisions so far."** The run is done, so I couldn't tell if my result is incomplete. Would help: "You can ignore it: it offers another graph".

**32. Scripts, explore overview and packet README: "The Toolbox hasn't run any."** I read it as "these may not work". Would help: "so running one is an independent check".

**33. Effects and forecast: "It doesn't make every number of this Report: it opens by listing those it makes".** To know what is covered I must open a Python file. Would help: name what is left out on the page.

**34. Names of a model.** `gradient_boosting (searched 1)`, `order_value-gradient_boosting-searched-1` and the file `gradient_boosting-searched 1.npz` (with a space) are the same model. A reread each time.

**35. Packet README, `prediction_interval_level`: "At 0.9, it was made wide enough to hold 90% of the Validation rows' actual values."** The Report says "Every interval here is a 95% interval." I couldn't tell which level applied. Would help: except prediction intervals in that sentence.

**36. `CHANGES.md`, 0.6 as an upgrader.** About 630 lines. "When you upgrade" is clear. "Numbers that were wrong in 0.5" has entries for every Workflow in no stated order, so I read them all to find mine. Would help: a table on top (Workflow, what was wrong, how to tell, redo or not).

**37. `CHANGES.md`: "Check that this date is when the outcome was recorded, or name the right column."** Buried in the first bullet, yet it can change every effects estimate. "`suite.rounds` at `"gate"`: the check now only warns" isn't understandable without the entry far below.

**38. `CHANGES.md`: Replay and predicting scripts.** The predicting script and `predict` get similar long entries. I couldn't tell which one to use. Would help: "With the Toolbox, use `predict`; without it, the script".

## Sentences that claim more than they show
- Effects overview: "**Held up** on the rows set aside for checking: −1.885", against −0.93. The log itself says "A wide interval holds 0 easily, so that doesn't show that the two are the same."
- Effects overview: "**Did not hold up**", for 48.22 against 55.17. It claims a failure where only the size moved.
- Effects overview: "**Passing the checks**", where nothing could be checked.
- Run plan and "How this run ran": "estimated **under a minute**", for 3 of 9 steps.
- README 691: "it takes **several minutes**".
- README 728: "That 31 **is what the run makes** with each library at the version `requirements.txt` gives." It makes 29.
- README 787: "**every** Lead is marked Partial".
- "The model picked": "0.609 lower, **which is better**".
- Interaction Leads: "This Segment's larger misses **mostly go away**", where the paired interval reaches almost 0, such as `late` at harbour in 2025-09: 0.03078 ("below 0.001 to 0.04352"), and where many Segments were searched. The caution about searching many Segments isn't in those sentences.

## What worked well
- Prepare went through with no stuck point. Every quoted count and message but the "7 steps" matched.
- The Replay scripts' last line, "matches", is easy to read. The packet README's column table and "How far to trust it" are clear.
- The predicting script's error named the exact files to copy.
- The overview says a Lead is "a place to look", and priority's gap is said to be not checked on the rows set aside.


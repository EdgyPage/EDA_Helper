Beginner-reader report: build ticket 03 (the Run file's 0.4 keys). Worktree: its worktree, diff against 76abdcc.

Scope: I read the user-facing text this diff changes. That covers the `Study.new_run` docstring, the notebook's WORDS, RUN_FILE_LINES and AFTER_THE_REPORT, docs/main-readme.md and docs/workflows.md, the new rules.json sentences, the Dashboard field help and panels, and the two new refusals. The diff changes no Report sentence and no Statistics guide entry, so I didn't run a Workflow. The Report section stubs (`LATER_PARTS`) show nothing yet.

This report does not answer the user's relayed question, which was whether separating explore's steps changes the order of the build tickets. That question needs its own answer.

## Stops

1. eda_helper/study.py:69-70: `- "experiment" measures each factor's effect in a planned experiment;` / `- "forecast" forecasts each measure week by week for the weeks ahead.`
   Expected: two Workflows I can run. Confused: nothing here, in main-readme.md:169 ("There are seven Workflows ...") or in notebooks.py:49 ("There are seven: ...") says they aren't built. I only learn it at `run.go()`, from workflows.py:360-361: "can be set up but not run". Cost: stuck. I would build a Run file and then hit a wall.

2. docs/workflows.md:291: `| 1 | Read the Clean dataset and the experiment's design | \`workflows._refuse_experiment_run\` | ...`
   Expected: the function named on the step's row does what its title says. Confused: the title says "Read", the function is a refusal, and the Report row is `_refuse_not_built`. I had to work out that the whole Workflow is a placeholder, and nothing on the page says so. Forecast's rows have the same problem. Cost: a reread.

3. eda_helper/dashboard.py:186: "The Target's column name. A time-to-event Target names two columns instead, in braces: ..." together with steps_explore.py:181: "... is a time-to-event Target, which explore doesn't read in this version of the Toolbox yet. Take it out of objective.targets for this run."
   Expected: if the Dashboard offers the shape, some Workflow reads it. Confused: the Run file check accepts it, explore refuses it, and I found no Workflow that takes it. Cost: stuck.

4. rules.json, suite.add's new form: `capability:<column>:<LSL>:<USL>[:<target>]`. The refusal lists it.
   Expected: LSL and USL I know from Green Belt. Confused: in this Toolbox "Target" is the column a run predicts, so I read `<target>` as a Target column before guessing it means the nominal value. capability.py:181 spells the limits `<lower>:<upper>`, and the Dashboard's suite.add help (dashboard.py:429) doesn't mention capability at all, or that a limit may be left empty. Cost: a reread, plus a guess.

5. dashboard.py:490 (Planned shares): "The share of Units planned for each group, such as {"north": 0.5, "south": 0.5}". The same wording is in rules.json:809.
   Expected: to know which factor's groups these are. Confused: with two factors (`pick_list` and `shift` in the notebook, `staff` and `site` in the Dashboard), I can't tell whether "group" means a level of one factor or a combination of levels. Cost: stuck.

6. dashboard.py:496: "Randomized by: The column the groups were drawn by, such as site. Leave it empty for each Unit."
   Confused: "Leave it empty for each Unit" took a reread to become "leave it empty if each Unit was randomized on its own". Cost: a reread.

7. dashboard.py:501: "Three-way interactions: Each set of three factors to test together, such as [["staff", "site", "orders"]]".
   Confused: the help says these are factors, but in the same panel's examples (rules.json examples) `orders` is a balance column, not a factor (factors are `["staff", "site"]`). Can a non-factor go in? Cost: a reread.

8. dashboard.py:284 and rules.json:818: "The levels of a column the comparison with the best level keeps ... the rest fold into "Other"."
   Confused: I don't know what "the comparison with the best level" is. No Workflow, step or CONTEXT.md entry names it. Cost: stuck. I couldn't tell when this key does anything.

9. dashboard.py:276-279: "keeps 80 terms of each text column and adds word pairs and TF-IDF weights for comment" and "counts rows within 5 km and finds 8 clusters of the store location".
   Confused: TF-IDF is past what I know. A "term" isn't defined (the most frequent words?). "Counts rows within 5 km" doesn't say within 5 km of what (each row's own location?). Cost: a reread, plus a lookup that found nothing.

10. dashboard.py:204: "Compare spread by: A column whose groups' spread of the Target to compare, such as site."
    Confused: the sentence doesn't parse on the first pass, and it doesn't say what the run does with the column (an equal-variance test?). Cost: a reread.

11. notebooks.py:201-205: the question "How many orders will each site take in the next quarter?" with the example `[{"measure": "order_value", "how": "sum"}]` and no `forecast.group`.
    Expected: an example that answers its own question, meaning a count of orders grouped by site. Confused: the example forecasts the summed order value as one series. dashboard.py:511 offers `"count"` as a total, but a count of a measure column is unclear: rows, or non-missing values? Cost: a reread.

12. CONTEXT.md:13: "prepare, explore, effects, periods, describe or experiment." (counted as a stop)
    Confused: there is no forecast, and CONTEXT.md has no forecast entry. Also, CONTEXT.md:25 says experiment "declares at least one hypothesis", but the notebook's experiment Run file lines (notebooks.py:190-199) never mention `objective.hypotheses`. Cost: a reread.

13. workflows.py:360-361: "...so a experiment run can be set up but not run."
    Confused: "a experiment" is a grammar slip, and "set up" is vague: does it mean the Run file passes its check? Cost: a moment.

14. rules.json:812: "{label}: {value} is outside {low} to {high}, the range it is made for. The run uses it as written."
    Confused: whose range is "made for", and why 4 to 52 weeks for the horizon? Cost: a moment.

15. notebooks.py:240: "To look further at what the experiment didn't set, start an explore run with the same Target".
    Confused: this is advice for after a Report that can't be written yet. Cost: a moment.

## Sentences that claim more than their numbers show

- eda_helper/study.py:69: "experiment" measures each factor's effect in a planned experiment. "Effect" is causal. CONTEXT.md:32 allows that only for randomly assigned Factors, yet the examples call `shift` (notebooks.py:197) and `site` (Dashboard and rules examples) factors, which are rarely randomized.
- docs/workflows.md:274: "End goal: how much each factor changes each Target, with the experiment's checks, in a Report." "Changes" is causal, with the same caveat.
- docs/workflows.md (forecast end goal): "each measure's forecast for the weeks ahead, with its intervals". This is fine as written, but it advertises intervals the Workflow can't produce yet. It claims a result that doesn't exist in this version, not one that overreaches its numbers.
- rules.json:819: "{name} has its lower limit above its upper limit. The run uses them as written." Using crossed limits gives meaningless capability indices, and the warning doesn't say those indices will be reported as if valid.

## The three costliest stops

1. Stop 1: experiment and forecast are offered as runnable in the `new_run` docstring, the README and the notebook, and are only refused at `go()`.
2. Stop 3: the Dashboard offers a time-to-event Target, the check accepts it, and no Workflow reads it.
3. Stop 5: planned_shares' "each group" can't be resolved when an experiment has two factors. Stop 8 (keep_levels' undefined "comparison with the best level") is a close fourth.

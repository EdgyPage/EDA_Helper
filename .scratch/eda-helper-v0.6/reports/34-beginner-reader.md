# Beginner reader: ticket 34, part 1 (the run log for effects and experiment)

**What I read.** The diff against aa62b4c0: `CHANGES.md`, `CONTEXT.md`, `copilot/28-the-run-log.md`, `eda_helper/run_log/actions.py`, `eda_helper/steps_effects_run_log.py`, `eda_helper/steps_experiment.py` and `eda_helper/steps_effects.py`.

**What I ran.** I built the ticket's own synthetic runs, three experiments and one effects run, in the scratchpad. I read their `run-log.csv` rows and the effects packet's `README.md`. Row numbers below are from those runs.

**What I did not do.**
- I read the code of the Report page "How this run decided" (`report_decided.py`), not a rendered page.
- No public docstring, guide entry or refusal changed, so I did not do the full cheat-sheet and Workflow walk.
- I did not see a `dependence_tested`, `graph_not_checked` or `dataset_left_out` row. For those I read only the wording in the code.

Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-34/`.

## Stops

### Stuck

**1. Category exposures: "the best one", but best by what?**
- `eda_helper/steps_effects_run_log.py:25`: "The exposure is a category, so each of its levels is compared with the best one (MCB)."
- Row 34 (site on delivery_days) has `better: null` and `contrast_text: "site north rather than site south"`.
- I expected the row to name the best level and which direction counts as good. The dictionary says `better` is "empty where it names none" (no direction given), so nothing can be "best".
- Experiment handles the same case properly: "The Run file doesn't say which way is better, so each level is compared with the one with the most rows."
- The row also holds one pair of levels, although the reason says "each of its levels".

**2. A category's p-value seems to contradict its interval.**
- `eda_helper/run_log/actions.py:83`: "the test's p-value; empty where there is none".
- Row 143 (Confirmation, site): interval -0.695 to -0.028, which leaves out 0, but p = 0.052.
- I took both for the same comparison and thought one was wrong. In the code (`effects_models.py:862`) the p-value is `comparison.overall_p`, one test of whether the levels differ at all. Neither the dictionary nor the row says so.

**3. The same effect in two units, in neighbouring rows.**
- Troubled experiment, row 5 (`design_fitted`): effect 13.91, with the reason "Each effect is in percentage points."
- Row 8 (`levels_compared`), same Target and Factor: `difference` 0.139, `estimate` 0.315.
- `actions.py:684` says "each level's estimate, its difference from the reference", with no unit. I had to work out that 0.139 is a share and 13.9 is points.

**4. On the Report's page, many estimate rows look identical.**
- `report_decided.py`, `_cells_of`: the whole-log table shows step, Target, model, column, dataset, Proposal, action, who decided, answer, reason, evidence and "replaced by row", but no parameters.
- The effects run has 55 `effect_estimated` rows. Rows 26 to 29 (staff on delivery_days: every Unit, then east, north and south) have the same visible cells and the same reason. Graph, Segment, estimate and interval are only in the CSV.
- The same page says the log holds "each estimate, with its model, its standard errors, what it compared and its interval". I looked for them there and could not find them. The page's note that the CSV has "every parameter of each" is easy to miss.
- The same happens to `term_tested`: the term's name is not visible on the page.

### A reread

**5. `standard_errors` has a value its definition leaves out.**
- `actions.py:76`: "the kind of standard errors: HC3 or HC0, which allow a spread that differs between Units, or clustered".
- Rows 34, 70 and 109 say `"classical"`. I went back to the dictionary and it isn't there.
- Row 34 also holds staff fixed. Row 30 (items) does too, and is clustered because "Units that share a day share values the model reads". Row 34 doesn't say why it isn't.

**6. `sensitivity` is one name for two scales.**
- `actions.py:572`: "the E-value for a yes/no Target, and the robustness value for a number".
- Row 26 has 0.587 and row 101 has 19.19. Is 19 huge, and is 0.587 weak? The definition gives neither scale, and I know neither term. The guide has an entry for each (`docs/guide/e-value.md`, `docs/guide/robustness-value.md`), but the dictionary doesn't point there.

**7. `clustered_by` in effects.**
- `actions.py:86-89`: "The Node is the exposure's or, where that has a Unit key, the first one held fixed without".
- "Without" what? I read it three times before getting "without a Unit key".

**8. Why a column is held fixed.**
- Row 20's `reasons`: "Holding it fixed takes out change in the Target that isn't the exposure's."
- The row's own reason says it leaves "no route open between the exposure and the Target but the exposure's own", so I took items and site as needed to block a route.
- `minimal_held_fixed: []` then says nothing is needed. I worked out that they only sharpen the estimate. No row says "not needed, but makes the interval narrower".

**9. "Route" and "open".**
- `steps_effects_run_log.py:182`: "the graph leaves no route open". Neither word is explained in the row, and "open" sounds like a term of art.

**10. The question row's `column` and `columns` disagree.**
- Row 99: `column` is items, `node` is staffing, `columns` is `['staff']`, question "Is an arrow missing?"
- I expected the question to be about items. It is about staff, asked beside the estimate for items. The action's meaning ("asks the person one question about it") doesn't say what `column` is.

**11. `lenth_margin`.**
- `actions.py:663`: "how large an effect must be to stand out by it". "By it" points back to the parameter before, and "stand out" has no plain meaning here.

**12. The sign of a balance difference.**
- `actions.py:644`: "each two groups' standardized mean difference". Troubled row 4: `{'control and new': -0.945}`. Which group is lower? The key "control and new" doesn't say which is subtracted from which.

**13. `copilot/28`, R10 doesn't list every action.**
- Lines 87 and 93-97: "What a log holds goes by the run's Workflow". The effects list has no `graph_checked`, `graph_not_checked`, `graph_searched`, `graph_question_asked`, `link_used` or `units_built`. The experiment list has no `levels_compared`.
- R9 says to answer "the log doesn't hold it" if R10 says the log never logs it. Asked "does the data fit my graph?" or "which level was best?", Copilot could wrongly say the log doesn't hold it.

**14. `copilot/28` still teaches explore only.**
- No pattern P1 to P8 asks about an effect or an experiment, and no worked pattern shows one. R1's order ends in `model_picked`, which these two Workflows never log.
- Line 17 defines Target as "a column explore explains".

**15. `copilot/28` line 88.**
- "explore: all but each group of settings not taken, and what the steps on tests, Segments and Leads chose". "All but" covers both halves, but I first read the second half as something the log holds. The old wording ("its log doesn't hold...") was clearer.

### A moment

**16. "Holds fixed" and "adjusts for".** `copilot/28:93` says "what an estimate adjusts for". The README, `CONTEXT.md` and `CHANGES.md` say "holds fixed". The action is `adjustment_set_chosen`. Three names for one thing.

**17. `units` is empty.** Row 26 (delivery_days): `units: ""`, estimate -1.48. The dictionary explains it, but "-1.48 what?" stays open. `estimate` is only "the change in the Target".

**18. Explore's wording on effects rows.**
- `actions.py:206` (`link_used`): "Predictors were read from another dataset". Effects has exposures and Nodes.
- `actions.py:468` (`warning_given`): "The run warned about a Target's models." Rows 11 and 12 warn about dates in staffing, before any model, and repeat the same long text for each Target.

**19. An A/B test described as combinations.** Troubled row 2: "the rows ran some combination of them more than once." With one Factor there are no combinations. It means each group had more than one row.

**20. README, "each pair of Nodes a graph was checked on, or why that pair couldn't be".** I had to go back to find "couldn't be checked".

## Sentences that claim more than their numbers show

- Rows 143, 152 and 156, `verdict`: "consistent with the earlier estimate".
  - Row 156 is -8.88 (-16.65 to -1.12) against row 109's -0.27 (-4.00 to 3.46).
  - Row 152 compares east with south, while the earlier row 70 compares north with south.
  - The verdict means only that the interval of the difference holds 0. The row has neither that difference nor its interval, so it reads as "confirmed".
- `actions.py:479`: "What it draws holds for every estimate under it." This reads as if the graph is true. It is assumed, and row 15 shows the data contradicting causal-graph-2.
- `steps_effects_run_log.py:201`: "Holding it fixed takes out change in the Target that isn't the exposure's." A flat certainty that rests on the graph being right.
- `steps_effects_run_log.py:182`: "With these columns held fixed, the graph leaves no route open between the exposure and the Target but the exposure's own." It does say "the graph", but not "if the graph is right", and nothing says an unmeasured cause could remain.
- `actions.py:545-546`: "An exposure's effect was estimated for a Target under a graph", with `estimate` as "the change in the Target". This is causal wording with no "if the graph is right".
- `steps_experiment.py`, `_log_balance`: "random assignment of temperature should leave its groups alike on it." Alike apart from chance. The sample ratio's "should give each group its share of the rows" has the same gap.
- `README.md` (`_HELD_BY_EXPERIMENT`): "each Factor's levels compared to find the best level". In the aliased run, speed's levels differ by 0.04 (interval -0.47 to 0.38), yet the row says `best: 20.0` and nothing marks the tie.

I found no "significant" without a size.

## The three costliest stops

1. **Category exposures (stops 1, 2 and 5 together).** "The best one" with no direction given, a p-value from a different test than the interval beside it, and standard errors the dictionary doesn't list. I could not read these rows without the code.
2. **The Report's page shows estimate rows that can't be told apart (stop 4).** It says the log holds the interval and model, and the page doesn't show them.
3. **The same effect as 13.9 in one row and 0.139 in another (stop 3).** Only one of the two rows gives its unit.

Close behind: `copilot/28`'s R10 leaves out actions the log does hold (stop 13), which could make Copilot give a wrong answer rather than a slow one.

## What read well

- Each term left out of an experiment's model names the term it can't be told from, and why.
- The Holm and Benjamini-Hochberg reasons say which one applied and why.
- `graph_checked` reasons give strength, interval, threshold and days in one sentence.
- The README says plainly what the log doesn't hold and where to look.

---

# Beginner reader: ticket 34, part 2 (Replay scripts of effects and experiment)

**What I read:** the ticket's diff (CHANGES, CONTEXT, guide entry, Report sentences, packet README, `run-log-actions.csv`, step comments, new docstrings). I read two generated scripts in full: `effects-order_value.py` and `experiment.py`, both from the small example. I read parts of seven others. I ran four scripts on scratch copies. All four ended in "matches", two of them with "but not everything is as it was in the run".

**What I didn't read:** the whole cheat sheet, every public docstring, a Workflow notebook, or the Statistics guide entries other than "The Replay script". The ticket changes none of those.

I changed nothing in the worktree. Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-34/`. A quoted script line is given with the source line that writes it, where I found it.

## Stops

**1. Two different numbers for what looks like the same comparison. Stuck.**
- Where: `experiment.py`'s printed table, small example. Steps 5 and 7 are written by `eda_helper/replay_script.py:563-577`.
- Quoted: "order_value: channel: web less phone: effect 17.343988", then "order_value: level phone of channel: difference -23.007316".
- Expected: the same size with the sign turned.
- Confused by: 17.3 against 23.0, with nothing in the script on why.
- Answer found: the Report says the first is read "with priority at Low" (the other Factor's first level). Step 5 never says that. I take the second to be over all the rows, but step 7 doesn't say so.

**2. Which level is the reference isn't named. A reread.**
- Where: the same table.
- Quoted: "level web of channel: difference 0, low 0, high 0".
- Expected: a named reference. I worked out from the three zeros that web is it.
- Confused by: step 7 says "the best one, or ... the one with the most rows", and `better=None` is the only clue to which. The effects above it use phone as their base, which adds to stop 1.

**3. The effects script never says what unit a yes/no estimate is in. Stuck.**
- Where: `effects-late.py`'s table, "staff, causal-graph-1, every Unit: estimate -11.617488". The opening is `eda_helper/replay_estimates.py:63-70`: "The model is least squares for a number Target and a Logit for yes or no."
- Expected: a Logit coefficient (log-odds), since the script names a Logit.
- Answer found: `run-log-actions.csv` says percentage points. The experiment script says so in its step ("whose effects are in percentage points"), and the effects script doesn't.

**4. A test holds columns fixed with no reason listed. Stuck.**
- Where: `effects-scrap.py` (the `dependences` test Study), step 9: `exposure="wrap", modifier="temperature", held_fixed=["grade", "moisture", "temperature"]`. Another test adds `"speed"`.
- Expected: a reason for each. The guide, `docs/guide/replay-script.md:29-30`, says "An effects script lists what each graph says to hold fixed, with the reason for each column", and the README says "each with the graph's reason".
- Confused by: only temperature's own list (grade, moisture) is given. `wrap` has no list, and it isn't estimated anywhere else in the script. That run's log has no `adjustment_set_chosen` row for `wrap` either.

**5. "from the Raw data" when the script can't start there. A reread.**
- Where: `eda_helper/replay_recipe.py:1308-1309`: "a Replay script that makes them again from the Raw data without EDA Helper". The README says the same (lines 1198 and 1203).
- Confused by: in the `dependences` run the Report says this. The script's first message is "The run doesn't say which Raw data rows clean-orders-1 came from. So this starts from that Clean dataset, and the cleaning wasn't checked".
- I thought I had broken something. The Report and README could tell from the log which case it is.

**6. "Estimate it with `held_fixed` held fixed" when nothing is. A reread.**
- Where: `eda_helper/replay_script.py:534`. In `effects-order_value.py`, step 9 reads "so nothing is held fixed. ... Estimate it with `held_fixed` held fixed, and again with only `fewest_held_fixed`", above `held_fixed=[]` and `fewest_held_fixed=[]`.
- Expected: one estimate. The sentence contradicts the one before it, and the table then shows `minimal_estimate` equal to `estimate`.
- Also: `fewest_held_fixed` in the script is `minimal_...` in the table. Nothing joins the two names.

**7. "It is an effect only if the graph is right". A reread.**
- Where: `eda_helper/replay_estimates.py:61-62`.
- Confused by: "It" opens the two sentences before, where it means the script. Here it means an estimate. The README's "An estimate is an effect only if..." is clear.

**8. "but for a category's". A reread.**
- Where: `eda_helper/replay_estimates.py:69-70`: "so the standard errors are clustered by it, but for a category's."
- Confused by: "a category's" what? I read it three times. It means that a category exposure's standard errors aren't clustered. A call for a category still passes `shares_values_at="readings"` (`effects-value.py`, step 12), which looks as if they were.

**9. The Node arrows. A reread.**
- Where: `eda_helper/replay_script.py:514-516`: "An arrow is read here only to say when a Node with no Unit key is read: on the day a Unit was at the Node it points into."
- Confused by: "read" is used for the arrow and for the Node, and "it" could be the Unit or the arrow. In the small example every Node has a Unit key, so the sentence applies to nothing there.

**10. "`known_at` ... where that is another column", then the same column. A moment.**
- Where: `eda_helper/replay_script.py:518-519`. `effects-order_value.py`, step 4, has `time="date"` and `known_at="date"`.
- Also there, `start_and_end`, `known_no_earlier_than` and `never_changes` are passed as empty and not explained. In `build_units`, `days_earlier=0` isn't explained either.

**11. "the columns this model needs". A moment.**
- Where: `eda_helper/replay_script.py:182`, shown in every effects and experiment script that starts from the Raw data.
- Confused by: these scripts make estimates of several models, and no model has been named yet. The new Clean dataset step says "this script needs", which is right.

**12. "no Split is cut" after a step that reads the Split. A reread.**
- Where: `eda_helper/replay_script.py:555-556`, against step 1 of `experiment.py`: "each one's part of the Split".
- Also `eda_helper/replay_estimates.py:80`: "\"every row\" is each row with the values a number needs: none is split." I first read this as rows being cut in pieces.

**13. `sensitivity` and `interval_sensitivity`. A reread and a lookup.**
- Where: both effects tables: 0.156 for order_value, 19.19 for late.
- Expected: one scale. They are two measures (robustness value and E-value), and only `run-log-actions.csv` says so. That entry is good, but the words are inside one very long cell with some 40 others.

**14. `effect`, `lower` and `upper` beside `estimate`, `low` and `high`. A moment and a lookup.**
- Where: the experiment table. The README (step 3) and the functions file say `run-log-actions.csv` "says what each name means".
- Confused by: for `design_fitted` it lists only `effects`, "each effect with its interval's ends". `lower` and `upper` aren't named there. For levels, `spread_low` and `spread_high` aren't either.

**15. "group sizes: p_value 0". A moment.**
- Where: `experiment.py`'s table.
- Confused by: no p-value is exactly 0. The Report writes "p < 0.001, n = 4,973".

**16. Every step names both kinds of Target. A moment.**
- Where: `eda_helper/replay_script.py:565-567`. A script with one number Target still explains the Logit, and one with a yes/no Target still says "A number's ANOVA table is printed beside the published one" (`late`, the `troubled` test Study), though none is printed.
- With one Factor it says "the terms are variant" and "each pair of them" (`eda_helper/replay_estimates.py:703`).

**17. One script, told in the plural. A moment.**
- Where: `eda_helper/replay_recipe.py:1327-1329`, in an experiment's Report: "The Data packet has packet/replay/experiment.py. ... how to run one. Each is two files ... The Toolbox hasn't run any."

**18. `effects-reached-the-end.py`. A reread.**
- Where: the script's name and its first line, "Make each estimate of an effect on reached the end again".
- Confused by: I named no such Target, and the sentence doesn't parse without quotes. Nothing in the script says that the run adds this Target itself, or that it means whether a Unit got to the last Node.

**19. The guide's order. A moment.**
- Where: `docs/guide/replay-script.md:35-36`: "After a run of effects or experiment, the script is in the same place as a model's".
- Confused by: the place, the packet's `replay` folder, is named only in the next sentence.
- Line 10 still says the script "makes one model and its scores again" before effects are mentioned.

**20. CONTEXT.md's Replay script entry. A reread.**
- Where: "One of effects makes a Target's estimates again, and one of experiment all of its estimates."
- Confused by: I read "One of effects" as "one of the effects".

**What worked:** the list of held columns with reasons, the "It doesn't make these again" list, the three verdicts, and the message that the Unit count is "as many as in the run".

## Sentences that claim more than their numbers show

- `eda_helper/replay_script.py:555`, in every experiment script: "The Factors were assigned at random, so every row is read". The small example's own group-size check gives p = 0, and its Report says "check how rows were assigned before reading any effect". The script knows only that the Run file says so.
- `CHANGES.md:309`: "makes every published estimate again with its interval and p-value". The script's own list leaves out a category's other levels. The guide's "make the published estimates again" and the README's "each published estimate" say the same.
- `eda_helper/replay_recipe.py:1308-1309`: "makes them again from the Raw data". Untrue where the run kept no list of Raw data rows (stop 5).
- `docs/guide/replay-script.md:29-30` and the README: "with the reason for each column". Untrue for the tests of whether an effect depends on another column (stop 4).
- `eda_helper/replay_script.py:558`: "Check that the groups' sizes are as planned", and `:561`, "Check that the groups were alike before treatment". Both read as if the check passes. "Check whether" would claim nothing.
- Experiment's Report: "Since channel was assigned at random, moving channel from phone to store, with priority at Low, changed order_value by 31.29 (95% interval 6.616 to 55.96)". This is a cause stated as a fact, on the same page set that says the assignment looks wrong. The diff doesn't show this sentence as changed, and it now sits above "Check these numbers".

I found no "significant" without a size. The effects scripts are careful: "if the graph is right" is in the opening and at each effect's first estimate.

## The three stops that cost the most

1. **Stop 1**, with stop 2: 17.3 and 23.0 for web against phone, with neither the first effect's fixed level nor the second's reference level named in the script.
2. **Stop 4**: a test holds columns fixed with no reason, though the guide and README promise one for each.
3. **Stop 3**: a yes/no estimate of -11.6 beside the word "Logit", with no unit.

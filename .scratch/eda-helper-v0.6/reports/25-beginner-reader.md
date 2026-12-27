# Beginner reader: ticket 25, part 1 (every kind of model gets a Replay script)

**What I read**
- The changed text in `CHANGES.md`, `CONTEXT.md`, `docs/main-readme.md`, the guide entry `docs/guide/replay-script.md`, and the changed docstrings and messages.
- What a user gets: I ran two of the tests in `tests/toolbox/test_replay_models.py`, with their output in my scratch folder. The Report says 114 models have a script, and all 114 printed "matches".
- In full or nearly so: five scripts (OLS, Bayesian network, Cox, searched Logit, kNN). I also read six printouts, the packet README and the Report's paragraph.
- I did not read the whole cheat sheet or any other guide entry. No public function's docstring is in the diff.

Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-25/`. RS = `eda_helper/replay_script.py`, RR = `eda_helper/replay_recipe.py`, RF = `eda_helper/replay_functions.py`. Script comments are cited where RS writes them.

**Overall:** the two-file split works. The numbered steps read top to bottom, and I never needed the functions file to follow the order. The stops are mostly where one shared comment is used for a model it doesn't fit.

## Stops

**Stuck**

1. **RS:102-106, step 1 of the Cox script:** "A row marked as left out is too close to another part: by its date, or since its Unit ... has rows in another part too."
   - I expected left-out rows not to be fitted. `CHANGES.md:110` and `docs/main-readme.md:795` say the models of a time to event "also read rows the Split left out", with no reason.
   - In this run's `rows.csv`, the Cox models read 111 left-out Training rows beside 595 others. `order_value`'s models read none.
   - The script passes `left_out=True` and never says these rows are used. I couldn't tell whether this is deliberate, or whether it makes the Validation score too good.

2. **`order_value-bayesian_network-full.py`, step 4 (RS:145 on):** "Fit the model on the Training rows: the straight line with the least sum of squared misses."
   - The file is named for a Bayesian network, but it runs `fit_least_squares` on `distance_km` and `fuel_price`. Nothing says why. I thought it was the wrong script.
   - The only explanation is a code comment in RR that a user never sees: "A Bayesian network takes those of its Target's own regression."
   - The script also never says that the two Predictors come from the graph I drew.

3. **`docs/guide/replay-script.md:55`, RR:608 (README) and RS:266:** "the function whose name ends in `scores_of` says what each score is."
   - More than one function ends that way. The searched Logit's file has `class_scores_of`, `every_class_scores_of` and `compared_scores_of`. The OLS file has `number_scores_of` and `compared_scores_of`.
   - `compared_scores_of` explains no score. For a Target of classes, the definitions are split between two functions.

**A reread**

4. **RS:83, "Predict the Validation and Confirmation rows", and RS:102-103, "and checked on the Confirmation rows".**
   - The OLS, searched Logit and kNN scripts then have `parts=["validation"]`, and their printouts have no Confirmation rows. I looked for what I had missed.
   - Cox says why it has no Confirmation score. These say nothing. I guessed that only some models are taken to Confirmation.
   - The guide has the same problem at lines 11-12: "scores the Validation and Confirmation parts".

5. **RS:151, the Logit:** "a straight line of the log-odds or the log of the expected value, so a chance stays between 0 and 1 and a count or an amount above 0."
   - One comment covers four models. For a yes/no Target I had to work out which half applied. "Log-odds" isn't explained.

6. **RS:131-132:** "`features` is whether the run made any Predictor, which changes how the levels are numbered."
   - I read this three times. Why would making a Predictor renumber levels, and does it change the result?
   - The Bayesian network's script says it too, with `unpooled=[]`, no category and `features=False`, so most of that comment is about nothing in the script.

7. **RS:148 and others (`_REPEATS_LEFT_OUT`):** "a column that only repeats a mix of the others is left out."
   - I expected to see which column was left out. Neither the script nor the printout names it.
   - The comment also appears where `made_predictors=[]`.

8. **The baseline's printout, `skill_against_baseline`:** published `2.220446e-16`, made again `0`, difference `0.0e+00`.
   - The line above the table says that each difference is a share of the published score, so I expected 100%. The rounding rule is only in the docstring of `compared_scores_of`.

9. **RR:589-590 (README):** '"searched" a list and settings the search chose.'
   - The files are named `searched-1` and `searched-2`. The number isn't explained. A better one? A second try?

10. **RS:210, step 5 of Cox:** "how many times as fast the event comes for each step of a Predictor (Cox's model)."
    - I didn't know what a "step" is: one kilogram, or one level of `site`? The other fit comments say what the model is. This one says what a coefficient means.

11. **`read_by` and `baseline_read_by` in step 1.**
    - `read_by` is explained. `baseline_read_by` isn't, and it usually holds the same value. Only the Bayesian network's script shows why there are two, and it doesn't say so.

12. **RR:219:** "which EDA Helper changed after reading it, in a way a script can't repeat yet."
    - It doesn't say what the change was. I would have to search the lineage to find out. (Read in the code. The example run didn't print it.)

**A moment**

13. **The Report's paragraph:** three sentences in a row differ only in the model's name ("... has no Replay script yet, because it reads interactions."). I reread them looking for the difference.
14. **`docs/guide/replay-script.md:23`:** "for each model that has a Model card". The baseline of a time to event has a script and no Model card.
15. **`working_bytes=16777216` in step 10 of the searched Logit, and `8388608` in kNN.** No comment says that this is a memory limit, or whether changing it changes the answer.
16. **`method="smote_nc"`.** The comment explains the purpose, but not that the added rows are made up rather than copied. The functions file does say so.
17. **`order_value__ols__full_functions.py`:** "Copied from EDA Helper's own code, letter for letter". I wondered whether this broke the promise "no EDA Helper". It doesn't, but I stopped.
18. **The kNN printout:** the first block of scores has no heading, then `pallet:` and `parcel:` follow. I guessed that the first block is all the classes together.
19. **"Unit"** is explained in step 1, which helped. I never had to open `CONTEXT.md`.

## Sentences that claim more than their numbers show

- **`docs/guide/replay-script.md:13`:** "Read it to see every step behind a number". The same entry later says that it leaves out the search and the prediction interval, and takes the Split and settings as given.
- **RS:142:** "a model worth using does better." By how much, and on which score? In this run OLS scores -0.0008 against the baseline, with an interval from -0.055 to 0.054.
- **RS:194:** "With this many columns every row is about as far as any other". It is stated as fact about my data, with no number. (Read in the code. I didn't open a script that prints it.)
- **RS:134:** "so the fit doesn't look past them". It promises an effect. In the searched Logit, `skill_against_baseline` is -0.55 (-0.92 to -0.23) after the rows were added.
- **RS:84:** "how far each score could move with other rows". The interval redraws only the scored rows and never refits the model, so it shows less than all of that movement.

I found no unsupported "significant" and no causal claim in the changed text. The guide's "a match means that the Report's scores follow from the data and those choices, not that the choices were good ones" is well put.

## The three costliest stops

1. **Cox is fitted on rows marked as left out**, while its own step 1 says that such rows are too close to another part (stop 1). It made me doubt the score.
2. **The Bayesian network's script fits a plain straight line and never says why** (stop 2). It made me doubt that I had the right file.
3. **"The function whose name ends in `scores_of`" matches two or three functions** (stop 3). It is the only pointer to what the scores mean, and it is given in three places.

# Beginner reader: ticket 25, part 2a (every feature, fill and interaction gets a step in a Replay script)

**What I read**
- The changed text in `CHANGES.md`, `docs/main-readme.md`, `docs/guide/replay-script.md` and `eda_helper/run_log/actions.py`, plus the changed step comments, docstrings and "no script yet" reasons.
- What a user gets: I ran one test selection of `tests/toolbox/test_replay_models.py`, with its output in my scratch folder and no file in the worktree changed. It passed. Of the 142 printouts, all end in "matches".
- In full or nearly so: `cost-ols-full.py` (477 lines, 32 steps) and `cost-gamma_regression-searched-2.py`. In part: `cost-gamma_regression-with-interactions.py` (its fills, interactions and end), its printout, and step 5 on of `late-logit-searched-1.py`.
- Guide entries, in part: splines, target encoding, frequency encoding, filling, quantile bins, lags, bag of words.
- Not read: the whole cheat sheet, the Report's own page and the packet's README as generated (I read its template). No model in this run waits for a script, so I read those reasons in the code only.

Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-25/`. RS = `eda_helper/replay_script.py`, RF = `eda_helper/replay_functions.py`, RR = `eda_helper/replay_recipe.py`. Script comments are cited where RS writes them.

**Overall:** one plain sentence per step works, and I could follow 32 steps without the functions file. Most stops come from a comment that leaves out something only the functions file says, or that describes cases this script doesn't have.

## Stops

**Stuck**

1. **RS:242, step 32 of the interactions script:** "Add the categories joined into one, so that each pair of levels can have its own effect."
   - Two calls follow: `channel and grade`, and `route and grade`. I expected two categories.
   - `route` has 60 levels. RF's `add_combined` docstring says that past 50 combinations it adds "the mean Target of the Training rows of other Units" instead. So `route and grade` is a number learned from the Target, and pairs do not each get their own effect.
   - Neither the comment nor the call says so. I found it only in the functions file, which I'm told I can skip.

2. **RS:115, steps 12, 13 and 15, against step 28 (RS:219):** "Where `fill` is given, a missing number is read as the Training one it names."
   - "The Training one it names" took three reads. It means the Training mean, median or mode.
   - `amount` is filled inside steps 13 and 15, then filled again in step 28. I expected one fill, done first. Nothing says that features are made from the columns before they are filled.
   - Step 28 also overwrites `amount` in place, so the name means two things in one script.
   - Step 11 adds `amount_was_missing`, and step 28 adds a column of the same name again. I couldn't tell whether that was a mistake. It appears harmless, since both mark the same rows.

3. **RS:135-136, step 3:** "Some of what follows is learned from them, on Training rows alone: a fill, or a mean over other Units' rows."
   - How is a median fill of `amount` learned from the Target and the Unit? RF shows that the fill reads only Training rows that hold a Target and a Unit. That is a rule about which rows, not what it learns from.
   - The call has `unit="customer_id"` and `split_unit="customer_id"`. Nothing in the script says how they differ. `searched-2` has no `split_unit` at all.

**A reread**

4. **RS:116-118, step 34:** "a rule of one or two conditions, which a tree found."
   - The run log says this rule was made "as the Run file says". Here no tree of this run found it.
   - The call gives `"left": False, "missing_left": False, "threshold": 72.5, "left_codes": [], "known_codes": []`. I had to work out that this means "temperature above 72.5". The meaning of `left` is only in RF's docstring, and `known_codes` isn't explained there either.

5. **RS:194-195, step 21:** "Add whether the text holds each of the words that many Training rows hold. A digit, an email and a web address each count as one word".
   - `most_terms=5`, but the Predictor lists hold only two: `comment_term__number_` and `comment_term_box`. I looked for the other three. That near-repeats are dropped is only in RF.
   - "A digit" is wrong as I read it: the code replaces a whole run of digits, so 1234 is one word, not four. "A number" would match the name `_number_`.
   - "many" has no number. The guide says 50 Training rows of 20 Units.

6. **RS:180-182, step 17:** "or one from before a date in `cuts`, where a part of the Split begins." The call has `cuts=[]`.
   - I couldn't tell whether an empty list means "no limit" or "not worked out". I guessed that this Split isn't cut by date.

7. **RS:142 and RS:156, steps 7 and 8:** "how common each level is" and "how many Training rows the row's group has".
   - These read as the same thing. `channel_frequency` sounds like a share, but it is a count. The only difference is that step 8 leaves a missing group missing, which only RF says.

8. **RS:266-272, "Balance the classes", in `late-logit-searched-1.py`:** the comment explains `balanced`, `rare_class_sample`, "the rest", `random_oversampling` and SMOTE. The call has `method="smote_nc"`.
   - I had to work out that `smote_nc` is one of "the rest", and that it is the SMOTE part. Four fifths of the comment is about other scripts.

9. **RS:262-264, `features=True` in `cost-gamma_regression-searched-2.py`:** this model reads one Predictor, `amount`, and has `made_predictors=[]`.
   - "whether it had" is about the run, not this model. I read `features=True` beside an empty list as a contradiction.

10. **`CHANGES.md:226-238`:** "An explore run now writes one for every kind of model it fits", then "A model has none yet if it needs a column that prepare changed or made".
    - I expected every model to have one. A log or Box–Cox transform and a `was_missing` column are common prepare results, so I can't tell how many of my models would qualify. `docs/guide/replay-script.md:27-29` has the same gap: no example of such a column.

11. **`CHANGES.md:241-243` and `docs/main-readme.md:799-801`:** "Where prepare kept exact copies of a row and a feature is learned from other Units' rows, it also has the row's Unit as `split_unit:`".
    - It has two conditions, and "learned from other Units' rows" isn't explained. I had to go to the target encoding guide entry. Neither text says why I would need this column.

**A moment**

12. **RS:209, step 25:** "how many of the Study's sites are near." Near is `radius_km=25`, in the call. The comment doesn't point to it.
13. **RS:212, step 26:** "which square of a grid". No size is given in the script. RF says about 50 km.
14. **Step 10, `grade_at_or_above`:** the name doesn't hold the level, so in the Predictor list I had to go back for "Medium".
15. **Step 16, `classes=[None]`:** the comment covers only a Target of classes. For a number I guessed that None means "not used".
16. **`amount_lag_was_missing` is in `predictors` but not in `made_predictors`,** though the script made it. I didn't find out why.
17. **The length of the script:** some 70 Predictors are listed three times. I compared the lists by eye to see whether they differed.
18. **RR:386:** "which a script can't do for it yet". "It" is the model, several words back.
19. **`run_log/actions.py:208`:** "the interaction's name, which one made as several Predictors starts each of theirs with". I read it twice. An example such as `amount by channel=web` would do.

## Sentences that claim more than their numbers show

- **`CHANGES.md:235-237`:** the features, fills and interactions are "each learned from the Training rows as in the run". Not each: a rule's thresholds, the level of a threshold indicator, a Run file's `centers`, the holidays and the sites are given to the script. Date parts and distances learn nothing.
- **RS:175-176:** "so the answer doesn't leak into it." A certainty. What is shown is that the row's own Unit is left out of the mean.
- **RS:219:** "a model can't read a row without them." Stated for every model. I didn't check whether the boosting and forest scripts need it.
- **RS:266:** "so the fit doesn't pass over a rare one." It promises an effect that no number beside it shows.
- **RS:242:** "each pair of levels can have its own effect." Not true of `route and grade` (stop 1).
- **RS:185 and RS:188:** codes "often differ in length", and first characters "often say what kind it is". General claims with nothing from my data.

I found no unsupported "significant" and no causal claim about the data in the changed text.

## The three costliest stops

1. **`route and grade` is a mean of the Target, but its comment says it is joined categories** (stop 1). I would have explained the model wrongly to someone else.
2. **Missing numbers are filled inside some features, then again in step 28, with `amount_was_missing` made twice** (stop 2). I couldn't tell order from mistake.
3. **Step 3 says a fill is learned from the Target and Unit, and gives `unit` and `split_unit` the same value unexplained** (stop 3).

# Beginner reader: ticket 25, part 2b

**What I read:**
- The diff, and the full Replay script guide entry, `copilot/28-the-run-log.md` and the `CHANGES.md` entries.
- Real output. I ran the ticket's own synthetic Study (`tests/toolbox/test_replay_prepared.py`) in a scratch folder, through prepare and explore.
- From that run: both packet READMEs, `run-log.csv`, `run-log-actions.csv`, the page "How this run decided" for prepare, and the script `order_value-ols-full.py`.
- I ran that script with the Cleaning script intact, changed, missing and broken.

I did not read the whole cheat sheet, every docstring or the other Workflow notebooks. No repo file was changed. Paths are relative to `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-25`.

**What read easily:** the script's numbered steps, "matches, but not everything is as it was in the run", the message for a Cleaning script that isn't found, the Dashboard's "Leave this at None", and "Prepare fills no missing value: explore does".

## Stops

**1. The rule reads backwards. Stuck.**
- `eda_helper/report_decided.py:267-269`. The page shows: "rows removed, 4 rows, cause boxes <= 90, by the person, row 81: The Run file marks this data quality rule "leave_out"."
- I read it as "rows with 90 boxes or fewer were removed". It means the opposite: the rows removed fail `boxes <= 90`.
- Only `run-log-actions.csv` says "the data quality rule they fail". The log's `cause` has the same trap.
- "fails the rule boxes <= 90" would fix it.

**2. "Who decided" contradicts the reason beside it. Stuck.**
- `eda_helper/steps_prepare.py:1179`, log row 49: `type_chosen`, by `toolbox`, reason "A person gave another type than the one proposed from its values."
- `steps_prepare.py:779-782`, rows 86 and 87: `rows_removed`, "by the Toolbox", "the Proposal to leave them out was accepted".
- On the same page, `currency`, also left out by an accepted Proposal, is "by the person".
- `copilot/28-the-run-log.md:160` (C2) says "Who decided is the row's `by`, never a guess". So Copilot would credit EDA Helper with a type I chose.
- Lines 78 and 79 of that file also give two answers for one dropped column: `column_left_out`: "prepare did", and `proposal_accepted`: "a person did". `currency` has both rows, and nothing says which wins.

**3. "Not reproduced" no longer means what the guide says. Stuck.**
- `docs/guide/replay-script.md:40`: "It ends early only where it has nothing to work from". Line 57: ""Not reproduced", then what is missing: the script had nothing to work from". The script's opening and the packet's README say the same.
- I broke the packet's copy of the Cleaning script and got: "Not reproduced: The Cleaning script of orders.csv stopped with an error, or left out a column this script needs: KeyError: "['weight_band'] not in index"."
- It had everything to work from, and the Clean dataset was there. I expected it to start from that, as it does when the script is missing.
- The message (`eda_helper/replay_functions.py:205`) names the data file, not `orders-1.py`. It doesn't say which of its two causes applies, or what to do. The message for a script that can't be run as Python does both well.

**4. The page drops the useful reason. A reread.**
- `eda_helper/report_decided.py:159`, `_is_said_by_its_answer`. The page shows: "currency, proposal accepted, by the person, row 77: Accepted in bulk, with no reason given."
- I wanted to know why `currency` is gone. The log knows (row 116: "It holds one value or none"), but the page hides that row in favour of one with no reason.

**5. The rows left out don't add up on the page. A reread.**
- The page lists 4, 5 and 3 rows. The Cleaning script's 7 (1,612 in, 1,605 out) aren't under "What was left out", though the column it removed is.
- That a row with several causes is counted under each is only in `run-log-actions.csv` (`eda_helper/run_log/actions.py:218`).
- `split_drawn` then gives `left_out: 229`, another meaning of "left out": rows kept in the Clean dataset but not fitted or scored.

**6. `split_drawn` names a method nobody explains. Stuck.**
- `eda_helper/run_log/actions.py:229`: "method: how the parts were drawn". The log holds `blocked_season`.
- In a search of the guide, `CONTEXT.md`, the Copilot files and `run_file.py`, I found it explained only in the `run_file.py` docstring, line 78.
- `"shares": [0.6, 0.2, 0.2]` doesn't say which part is which, while `rows` beside it does.

**7. `kind` "not there where it didn't". A reread, then a wrong guess.**
- `eda_helper/run_log/actions.py:34`: "how prepare made it, such as box_cox, day_of_week or combination; not there where it didn't".
- `split_left_out` and `split_stratum_weight` have no `kind`, yet prepare made both.
- Two smaller ones nearby. A new column's action is `column_changed`. In explore's `column_read`, `type` is `{}` for every made column I looked at, though it is listed as always filled with "its type as prepare kept it".

**8. Two steps that look the same. A reread.**
- `eda_helper/replay_script.py:171`: "Add whether the value is missing, which prepare noted since it can say something itself." Line 216: "Add whether the number is missing, since a value nobody wrote down can say something itself."
- They are script steps 4 and 13, `add_was_missing` and `add_missing_mark`. I searched for a difference: one is prepare's yes/no column, the other explore's 0/1 number. In the first, "it" is unclear.

**9. The category is cut twice. A reread.**
- `eda_helper/replay_script.py:190-192`: "Keep the category's most common levels, as chosen in prepare, and read every other level as one, `other`. Any step above read all its levels."
- Step 18 then says rare levels "are pooled into one". I couldn't tell whether that repeats step 16 or adds to it.
- The last sentence took two reads. "The steps above used every level" is what it means.

**10. `power` in the script, `lambda` in the log, λ in the reason. A reread.**
- `eda_helper/replay_script.py:173-177`: "A `power` of 0 is its log, 0.5 its square root and -1 is 1 over it."
- `fuel` has `power=0.3`, which the comment doesn't cover. The formula is only in the functions file.
- Nothing in the script says `power` is the log's `lambda`. The log says that -1 "turns its order round"; the script doesn't.

**11. "neither" now has three things before it. A reread.**
- `docs/guide/replay-script.md:39-41`: "If a Raw data file or a Cleaning script isn't found, it starts from the Study's Clean dataset ... such as when neither is in the folder it looked in".
- It used to mean the Raw data and the Clean dataset. It now reads as the Raw data and the Cleaning script.
- The packet's README (`eda_helper/replay_recipe.py:924`) and script step 3 still name only a missing Raw data file.

**12. "Add what the Run file of prepare asked to make of several numbers." A reread.**
- `eda_helper/replay_script.py:188`. "Add each combination of columns that prepare's Run file named" would do. That a difference is the first less the second is also unsaid.

**13. "and the log lacks how". A moment.**
- `eda_helper/replay_recipe.py:449`. It gives no next step. If running prepare again fixes it, say so.

**14. Dense or broken sentences. A moment each.**
- `CHANGES.md`: "The other Workflows don't log the choices inside their steps yet: what effects, experiment, describe, periods and forecast chose in their own steps." It says one thing twice.
- `docs/guide/replay-script.md:11`: "cleans it, by your Cleaning scripts first where prepare ran any".
- `eda_helper/run_file.py:129`: "in the fit, which no fit reads yet: the Run plan warns."

**15. Two files disagree on `fit_weights`. A moment.**
- `copilot/08-choosing-models.md:87` still says `"stratum"` gives "each stratum its original share of the fit", while the Run plan and Dashboard say no fit reads it. The ticket already leaves this to ticket 30.

## Sentences that claim more than their numbers show

- `eda_helper/run_plan.py:857`: "every model is fitted with each row counting the same." Not so for a model with class weights or oversampling, which the Dashboard's own example pin asks for. It can only say that the Split's weights aren't used.
- `eda_helper/replay_script.py:177` and `181`: "The power was chosen in prepare, with no look at the Target." In this Study a person typed all five powers. The Toolbox can vouch for its own Proposal, not for what the person looked at.
- `docs/guide/replay-script.md:40`: "It ends early only where it has nothing to work from". Stop 3 shows another case.

I found no unsupported cause and no "significant" without a size in the changed text.

## The three costliest stops

1. **Stop 1**, "cause boxes <= 90": I came away believing the opposite of what happened to my rows.
2. **Stop 2**, `by` against `reason`: "who decided" is the log's main promise, and Copilot is told to trust `by` alone.
3. **Stop 3**, "Not reproduced" after a Cleaning script error: the guide's meaning is wrong there, and the message doesn't say what to fix.

# Beginner reader: ticket 25, part 2c (columns read from other datasets)

**What I read**
- The diff against `becad289`: `CHANGES.md`, `copilot/28`, the guide entry, the script's step comments, the reasons for no script, the packet README, the run log's reasons and action texts, and the new Report section.
- One generated script, its run log and its page "How this run decided", from a made Study left by an earlier test run.
- I ran a scratch copy of the "with interactions" script three ways: intact, with a column renamed in the linked file, and with that file and its Clean dataset gone.

**What I did not see**
- No public function's docstring changed, so I did not reread the cheat sheet.
- I found no generated step with `summaries`, `levels_kept` or `earlier_cutoff`. I read those sentences in the source only.
- The generated files may be slightly older than the working tree, since one function's code differs. The sentences quoted here are in the current source.

**A side effect of my run:** my scratch copy went into `<scratchpad>\reader25`, which I had not checked first. It already held a Study from an earlier reader (10:18 today). My copy merged into its `study` folder and overwrote files of the same name in `raw`, `clean-orders-1` and `run-explore-models-1/packet`. Don't reuse that folder as evidence. Its `go.py` is still there. Nothing in the repository was touched.

Paths below are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-25/`.

## Stops

1. **`eda_helper/steps_explore_run_log.py:179-180`**, shown in the Report's new section and in `run-log.csv`. **Stuck.**
   - Quote: "Only values known by the row's cutoff are read, by read_at, or dated its own day where either has no hour."
   - I expected one plain rule: which rows count, and up to when.
   - "by" has two meanings in one sentence (no later than, and using the column). "its own day" and "either" have nothing clear to point to. "Cutoff" is not explained, and the column that sets it (`placed_on`) is not named.
   - I understood it only after reading step 5 of the script.

2. **`docs/guide/replay-script.md:31`**, and `CHANGES.md:265`. **Stuck** (looked up in `CONTEXT.md`).
   - Quote: "such as when it needs a column of a Derived set, which was made after prepare."
   - `CONTEXT.md:210-213` says a Derived set holds "the columns explore read from other datasets by their **Links**".
   - So the guide first says that columns from another dataset are made again, then seems to say that they can't be. I could not tell which Derived sets are meant. A Period column may be the real example.

3. **`eda_helper/replay_functions.py:494`**, printed by the script. **Stuck.**
   - Quote: "Each Raw data file is the one the run read."
   - With `raw/readings.csv` changed, the next line was "Differs from the run: raw/readings.csv has changed since the run read it." With it deleted, the run still printed "Each Raw data file is the one the run read." and ended "Not reproduced: raw/readings.csv was not found".
   - The line speaks for one dataset's files but says "Each". It names no dataset, and by the code it prints once per dataset.

4. **`eda_helper/replay_script.py:183-188`**, step 5 of the script. **Reread.**
   - Quote: "Only rows known before the row's cutoff are read ... Where any of these is a date with no hour, a row of the cutoff's own day is read too."
   - "Rows" are the other dataset's and "the row" is the Target's, in one sentence.
   - The last sentence undoes the first, and I had to work out that it is an exception.

5. **`eda_helper/replay_script.py:189-190`**, step 5. **Reread.**
   - Quote: "`last_values` names each column added that is the last value of one there."
   - "one there" means a column of the other dataset. The call `{"heat": "readings_heat_last_by_depot_and_month"}` explained it better than the sentence. Nothing says which side is the old name.

6. **`eda_helper/replay_functions.py:531`**, printed. **Reread.**
   - Quote: "479 of 480 rows read a row of clean-readings-1."
   - I expected to learn whether that is good. It doesn't say what the one unmatched row gets (a missing value), or whether the run had the same count.

7. **`eda_helper/report_decided.py:143`**, the new section's note. **Reread.**
   - Quote: "Each dataset here isn't the Target's own. It gave Predictors to its rows."
   - "Each ... isn't" reads oddly. "It" is the other dataset and "its" is the Target's.

8. **The same section, its line for the link.** **Reread.**
   - Quote: "clean-readings-1, link used, by the person, row 20: Its rows are matched to the Target's by depot and month."
   - The heading promises "What was read". The line never names the Predictors read. I had to open the log's `parameters` to find `heat` and the five summaries.

9. **`eda_helper/steps_explore_run_log.py:341`**, the reason on `column_read` rows. **Reread.**
   - Quote: "It matches the rows of clean-readings-1 to the Target's rows."
   - True of `depot` and `month`. The same sentence is on `placed_on` and `read_at`, which match nothing: they say how late a row may be. I wondered whether dates had to be equal.

10. **Steps 2 and 4 of the script**, from `eda_helper/replay_script.py:168-172`. **Reread.**
    - Quote: "the run's Clean dataset is read instead."
    - The two comments are word for word the same, so I compared the calls to see what differed. Step 4's comment doesn't say it is the other dataset, and there are two Clean datasets.

11. **`CHANGES.md:273-276`**. **Reread.**
    - Quote: "The id of a name with a letter that isn't one of A to Z, accented or not, such as "π" or "ß", now ends in a number of its own."
    - I first took "accented or not" to mean that "é" gets a number too. "Id" is not explained (the name of a graph or table file?). The number is made of digits and the letters a to f, so I would not know it as one.

12. **`eda_helper/suite_tests.py:704-705`**, the note on Welch's ANOVA. **Reread.**
    - Quote: "A group holds one value, so its spread is 0 and Welch's ANOVA can't weigh it: it gives no p-value."
    - "Holds one value" could mean one row or many identical rows. It doesn't name the group or say what to read instead.

13. **`docs/guide/replay-script.md:11-13`**. **A moment.**
    - Quote: "it does the same for that one and matches the rows of the two as the run did, reading only what was known before each row's cutoff."
    - "Cutoff" is used with no meaning given. "Before the outcome was recorded" would have carried me.

14. **`eda_helper/replay_recipe.py:546`**, a reason for no script. **A moment.**
    - Quote: "doesn't hold it, so it was made after prepare"
    - It says where the column isn't, not what made it or whether I can do anything. The reason for data prepared before 0.6 (lines 490-492) does say what to do, and is clear.

15. **`eda_helper/replay_recipe.py:1047-1048`**, the packet README. **A moment.**
    - Quote: "If a Raw data file or a Cleaning script isn't found or can't be used, it starts from the Clean dataset made of it"
    - "Made of it" fits a Raw data file, not a Cleaning script.

16. **`eda_helper/run_log/actions.py:177-179`**. **A moment.**
    - Quote: "no column where it is of the rows themselves, such as their count"
    - The time since the last row also has no column, and I needed the log's row to see that.

**Read without a stop:** the changed rules in `copilot/28`, the message when a column is missing ("The file readings.csv has no column named "heat", which this script needs. So this makes the model again from the Clean dataset clean-readings-1 ..."), and the guide's paragraph on what happens when a file can't be used.

## Sentences that claim more than they show

- `docs/guide/replay-script.md:13`: "reading only what was known before each row's cutoff." Where a time is a date with no hour, rows of the cutoff's own day are read too, so some may be later than the outcome.
- `eda_helper/replay_script.py:183-184`: "so that nothing recorded after the outcome reaches the model". The same exception applies, and the comment states it two lines later.
- `eda_helper/replay_functions.py:494`: "Each Raw data file is the one the run read." It was printed while one Raw data file was changed or missing.

I found no new "significant" without a size, and no new sentence that claims a cause. The Report's pick line is careful: "Their intervals overlap, so this doesn't show that the first is the better model."

## The three costliest stops

1. **Stop 1**: the log's cutoff sentence. It is the only explanation the new Report section gives of how rows were read, and I could not parse it.
2. **Stop 2**: "a column of a Derived set". The guide and the glossary seem to contradict each other on whether columns from another dataset can be made again.
3. **Stop 3**: "Each Raw data file is the one the run read." It is printed beside a message that says the opposite, which made me doubt the script's other lines.

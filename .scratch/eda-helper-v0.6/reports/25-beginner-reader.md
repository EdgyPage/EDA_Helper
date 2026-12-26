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

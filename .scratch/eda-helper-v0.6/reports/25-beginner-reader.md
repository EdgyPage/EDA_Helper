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

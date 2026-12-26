# Beginner reader: ticket 24, the first Replay script

**What I read**
- The ticket's diff: `CHANGES.md`, `CONTEXT.md`, `docs/guide/replay-script.md`, the new docstrings and the Report's paragraph.
- The packet README and the script, both as generated for the ticket's own small test Study. The ticket says the example Study may get no script yet, so I did not read an example-data Report. I also did not reread the whole cheat sheet or every public docstring.
- I ran the script six ways: untouched, Raw data changed, Raw data gone, Raw data and Clean dataset gone, another numpy version in its record with a tampered score, and a wrong Study folder. Every run finished without a traceback.

**In short:** the untouched run was easy to follow. The README, `make_again` and a bare last line of "matches" told me what I needed. My stops are in the score table, the failure messages and a few helper functions.

"Script" below means the generated `order_value-shallow_tree-full.py`. Other files are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-24/`.

## Stops

### Running it and reading the result

1. **Score names. Stuck.** Printed table; script lines 66-93; names set in `eda_helper/replay_functions.py:524-532`.
   - Quoted: `large_miss_share`, `skill`, `skill_against_baseline`, `bias`, `p90_error`.
   - I expected the names the guide uses. The guide says "a median miss of 11.94 dollars" (`docs/guide/replay-script.md:34`), but the table says `median_error`.
   - Neither the script nor the guide entry defines any score. `bias` was the worst: I assumed the mean miss, and only the code shows it is the median miss. I also could not tell `skill` from `skill_against_baseline`.

2. **A wrong Study folder is reported as lost data. Stuck.** `eda_helper/replay_functions.py:285`.
   - I passed a folder that doesn't exist. It printed: "raw/orders.csv and the Clean dataset clean-orders-1 are gone, so the model and its scores couldn't be made again."
   - Nothing was gone. The message never names the folder it looked in or mentions the Study argument. Someone who copied the packet and forgot the argument, which the README warns about, would get the same message.

3. **The "difference" column. Reread.** `eda_helper/replay_functions.py:654-664`.
   - Quoted: "difference ... 2.4e+02" and "Largest difference, as a share of the published score: 3.9e+02".
   - I first read 2.4e+02 as 240 dollars. It means 240 times the published score. Only the line under the table says "share", and the header doesn't.
   - When the largest difference belongs to one row, the line doesn't say which.

4. **"22 of 54 scores differ". Reread.** `eda_helper/replay_functions.py:640`.
   - I counted 9 scores on 2 parts, so 18. The 54 includes both ends of every interval.
   - The 54 rows also bury the 18 that matter.

5. **The failing last line is a paragraph. Reread.** `eda_helper/replay_functions.py:640-647`.
   - Quoted: "doesn't match: 22 of 54 scores differ. median_error on Validation is 12.01952962 here and was published as 11.94023895. The table lists the others. raw/orders.csv has changed since the run read it."
   - The likeliest reason comes last, with nothing tying it to the mismatch.
   - "The table lists the others" is not quite so: the table lists all 54 and marks none as differing.

6. **No verdict word when it stops. A moment.** `eda_helper/replay_script.py:198-200`.
   - The guide gives three verdicts: "matches", "matches, but..." and "doesn't match". With the data gone, the last line is none of them. I expected something like "not reproduced".

7. **"carries on to the end". A moment.** `eda_helper/replay_script.py:123`; also `CONTEXT.md`, "It reports what differs and never refuses."
   - A missing column, a missing `rows.csv` or both data sources gone stops the analysis. It still prints the table, but "to the end" made me expect scores.

### README and the Report's paragraph

8. **"The run didn't run it." Reread.** `eda_helper/replay_recipe.py:304`.
   - "run" is both the noun and the verb. The Report's own sentence, "The Toolbox hasn't run it" (line 339), is clearer. Neither says why that matters: nobody has checked this script yet.

9. **The command may not show as code. A moment.** `eda_helper/replay_recipe.py:295, 309-311`.
   - The command is indented four spaces under a numbered item. By Markdown's rules that is ordinary text inside the item, not a code block. I read the raw file and did not render it.

10. **Which folder to run from. A moment.** `eda_helper/replay_script.py:116` against `eda_helper/replay_recipe.py:295`.
    - The script says `python order_value-shallow_tree-full.py`. The README says `python replay/order_value-shallow_tree-full.py`. Each is right from its own folder, but the script doesn't say which folder it means.

11. **Reasons for no script. Reread.** `eda_helper/replay_recipe.py:160, 163`. Read in the code; my run didn't print them.
    - "the Target's models read site, which was changed after it was read": changed by whom, and how? It sounds like my file was edited.
    - "the Target's models read the feature X": it doesn't say that the script can't make that kind of feature yet, so it doesn't sound like a reason.
    - If no model has a script, the paragraph never says what a Replay script is. That sentence prints only when there is one.

12. **"There is no Replay script, because..." A moment.** `eda_helper/replay_recipe.py:345`. Read in the code.
    - If one Clean dataset is old and another is new, this could follow a sentence naming a script that exists.

13. **"full" in `order_value-shallow_tree-full`. A moment.**
    - I guessed "all the Predictors". Nothing in the README or script says so.

### Inside the script

14. **`pooled_codes_of`. Stuck.** `eda_helper/replay_functions.py:371-398`.
    - Quoted: `if not features or not kept or counts[left].any(): pooled = len(kept)`.
    - The step's comment promises that rare levels are pooled into one. The code has two orderings, a special place for "(missing)" and this three-part condition. The docstring never says what `features` changes here. The reason, that the models pool another way once explore has made a Predictor, is only in `replay_recipe.py:236`, which the script's reader never sees.

15. **`quantiles_of`. Stuck.** `eda_helper/replay_functions.py:493-509`.
    - Quoted: `ends *= (drawn / ends[:, -1])[:, np.newaxis]`.
    - I expected `np.quantile`. The docstring says what it returns, but not why an ordinary quantile won't do (weights, and many resamples at once). I skipped the body and trusted it.

16. **Step 1, "too close to another part". Reread.** Script lines 131-132.
    - Close in what: time, value, the same customer? I guessed time.

17. **Step 9's settings. Reread.** Script lines 216-219.
    - Quoted: `unpooled=["distance_km_quantile_bins"], features=True, fewest_rows=100, most_levels=50`.
    - `features=True` sits beside a list of predictors and reads like a mistake. The comment explains pooling, but not the 100, the 50 or why one column is exempt.

18. **Step 10's settings. A moment.** Script lines 233-237.
    - Quoted: `leaf_rows=100, leaf_share=0.01, sample_rows=200000`.
    - The comment explains a tree well, but not these limits. I had to go to the function's docstring.

19. **"The seed makes the random draws the run's own." Reread.** Script line 244.
    - I think it means "the same seed gives the same random draws as the run".

20. **"the Target's usual miss". Reread.** `eda_helper/replay_functions.py:601`.
    - I took it for the median miss. The code uses `root_mean_squared_error`.

21. **`VERSIONS` lists 11 things. A moment.** Script lines 49-63.
    - I expected all 11 to be compared. Only Python and three packages are.

### Guide

22. **"Its effect size, and how to read it". A moment.** `docs/guide/replay-script.md:32`.
    - A script has no effect size. I took it for a fixed heading.

I looked up one word in `CONTEXT.md`: Unit key.

## Sentences that claim more than their numbers show

- **"The Raw data and the software versions are the run's own."** (`replay_functions.py:291`) Only Python, numpy, pandas and scikit-learn were compared. scipy, statsmodels, the matrix library, the processor and the system are in the script's own record and were not checked.
- **"raw/orders.csv and the Clean dataset clean-orders-1 are gone"** (`replay_functions.py:285`) The script knows only that they aren't in the folder it looked in.
- **"from the Raw data to the last score"** (README, `replay_recipe.py:303`), and in the guide **"A match means that the Report's scores follow from the data by the steps in the script."** (line 46) The script takes some of the run's choices as given: the Split from `rows.csv`, the threshold level "Medium", the number of bins and the list of Predictors. The guide names only the prediction interval and the model search as left out.

I found no causal claim and no "significant" without a size. The guide's "the script can't say which difference moved the score" (lines 41-42) is well put.

## The three costliest stops

1. **Stop 1:** the score names are defined nowhere in the script or guide entry, and don't match the guide's "median miss".
2. **Stop 2:** a wrong or forgotten Study folder is reported as lost data.
3. **Stop 14:** `pooled_codes_of` can't be followed without a reason that is only in the Toolbox.

# Beginner reader: ticket 23, weights anyone can open

**What I read:** the diff from 5434479a, all of `eda_helper/model_weights.py`, the changed docstrings, the `CHANGES.md` entry, and the Copilot and glossary text on saved models and Model cards. I also wrote the two files for three models (log-OLS, kNN, gradient boosting) to the scratchpad and opened them. The diff changes no Report sentence, Statistics guide entry, Copilot text or notebook text. I did not run a whole Workflow or its Report. All paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-23/`.

## Likely bug found while looking up "weights" (from reading the code, not reproduced in a run)

The Model card already has a top-level `weights` key, and the runner now overwrites it.

- `eda_helper/model_cards.py:340` writes `"weights": {"column": design["weights"], "class_balance": ...}`, merged into the card at line 235.
- `eda_helper/run.py:685` then runs `card.data["weights"] = weights`. That replaces it with the file hashes, or with `{}` for a model that has no weights.
- `eda_helper/report_explore_cards.py:118` still reads `data.get("weights", {}).get("class_balance", "none")`, so it would now always get "none" for a saved fit.
- **Effect on the Report:** for a kNN fitted on oversampled rows, "(its Training rows and those class balancing added)" would become "(its Training rows)". That sentence would then be wrong.
- **Effect on the card:** `weights.column` and `weights.class_balance` are lost. The same facts do remain under `design` and `choices`.
- The new tests assert that `card["weights"]` equals the hashes exactly, so they lock the overwrite in.
- A separate key, such as `weight_files`, would fix this and stops 1 and 2 below.

## Stops

**1. `CHANGES.md:47`: "Their hashes are on the Model card, under `weights`."** Stuck.
- I expected `weights` to mean row weights or class weights, as it does elsewhere: `suite.fit_weights`, `class_balance` "weights", and the Split's stratum weights.
- Here it holds file hashes. `CONTEXT.md` has no entry for a model's weights, so looking it up did not help.

**2. `eda_helper/model_weights.py:1`: "A fitted model's weights as two files"**, and `run.py:665`, "its weights beside it". A reread.
- A regression has coefficients, so I did not know what "weights" were for a tree or kNN. The next sentence helps ("the model's numbers as plain arrays").
- The `CHANGES.md` entry never says that the two files are "the weights". The word first appears there as a card key.

**3. `CHANGES.md:46`: "The code for it is in `eda_helper/model_weights.py`"**. Stuck.
- I expected to be told what to call. The file has about 60 functions and no usage example.
- I had to work out this path myself: read the JSON, call `predicting_code_of(facts)`, save or `exec` the text it returns, then call `predict(arrays, facts, columns)`.
- The heading says "open without the Toolbox", yet the code is inside the Toolbox and that module imports scikit-learn. Only the copied text needs numpy alone, and the entry does not say so.
- A four-line example in the module docstring, or a line saying a later script will do this, would clear it up.

**4. `CHANGES.md:45-46`: "for rows already prepared as the model's were: missing numbers filled and rare levels pooled"**. Stuck.
- I did not know where to find the fill values or which levels were pooled. They are on the Model card, in each Predictor's entry, but neither this entry nor the JSON file says so.
- Transformed Predictors (Box-Cox, logs) and made features also have to be prepared first, and the sentence does not mention them.

**5. `model_weights.py:68`: "{name} has missing values. Fill them as the model's rows were filled, or leave those rows out."** A reread.
- The problem is clear, but not the fill value or where it is. Adding "its Model card gives the fill" would finish it.

**6. `model_weights.py:83`: "{name} has the level {...}, which the model doesn't know. Give a rare level the name the model pooled it into."** A reread.
- I did not know that name. It is usually "Other", or "Other (pooled)", and it is in the JSON file's `levels`.
- A level that is new rather than rare gets no advice. A misspelling would get the same message.

**7. `model_weights.py:59-61`: "`columns` holds each Predictor by name, a measure's numbers or a category's levels as text."** A reread.
- This is the only description of the third argument, and it is a comment. `predicting_code_of`'s docstring (lines 544-547) names `predict(arrays, facts, columns)` without saying what the three are.
- I would have passed a DataFrame.

**8. `model_weights.py:9-22`, the list of forms.** A reread for each of these:
- "put through the model's link": "link" is not explained until line 126.
- "the sigmoids that turn its scores into chances": I did not know "sigmoid" or why each fold has one.
- "kernel columns" and "cut points": I know these only by name.
- The list says what each form is, but not that a reader can skip it because `predicting_code_of` picks the right one. That one sentence would save the study.

**9. `model_weights.py:627-628`: "Smearing multiplies the exponential, so its log joins the constant."** A reread.
- The saved `intercept` for log-OLS therefore differs from the constant on the Model card, which lists `smearing` separately. Someone comparing the two would think one is wrong. Only this private docstring explains it.

**10. The JSON file itself, for kNN.** A moment.
- `"settings": {"neighbours": 25, "rows": 20000}` is followed by a second `"neighbours": 25`. I wondered whether they could differ.
- `"rows": 20000` reads like the rows used, but the file held 1,176. It is a limit.
- The `.npz` holds coefficients with no names. Their order (measures, then each level but the first, in Predictor order) is stated only in `design_columns_of`'s docstring.

**11. `CHANGES.md:46-47`: "and gives no interval or decision."** A moment.
- "Decision" is a Toolbox word for my answer to a Proposal. Here it means the yes/no from the model's decision rule.

**12. `eda_helper/records.py:297-298`: "the rows it was fitted on and scored on, which its weights are written with, or None for cox, which reads none."** A reread.
- cox does read rows. `write_weights` puts it better: "reads a follow-up instead".

**13. `copilot/10-a-run-s-models-afterwards.md` R3 and `copilot/19-a-model-card.md` R1 (unchanged).** A moment.
- R3 says a saved model can run code when loaded, and does not mention the new files that avoid this.
- R1 explains `sha256` but not the card's new `weights`. If I asked Copilot about either, it would have nothing to go on.

The kNN search functions (lines 327-462) are hard to follow, but a user has no need to read them, so I did not count them.

## Sentences that claim more than they show

- `CHANGES.md:45`: **"From the two, numpy alone can give the same predictions as the Toolbox's model"**. The tests hold numbers to 1 part in 1,000,000, and classes exactly. The ticket also says that kNN with over 15 design columns could pick a different tied row on another computer. "The same to within 1 part in 1,000,000", with the kNN exception, is what was shown.
- `CHANGES.md:41`: **"Saved models open without the Toolbox."** The saved model (`.pkl`) still needs it. The two new files beside it are what open without it.
- `model_weights.py:450`: **"So the distances are worked out as scikit-learn works them out"**. This is shown for two scikit-learn versions on Windows, not in general.

No sentence claims a cause or a significance.

## The three most costly stops

1. **Stop 3:** the entry says numpy alone can predict, but gives no way to do it: no function named and no example.
2. **Stop 1:** `weights` on the Model card means file hashes, where the same key already meant row and class weights. It also appears to overwrite that record.
3. **Stop 4:** rows must be "already prepared as the model's were", with nothing on where the fills, pooled levels and transforms are listed.

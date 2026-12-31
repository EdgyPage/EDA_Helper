BEGINNER READER: ticket 31, raw statistics and Replay

Root for all paths: `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v07-31`

**What I read**
- The user-facing diff: `CHANGES.md`, the `statistics_kept` entry of the log dictionary, the packet README text, the `run_log` readers, the `raw_statistics` docstrings and refusals, the Replay text and the predictions table's caption.
- Real output, not a run of my own: the packet of an explore run on the order Study that a test run had already written today. It has a `run-log.csv` of 2,064 rows, 502 of them `statistics_kept`; the `kept-predictions` tables; a Replay script and its functions file. It may predate the last review fixes.
- Not read: the full cheat sheet, a Workflow notebook, and the Statistics guide from end to end. In `guide.html` only the hash line changed. No file under `docs/` or `copilot/` changed.

## Stops

**1. Stuck. `eda_helper/run_log/actions.py:689`**
> "measures": "each measure worked out from these rows, weighted where they are, by its name; empty where it has no value."
- I expected each name to be explained. This file is where I am sent for the meaning, and it explains none of them.
- For a number Target I met `mean_error` 7.71 and `bias` -1.515 in the same row (fit 8, Training). I took them for the same thing, so opposite signs looked like a bug.
- `bias` is the median miss and `mean_error` the mean one, both actual less predicted. I found that only in `replay_functions.py:1998` and the `raw_statistics.statistics_of` docstring.
- `calibration` (0.0096), `brier` and `p90_error` are also unexplained here. `calibration` could be a slope, an error or a p-value. It is "the share of a class less its mean chance".
- Suggestion: one line for each measure that isn't a Green Belt word, and "bias, the median of actual less predicted; mean_error, its mean".

**2. Stuck. `eda_helper/run_log/actions.py:666-667`**
> "population": "the id of the branch whose rows they are among"
> "route": "the id of the branch that served the rows; empty for all of them"
- I read "population" as the statistical one. "They" has no clear noun, and I couldn't tell how a population differs from a route when both hold a branch id.
- Neither "population" (in this sense) nor "route" is a `CONTEXT.md` entry. I looked up Branch and Set of fits, which counts as one lookup.
- In the real log, each Target's set has two rows with the same numbers: 452 (`route` empty) and 453 (`route` `order_value-branch-1`). I compared them field by field to find the difference. Nothing says that they are always equal while a search has one branch.
- Suggestion: say so in `meaning`: "Today a search has one branch, so the two rows of a set are the same."

**3. Stuck. `eda_helper/replay_script.py:825`, printed in every model's functions file**
> "# The counts and sums behind those scores, by part. `raw_totals_of`, below, says what each is."
- The first block under it is `rows`, with `eligible`, `excluded`, `incomplete`, `not_in_sample` and `scored_weight`. `raw_totals_of` explains none of these. It covers only the entries under `raw` and `weighted`.
- The reasons are explained only in `run-log-actions.csv`, which this comment doesn't name.
- The script also never checks `eligible`, `predicted` or `excluded`. A person can't tell that from the file unless they read the docstring of `raw_differences_of`.
- Suggestion: point to `run-log-actions.csv` for `rows`, and say that only `scored` and `scored_weight` are compared.

**4. A reread, twice. `eda_helper/run_log/actions.py:673-678`**
> "how many rows of the part could be scored (eligible), were (scored), and had a prediction (predicted); and the rest, each under one reason (excluded): no_target, no known outcome; incomplete, ..."
- One sentence defines eight names, with the name after its meaning in the first half and before it in the second.
- "Could be scored (eligible)" is contradicted by the data. Fit 8 on Training has 541 eligible, and 18 of those have no known outcome, so they couldn't be scored. Eligible seems to mean every row of the part that wasn't marked to be left out.
- `not_in_sample: 299` on Training made me think that the model was fitted on 212 rows. It is the scoring that read a sample.

**5. A reread. `eda_helper/run_log/actions.py:693`**
> "how to draw a measure's interval again: whole Units, resamples times, from this seed, at this confidence level"
- I expected the interval, or the name of a function that gives it. The entry doesn't say that the ends are left out on purpose, or that the published scores' intervals are in `model_scored`.
- I don't know what I would run to "draw it again".

**6. A reread. `eda_helper/run_log/actions.py:659-661`**
> "Any other fit's are made again from its own row, model_tried."
- "Are made again" reads as if the Toolbox does it. It means that somebody could, and no function or script is named.
- `run_log/statistics.py:3` has the same wording: "Every other fit is made again from its row of the register".

**7. A reread. `eda_helper/run_log/actions.py:680-686` (`raw`)**
- `log_loss` is a sum here (64.7) and a mean in `measures` (0.307), under one name in one row. The entry says "summed", but I noticed only after the two numbers disagreed.
- `squared_error` in `raw` becomes `brier` in `measures` for classes, and `mean_squared_error` for a number. Nothing links them.

**8. A reread. `eda_helper/replay_functions.py:2257-2258`, a printed difference**
> "On Validation, error (raw) is 239.4 here and was published as ..."
- "(raw)", "(weighted)" and "(rows)" are dictionary keys, so a line can read "scored (rows) is 211". For classes, `matrix (raw) is [[183.0, 2.0], [26.0, 0.0]]` doesn't say which side is actual.
- Suggestion: "the summed error, each row counted once" and "the number of rows scored".

**9. A reread. `eda_helper/run_log/statistics.py:28` and `eda_helper/raw_statistics.py:141`**
- Both functions are called `statistics_of`. One reads a log and the other takes outcomes and predictions. `CHANGES.md` names only the first, so I opened the wrong one first.
- Neither has a `>>>` example, and nor does `kept_predictions_of`. For `kept_predictions_of(packet, target)` I guessed that `packet` is the `packet` folder inside the run or Report folder. Its docstring says "the run's folder `packet`", which can also be read as the run's folder.

**10. A moment. `CHANGES.md:71-72`**
> "for Validation in `table/kept-predictions-<target>.csv`"
- The file is at `packet/table/...`. The sentence does open with "The Data packet holds", so this held me only briefly.

**11. A moment. The predictions table**
- Its columns are `fit-8`, while the files and the log's `model` column say `model-8`. I checked that they are the same number.
- `weight` is 1.0 in every row I saw, so `raw` and `weighted` repeat each other. I wondered whether I had set weights.

**12. A moment. Reason sentences in the log**
> "The set served these validation rows of order_value-set-1."
- This reads as if the rows belong to the set. "The set order_value-set-1 served these Validation rows" is plainer. "Validation" has a capital elsewhere.

**13. A moment. `eda_helper/raw_statistics.py:767`, a refusal**
> 'No fit is given for the branch "...", which served some rows.'
- It says what is wrong but not what to do. The other new refusals, in `partitioned_statistics_of` and `kept_predictions_of`, both say what to give.

**Clear at first reading**
- The interval coverage reasons, the "No row scored is predicted as yes." family of reasons, the refusal for a missing Target's predictions, and the caption of the predictions table.

## Sentences that claim more than their numbers show

1. `eda_helper/replay_script.py:511`, in every Replay script:
   > "The scores below are made of these."
   - Not all are. The scores for a number include the median error, the p90 error and `bias`, and for classes the AUC. None of these can be worked out from the sums or the matrix, and `raw_statistics.py:123` says as much ("It needs each row's own prediction, and these are totals.").
   - Better: "Some of the scores below, such as the mean absolute error, are made of these."

2. `CHANGES.md:74`:
   > "A Replay script works out those counts and sums again, and names each that differs."
   - "Those" points back to everything in the `statistics_kept` bullet. The script leaves out Training, the rows left out and their reasons, the set's rows, and the decision made from error costs. A person would take a clean result as covering all of them.
   - Better: "...on Validation and Confirmation, and names each that differs. It doesn't check the rows left out."

3. `CHANGES.md:64-65`:
   > "The run log holds the counts and sums behind each score ... for every fit, on each part it was scored on"
   - A time-to-event Target has none. `CHANGES.md` doesn't say so, and nor does the `statistics_kept` entry. Only the refusal in `kept_predictions_of` and one module docstring do.

4. Packet README, from `eda_helper/run_log/actions.py:148` (unchanged text, but the packet around it has changed):
   > "The log holds no row of the data."
   - This is true of the log. But the packet now holds `kept-predictions-*.csv`, with each row's actual value and predictions, and the README I read never names it. The sentence is the README's only sharing advice about data, so I would have sent the folder.
   - The warning is in `CHANGES.md:73` and in the table's caption only. The README should carry it.
   - `copilot/36-the-files-behind-a-report.md` R10 says that tables "can hold levels and numbers", which now understates it.

I found no causal claim and no "significant" without a size in the changed text.

## The three stops that cost the most

1. **`measures` names with no meaning** (`actions.py:689`), above all `bias` beside `mean_error` with opposite signs.
2. **`population` and `route`** (`actions.py:666-667`), with a set's two identical rows and no word on why.
3. **`RAW_STATISTICS` in the Replay functions file** (`replay_script.py:825`), whose comment points to a function that doesn't explain the first block, and which doesn't say what is left unchecked.

Outside those three, the one I would fix first is the packet README's silence about the prediction files, since it bears on what a person shares.

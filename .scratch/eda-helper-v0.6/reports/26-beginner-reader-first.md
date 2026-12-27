# Beginner reader: ticket 26, a script that predicts new rows

**What I read.** The diff's user-facing text: the `CHANGES.md` entry, `CONTEXT.md`, the guide entry `docs/guide/replay-script.md`, the packet's `README.md`, the Report's sentences, the generated scripts, their printouts and refusals.

**What I ran.** I ran the ticket's own small test Study (1,500 synthetic orders, 9 models) in a scratch folder. I then ran 5 of its predicting scripts on ordinary and odd new files. I did not run a Workflow notebook by hand. I also did not see a printout for a Cleaning script, a skewed Target, a time until an event, or interval widths by group; for those I read only the source text. I edited nothing in the repo.

Paths are relative to `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-26`. "Printout" means what a script put on the screen or in `uncertain_because`.

## What worked without a stop

- The README's three steps got me from nothing to a predictions file on the first try.
- These refusals were clear at once: an empty file, a file not found, writing over the new rows, and weights not found (it names the file and where to copy it from).
- "weight_kg 'heavy', which can't be read as a number" was clear at once.

## Stops

### Stuck

**1. A new level: am I getting a prediction or not?**
- `docs/guide/replay-script.md:65`: "a level that no Training row held, which it reads as the run's pooled level, where there is one". Also README (`eda_helper/predict_script.py:1226`): "A new level, a missing value, a column that isn't there or another version is counted on the screen, and the script carries on."
- I expected a prediction with a warning. The row with site "south" got none, in both the straight-line model and the tree.
- The cell said: "level 'south' of site, which no Training row held | no prediction, since site has no value the model can read". But site has a value, "south", so the second half reads as false.
- "Pooled level" is explained nowhere on this page, and nothing says how to tell whether my model has one. The script's step 10 explains it better ("the one the run pooled its rare levels into").
- Suggestion: "no prediction, since the model has no way to read the level 'south' of site". In the README, say that a new level often means no prediction.

**2. "with its interval": an interval at what level?**
- README (`predict_script.py:1222`): "then `prediction` with the two ends of its interval". Script step 12 (`predict_script.py:164`): "Its half width is the one that held the share of the Validation rows the run was asked for."
- I expected "90% interval". I searched the script, printout and README and found no number. It was in `run.json`, as `"coverage": 0.9`.
- I reread step 12 three times. "Held the share ... the run was asked for" doesn't say what held what.
- Suggestion: put the number in the printout, the README and step 12, such as "wide enough to hold 90% of the Validation rows".

**3. Five of six ordinary rows got no prediction from the model that reads earlier orders.**
- Printout, `fuel_cost-ols-full`: "5 rows with no prediction, since amount_rolling_7d has no value the model can read."
- I expected the script to find the earlier orders, or to say it couldn't. It did read the Study. These customers simply had no order in the 7 days before.
- The message doesn't say that, and "can't read" sent me looking for a broken file. The clue was another line, "amount_rolling_7d_count 0.0, below every Training row's (1)".
- The same row says "amount_lag filled with 302.05", so one gap is filled and the next is fatal, with no reason given.
- Suggestion: "no prediction, since customer_id C085 has no earlier amount in the 7 days before". In the README, say that such a model predicts only rows with recent history.

### A reread

**4. Names I never typed, in the column meant to explain my row.**
- Printout: "priority_at_or_above", "priority_ordered_code -1.0, below every Training row's (0)", "site_frequency 0.0, below every Training row's (109)", "weight_kg_quantile_bins has no value the model can read".
- One cause produced many reasons. Dropping `priority` gave five separate reasons on every row, and I had to work out that they were all the same missing column. "-1.0" looks like a real measurement but is a code for "missing".
- Suggestion: give only the reason about my own column, and leave out what follows from it.

**5. Reasons in no useful order.**
- In the same cells, "no prediction" can come third or last, after notes that don't matter. I wanted it first, since it decides whether I can use the row.

**6. "What was unusual" on rows that aren't unusual.**
- Printout: "6 rows with order_date_week_of_year below every Training row's."
- These are the Study's own first orders, from 1 to 3 January. I checked `rows.csv`: Training happens to start on 6 January, so week 1 was never in it. I couldn't have learned that from the message.
- It also made `uncertain_because` non-empty on every row, so I couldn't filter for the rows that matter.

**7. `uncertain_because`, or "what was unusual"?**
- `docs/guide/replay-script.md:61`: "in the last column, `uncertain_because`"; everywhere else the text says "what was unusual about the row".
- The name promises a reason the prediction is less certain. But the cell also holds "no prediction", and the interval doesn't widen when the cell is filled (see claim A).

**8. "distance_km missing | distance_km filled with 51.017, its Training median".**
- I read this twice to see whether it was one event or two, and the screen counts it as two lines. One phrase would do: "distance_km missing, so filled with 51.017, the Training median".

**9. Order and grammar of the counts.**
- "1 row with no prediction, since site has no value the model can read" sits under the heading "What was unusual (the column uncertain_because says it of each row)". "Says it of each row" took a second read.
- "8 rows with distance_km filled ..." and "8 rows with no prediction ..." list causes and results together. I first tried to add them up to the number of rows with no prediction.

**10. Which of the scripts do I run?**
- README: "run the script of the model you want", followed by three commands. The first is `fuel_cost-baseline-full-predict.py`.
- The Report's example is also a baseline: "for 9 of 9 models, such as predict/fuel_cost-baseline-full-predict.py".
- A baseline gives every row the same number (mine was 358.915 throughout), so it's the least useful one to copy. The printout doesn't say so either.
- Suggestion: name the model the Report picked, or say where the Report names it.

**11. "copy the two weights files its first step names".**
- README (`predict_script.py:1231`) and the script's opening. The first step reads `files=SAVED["files"]` and names no files. They are listed in the functions file, the one I'm told I can skip.
- The refusal names one of the two: "The file ols-full.npz ... was not found". The other, `ols-full.json`, I had to guess.

**12. Moving the script when it needs the Study.**
- README: "the script needs this packet and the Study too." The script's opening: "If it needs the Study's own rows and you moved it, name the Study's folder too, last."
- The opening leaves out the packet, and there's no example command. The Replay script's README part has one.
- I copied the script and weights alone and got: "rows.csv isn't in the Data packet, so this script can't tell which rows the model was fitted on. What a row's earlier rows held is missing." There was no Data packet there, and it didn't say what to do.
- All 6 rows then had no prediction. README line 1233, "Without them those values are missing, and it says so", didn't prepare me for that.

**13. "a missing value ... Where the run filled that column's gaps, it fills them with the same value".**
- `docs/guide/replay-script.md:63-64`. "The same value" as what? I took it as the previous row's value at first. Suggestion: "the value the run used, such as the Training median".

**14. "It stops only where it can't read the new file, any column the model needs, or the weights."**
- `docs/guide/replay-script.md:71`. I read this as "stops if any one needed column can't be read", which contradicts the list above it. It means "none of the columns the model needs".

**15. "-predict.py" twice over.**
- The script is `order_value-ols-full-predict.py`; its partner is `order_value__ols__full__predict_functions.py`. The change from hyphens to double underscores made me check that they belonged together.

**16. The guide entry covers two scripts under one title.**
- `docs/guide/replay-script.md:1`: "The Replay script". From line 74 on, "the script" means the Replay script only, unsaid: "Read the last line, the verdict".
- "What it can't tell you" ends "It leaves out the prediction interval", just after I had read that the script writes one.
- The entry never says how to read a predictions file or what the interval doesn't promise.

### A moment

**17.** `CHANGES.md:271-281` is one 11-line paragraph. The sentence I needed, "Where a Predictor needs a Unit's earlier rows or its group's", stopped me at "its group's".

**18.** Script steps, `leave_own_unit_out` (`predict_script.py:108`): "Take the rows of the row's own Unit, such as its customer, out of that mean Target where the run's Training rows hold the Unit". "Rows of the row's own" needed a slow second pass.

**19.** Script step 10: "A number outside the range of the Training rows' (`ranges`) is noted". The apostrophe after "rows" has nothing following it.

**20.** `predict_script.py:869`, the Report and README reason "its skewed Target needs two fitted lines, which the run doesn't have". I couldn't tell whether something went wrong or what I could do about it.

**21.** `predict_script.py:1275`, on each Model card: "replay/X.py makes it and its scores again and predict/X-predict.py predicts new rows". Two "and"s in one run; a comma or two sentences would fix it.

**22.** Predictions print to 14 decimals: "375.77679694533003". It looks far more exact than an interval 40 wide.

## Sentences that claim more than their numbers show

- **A. An interval on a row far outside the data.** With `distance_km` 900 (Training's highest is 85.457), the script wrote prediction 2413.5, interval 2393.6 to 2433.5. That is the same width, 19.9 either side, as any ordinary row. The cell says only "above every Training row's (85.457)". Nothing says that the interval can't be trusted there. This is the one most likely to mislead someone.
- **B.** `predict_script.py:164`: "Its half width is the one that held the share of the Validation rows the run was asked for." This is true of the Validation rows. No text says that new rows may fall outside more often.
- **C.** README: "A new level, a missing value, a column that isn't there ... is counted on the screen, and the script carries on." In my runs, "carries on" included 0 of 8 rows predicted.
- **D.** `predict_script.py:159`: "the model never saw its like". The script checks only whether each number is inside the lowest and highest Training value. A value inside the range, or an unusual mix of values, can be just as new and gets no note.
- **E.** Script opening: "It needs Python, numpy and pandas, and no EDA Helper." The opening of the `fuel_cost` script doesn't say that this one also needs the Study; it leaves it at "If it needs the Study's own rows".

I found no causal claim and no bare "significant" in the new text.

## The three stops that cost the most

1. **Stop 3:** five of six ordinary rows with no prediction, blamed on a column "the model can't read" when the customer just had no order in the last 7 days.
2. **Stop 1:** a new level is said to be read as a pooled level and "carried on" from, but the row gets no prediction and a message that its site "has no value".
3. **Stop 2:** no text says what level the interval is at (90% here). Claim A makes it worse, since the interval is just as narrow where the model is guessing.

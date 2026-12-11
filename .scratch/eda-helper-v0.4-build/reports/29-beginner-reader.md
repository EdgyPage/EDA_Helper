Beginner-reader report: build ticket 29, its worktree, diff against 25537de

**What a user sees in this diff:** one docstring bullet. It is in `FittedModel.predict` in `eda_helper/predictions.py`, lines 118-120. The other changes are in `model_cards.py`: `pointwise_feature_columns`, `tfidf_scores_of`, `replay_fits_of` and `_word_columns`. `model_cards` is not one of the 14 names in `eda_helper/__init__.py`, so a user never reads those. Nothing in this diff changes a refusal, printout, Report sentence, guide entry or Copilot file.

I could not see the new bullet work. The Toolbox does not save cox yet, and the ticket's Comments say so. So `run.model("signup_date to churn_date", "cox")` still stops with `predictions.py:306` "This run has no saved models for {target}. Start a new explore run to fit and save its models." Because of that I read the cox card and table from the tests (`tests/toolbox/test_predictions_time_text_place.py`) and from `docs/guide/cox.md`, not from a Report.

## Stops

1. **The bullet promises output that doesn't exist yet.** `predictions.py:118` "- for a time-to-event Target, `share_without_event_<days>_days` at each horizon of the run". I expected to load cox and predict. The refusal at `predictions.py:306` tells me to "Start a new explore run to fit and save its models", and that wouldn't help either. Held me: stuck. The ticket knows and keeps it open, so this is a merge gate, not a wording fix.

2. **"by then": counted from when?** `predictions.py:119-120` "the predicted share of Units like this row still without the event by then". I first read "by 30 days" as 30 days from today. The guide's `cox.md` ("Going further") and the glossary's Time to event (`CONTEXT.md:267`, "from its start") show it is counted from each Unit's start, e.g. `signup_date`. It is also not conditional on the Unit having already gone without the event for some time. So a customer who signed up 200 days ago gets the share from signup, not "the chance they churn in the next 30 days". That misreading is easy to make and costly. Held me: stuck, until I read the guide and CONTEXT.md (one CONTEXT.md stop).

3. **"each horizon of the run (30, 90 and 365 days)".** "of the run" suggests I can set the horizons in the Run file. The code has them fixed (`survival.py:28 HORIZON_DAYS = (30, 90, 365)`). I searched the code to find out which. Held me: a reread.

4. **Which other columns does a time-to-event table get?** The bullets around 118 cover only number Targets (`prediction`, `prediction_interval_low/high`) or Targets of classes (`chance_<class>`, `prediction_set`, `decision`). I had to infer the cox table has no `prediction` column, no interval and no set. The tests (line 236) show it does have `uncertain_because` and blank shares for an unreadable Predictor; the docstring doesn't say so. I also can't tell whether there is any interval around a share. Held me: a reread.

5. **What scale is a share on?** `share_without_event_30_days`: 0 to 1, or a percent? The guide's example says "78% predicted"; the tests use values between 0 and 1. Held me: a moment.

6. **"Units like this row".** Why say "Units" when the table has rows? The guide's data rules say "one row per Unit", which resolves it. Held me: a moment.

7. **What must the new Raw file hold for a time-to-event Target?** The tests drop `churn_date` and keep `signup_date`. The docstring never says whether the start or end date columns must, may or must not be there. Held me: a moment, but a user will hit it in their first predict.

8. **What name do I pass as `target`?** This is in `run.py:350`, next to the diff but not in it: `target` is shown only as "such as "delivery_days"". A time-to-event Target's name ("signup_date to churn_date", from `target_name`) is not documented, so I couldn't tell how to load cox. Held me: stuck, until I read the tests.

9. **The cox card is not described yet.** The `card` docstring at `predictions.py:165-172` covers "a model with a formula (such as OLS or Logit)" and says the card holds "its link function". The tests expect cox's card to hold `formula`, each coefficient's `centre`, `first_levels` and `baseline` shares. The docstring mentions none of these, and doesn't say cox's coefficients are log hazard ratios, not hazard ratios. `__str__` (line 85-86) prints "Link function: {card['link']}" whenever there is a `formula`; whether cox's card carries a `link` key is undefined. Held me: a reread. This is for when cox saves.

## Sentences that claim more than their numbers show

- `predictions.py:120` "which can only fall as the horizon grows". The tests check `<= 0`, so shares can also stay equal. "never rises" would be exact.
- `predictions.py:119` "the predicted share of Units like this row still without the event by then". It reads as a plain forecast for this Unit. It holds only under the model's proportional-hazards assumption, which the run may have warned against. The bullet doesn't say it is counted from the Unit's start, not from now.
- `docs/guide/cox.md` (unchanged here), "south's customers churn at 2.0 times north's rate at any moment". "at any moment" reads as certain, and it is exactly the proportional-hazards assumption the same entry says may fail.

## Three costliest stops

1. Stop 2: "by then" is counted from each Unit's start, not from today. This misreading gives wrong decisions on live customers.
2. Stop 1: the docstring documents cox columns that the code can't produce yet, and the refusal sends the user on a useless re-run.
3. Stop 8, with stop 7: there is no stated way to name a time-to-event Target in `run.model`, and no word on which date columns the new file needs, so a user can't get to the new columns at all without reading tests.

Once cox saves, its Model card, printout and Report cards part need a fresh reading.

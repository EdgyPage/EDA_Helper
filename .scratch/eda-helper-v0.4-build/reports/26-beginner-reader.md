Beginner reader on ticket 26 (Cox in explore's models). Worktree: its worktree, diff against 9c5f590.

To see the Report, I ran the ticket's churn walk (`tests/toolbox/test_steps_explore_time_to_event.py -k models_part`, with basetemp in my scratchpad). That run uses 20 resamples. I read the explore Report's Models, Model cards and Segments parts at <scratchpad>/bt/popen-gw0/churn0/study/run-explore-churn-1/report.html. I edited nothing.

## Stops

1. **Report, Model cards part** (`eda_helper/report_explore_cards.py:45`): "No model was fitted, so there is no Model card."
   - The part just above it says "cox (full) orders the Validation Units' events best, at a Harrell's C of 0.6459".
   - I expected a cox card, or a sentence saying a time-to-event model has no card. As written, the Report contradicts itself.
   - This line is outside the diff, but the ticket is what makes it untrue. **Stuck**: I could not tell whether cox ran.

2. **`docs/guide/cox.md`, What it is**: "With several Predictors, it gives each Unit a risk: how much higher its hazard is than that of a Unit at each Predictor's mean."
   - Going further then says "a Unit's risk is the sum of each term times its b ... its hazard ratio, the exponential of its risk."
   - So "risk" is first a ratio ("how much higher"), then the log of one. The Report's opening also says the baseline "gives each Unit the same risk", but that risk is 0, not 1.
   - **Reread, then stuck** on which one the leaderboard ranks.

3. **Report, horizon calibration sentence** (`report_explore_models.py`, `_horizons_sentence`): "at 30 days, 93.6% predicted against 91.1% observed (95.0% band 88.5% to 93.1%); ... A prediction inside the band is as near as these Units can show."
   - At 30 days, 93.6% is outside the band, but the sentence never says so. I had to check each horizon by hand.
   - The table also shows the baseline's predictions (93.4 / 82.0 / 46.5) almost equal to cox's (93.6 / 82.2 / 46.4), and the baseline is also outside the band at 30 days. Nothing says that a mean share can't separate cox from the baseline.
   - So I couldn't tell what calibration adds here. **Stuck.**

4. **`docs/guide/cox.md`, Going further**: "a baseline hazard, the same for every Unit and left unestimated" (existing text), then the new "The baseline's share comes from Breslow's estimate of the hazard summed up to that day".
   - First the baseline hazard is unestimated, then it is estimated.
   - "Baseline" here also means the baseline hazard, not the baseline model (Kaplan-Meier) that the Report sets cox against. Two meanings of one word sit in one entry.
   - **Reread.**

5. **`rules.json`, the cox row's purpose**: "How long until the event, each Unit's hazard read from its Predictors and ranked by Harrell's C."
   - `cox.md` says a hazard ratio "says how much faster, not how many days sooner". "How long until the event" therefore reads as a prediction of days that cox doesn't make.
   - Harrell's C scores a ranking; it doesn't rank anything.
   - **Reread.**

6. **Report, Models opening** (`TIME_TO_EVENT_OPENING`): "Harrell's C, the share of pairs of Units whose order of events the model's risk gets right".
   - I asked which pairs, since censored Units have no event time. The concordance entry answers it: only pairs where the shorter time ended in the event.
   - **A moment**, resolved by the guide link.

7. **Report, Models part**: I expected cox's hazard ratios to be shown somewhere.
   - `cox.md` opens with "The model gives one number, the hazard ratio", but the models part shows only C and calibration. Nothing says where the multi-Predictor hazard ratios are, or that they aren't shown.
   - **A moment.**

8. **Report, Leads part** (`TIME_TO_EVENT_LEADS`): "...rather than missing by an amount, so it has none: its Segments say how long until the event happens in each."
   - "It" could be the Target or the model. I worked out it means the Target has no Leads.
   - **A moment.**

9. **Refusal in `_check_target_type`**:
   - It lists `time_to_event` in a list whose other entries are types the profile shows, but the profile calls this one "time to event" (the declined Standards 4). I wondered whether to type it with the underscore.
   - The same refusal ends "A date isn't modelled as a Target", yet a time-to-event Target is made of two dates.
   - **A moment.**

10. **Fit-failure warning** (`MODEL_CODE['cox'].alternative` through `_failed_fit_sentence`): "Cox proportional hazards on the full Predictors wasn't fitted: {failure}. Proposed instead: leave out a Predictor that sorts the Units who had the event from those who didn't on its own..."
    - `{failure}` is the raw numpy/statsmodels message (for example "Singular matrix."). I'd have to guess which Predictor "sorts the Units on its own".
    - **A moment.**

11. **Leaderboard table**: `family_best` is True on both rows and `tied_with_winner` is False.
    - With one model per family, those columns say nothing here. I stopped to check whether that was right.
    - **A moment.**

12. **`suite_models.py` module docstring**: "Kaplan-Meier over every Training row as the baseline". Everywhere else says "Training Unit" (and `concordance.md` says "every row").
    - **A moment**: is a row a Unit here?

13. **Report numbers**: "Harrell's C of 0.6459 (95.0% interval 0.6161 to 0.6715)", where the guide's example has 0.64 and "95%".
    - **A moment** on the four decimals and the "95.0%".

14. **Report, scores caption**: "fitted on the 1,769 Training Units and scored on the 616 Validation Units" out of 3,000 customers.
    - I stopped to account for the remainder (the Test part, plus Units with a number Predictor missing).
    - **A moment.**

## Sentences that claim more than their numbers show

- **Report** (`_harrell_c_sentence`): "cox (full) orders the Validation Units' events best, at a Harrell's C of 0.6459 ..., above the baseline's 0.5: its Predictors say which Units have the event sooner."
  - A C of 0.65 orders about 65% of the comparable pairs. "Say which Units" reads as a certainty about individual Units.
  - The guide's own wording is more modest ("orders ... best").
- **Report** (`_horizons_sentence`): "A prediction inside the band is as near as these Units can show."
  - Read beside 93.6% against a band of 88.5–93.1, the sentence implies good calibration that the 30-day numbers don't show.
- **`rules.json` cox purpose**: "How long until the event, ... read from its Predictors". This claims a time prediction the model doesn't give.
- **Report, Model cards**: "No model was fitted". This is a false statement next to the fitted cox's scores.
- **`docs/guide/cox.md`**: "A C whose interval reaches 0.5 means the Predictors don't show which Units have the event sooner."
  - This is fair as stated. Its converse in the Report (interval above 0.5, so "its Predictors say") is where the overclaim sits.

## The three costliest stops

1. "No model was fitted, so there is no Model card." (`report_explore_cards.py:45`). It contradicts the cox scores just above it.
2. "risk" in `docs/guide/cox.md` is defined as a ratio ("how much higher its hazard is") and then as its log ("hazard ratio, the exponential of its risk"), together with the two meanings of "baseline" in the same entry.
3. The horizon-calibration sentence never says that cox's 30-day prediction (93.6%) is outside its band (88.5–93.1). The table also shows the baseline calibrated as well as cox, and nothing explains what calibration tells apart.

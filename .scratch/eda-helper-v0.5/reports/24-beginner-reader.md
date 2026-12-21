## Beginner reader — ticket 24

I read the Explore notebook, the existing example Report and the changed wording. I checked the new Progress line against the four-model example in the ticket’s tests. I did not run a new Study.

### Stops

1. **Stuck** — `eda_helper/steps_explore_model_rows.py:199`, “every model fitted again (4 read back)”. I expected Confirmation to score the models chosen on Validation. This says all four were fitted again even when all four were reused. I couldn’t tell whether Confirmation had influenced the fits.
2. **A reread** — `eda_helper/steps_explore_model_rows.py:199` and `eda_helper/checkpoints.py:92`, “4 read back) 1/1”. I expected the fraction to say how many models the step had recovered. I looked up “Progress line” in `CONTEXT.md` and read “Inside the steps” to understand that `1/1` counts parts of the work. The individual model lines cover only the plain fits, so I couldn’t reconcile their count with four until I included the interaction and search fits.
3. **A reread** — proposed `CHANGES.md` entry, sentence 3, “If a fit is missing or its inputs have changed, the step fits the model again.” I expected this to apply to every model. `eda_helper/steps_explore_models.py:1433–1434` says a quantile model can be rebuilt from its saved coefficients. I wondered whether the step estimated those coefficients again.
4. **A moment** — `eda_helper/steps_explore_models.py:1200`, “refitting only on a miss.” I first took “miss” to mean a prediction error. Here it means the step couldn’t recover a saved fit.
5. **A moment** — `eda_helper/steps_explore_model_rows.py:163`, “or None when either check fails.” I had to look for the two checks, which compare the model inputs and the saved file with their records.

The Checkpoint warning told me which part would run again. I understood that I could let it continue.

### Claims beyond the evidence

No new statistical overclaims in the Report or Statistics guide. The Progress line’s claim that every model was fitted again is the first stop above.

### Three costliest stops

1. Whether Confirmation fitted the models again.
2. What the read count and `1/1` each count.
3. Whether a missing quantile model is fitted again.

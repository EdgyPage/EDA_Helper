# Beginner reader report for ticket 46

I could follow both notebook examples. The warning that two fits can overwrite the same prediction CSV tells me exactly when to save a copy. Three phrases slowed me down, ranked by cost. Line numbers refer to `copilot/10-a-run-s-models-afterwards.md` as reviewed.

1. **Line 83 — stuck.** “`chosen_by_only` records selection by `suite.only`.” I expected to learn what a true value tells me about this fit. I couldn’t tell whether someone requested the model or it won the Leaderboard.
2. **Lines 89–90 — a reread.** “Log-OLS uses `smearing` when returning its prediction to the Target’s scale.” I understood why the prediction needs to return to its original units. I still didn’t know what to do with the saved number. Calling it a correction factor applied after exponentiating the fitted log value would give me a way to explain it.
3. **Lines 39 and 49 — a moment.** “Call `run.model(target, model, predictors="full")`” is followed by “show `print(fitted)`.” I had to jump to W1 to see where `fitted` came from. Assigning the result to `fitted` on line 39 would make the rules usable on their own.

I found no statistical overclaim. The card example describes North as a comparison level, and the importance rule ties the increase in loss to the stated Validation sample.

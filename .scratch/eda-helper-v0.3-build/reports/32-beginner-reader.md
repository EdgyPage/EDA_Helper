# Beginner reader for ticket 32

I read the Dashboard picker, Report wording, and Statistics guide. The generated
Report available for review stopped on missing fit metadata, so I read the curve
caption in source.

1. **Stuck.** “Only the kinds that fit what you picked are offered.” I expected to
   find Model curve in the picker. If the fit has yet to run, the picker gives me
   no clue to finish Explore and open that run’s take-away Dashboard.
2. **Reread.** “Model fitted for this Target.” I could select `ols (full)` or
   `ols (pruned)`, but had to infer that these are different Predictor lists on
   the Leaderboard. I also needed to know that x must name a numeric Predictor
   used by that fit. The Guide gives that rule.
3. **A moment.** “The kinds that fit.” In a refusal about a fitted model, I first
   read “kinds” as kinds of model. The graph names resolved it. “Other graph
   kinds for these columns” would tell me what to try.

**Claims past the numbers.** I found none. The caption and Guide distinguish
changes in predictions from changes in the world.

**Most costly stops.** Finding the picker after fitting, choosing the fit and
Predictor, and reading the suggested alternatives.

## Follow-up after the shared chart landed

The updated picker resolves the three earlier stops. It tells me where to find
Model curve, explains full and pruned Predictor lists, and labels the refusal’s
alternatives as graph kinds. The yes/no axis and its 0–1 caption clearly
describe a predicted chance.

**Reread.** “Use the libraries that fitted it, or start a new Explore run.” I
wondered which versions to use and where to find them. Starting a new Explore
run is clear.

I found no claims beyond what the curve shows. I reviewed the updated caption
in source and the earlier generated curve artifacts.

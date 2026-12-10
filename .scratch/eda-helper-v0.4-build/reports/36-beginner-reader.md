Beginner reader: ticket 36, `suite.interaction_models` (worktree b436, diff against c32a393)

**Scope.** I read the user-facing text this diff changes:
- `eda_helper/run_file.py`'s Run file guide entry, its warning and its whole-number refusal
- `rules.json`'s range and wording
- `run_plan.py`'s new Proposal sentence
- `steps_explore_interactions.tried_with_interactions_sentence`, which feeds the Report section and the leaderboard caption
- the new paragraph in `docs/guide/interaction-features.md`
- `CHANGES.md`
- `docs/workflows.md`

I did not run a whole Workflow. Instead I called `tried_with_interactions_sentence` directly with the venv to see the sentences as printed. I edited nothing.

## Stops

**1. The leaderboard caption and Report sentence, as printed**
- Where: `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b436/eda_helper/steps_explore_interactions.py` (`tried_with_interactions_sentence`).
- What it prints at count 1:
  > "The accepted interactions were fitted for the 1 model with the best plain fit on Validation, Gradient boosting, as suite.interaction_models sets. OLS, The shallow tree, The size-capped random forest, Robust regression, Elastic net, Log-OLS (OLS on the Target's log), The linear SVR (support vector regression) and Quantile regression at the median were not tried with interactions."
- What confused me:
  - The model titles keep their capital "The" in the middle of a list, so it reads as several sentences.
  - "the 1 model with the best plain fit on Validation, Gradient boosting," makes the model name look like an afterthought.
  - "as suite.interaction_models sets" doesn't give the number I set.
  - With eight or more names in one run-on list, I had to count commas to see where the "not tried" list starts.
- Cost: a reread.

**2. "plain fit" means something else in the glossary**
- Where: `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b436/docs/guide/interaction-features.md:32`
  > "Explore fits the accepted interactions only for the compared models with the best plain fits on Validation."
- What I expected: `CONTEXT.md:379` defines **Plain fit** as "A fit using the run's ordinary settings, scored alongside the guided search's winner on the Confirmation part."
- What confused me: here it means "the model's fit without interactions, on Validation." The same guide entry, at line 12, uses "plain fit" for a third thing: "the two Predictors on their own."
- I went to `CONTEXT.md` (a stop) and came back with the wrong meaning.
- Cost: stuck, until I read the code.

**3. "compared models": which ones count?**
- Where: guide line 34, "A number at or past the count of compared models fits every one", and the `run_file.py` docstring:
  > "a number at or past the count of models fits every one"
- What confused me:
  - Nothing says which models are "compared." `CONTEXT.md` has no entry.
  - The code leaves out the baseline, the Bayesian network and `quantile_p90`, and a class Target with more than two levels gets none.
  - I can't work out what number "fits every one" for my run. The two files also disagree: one says "compared models", the other just "models".
- Cost: stuck.

**4. The Run plan sentence never shows in a real run**
- Where: `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b436/eda_helper/run_plan.py` (`_add_interaction_models_sentence`), which is skipped when `"interaction_models" not in suite`.
- What I expected: the ticket and `CHANGES.md` led me to look for the count in the Run plan.
- What happens: the runner hands the plan step only `suite.search` and `suite.budget` (`workflows.py:183`), so in a normal explore run the plan says nothing about it. The ticket's review notes say this is the user's call.
- A side point: the code comment just above it says the runner hands the plan "never suite". That contradicts the `suite.search` / `suite.budget` reads.
- Cost: stuck. I searched for a sentence that isn't there.

**5. The out-of-range warning doesn't say what happens or why**
- Where: `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b436/eda_helper/rules.json:719`, reused for the new key:
  > "{label}: {value} is outside {low} to {high}."
- What it gives me: "suite.interaction_models: 12 is outside 1 to 10."
- What confused me:
  - It doesn't say whether 12 is used as written, or why 10 is the limit (memory? run time?).
  - `suite_coverage_outside` at least says "recommended range".
  - The docstring doesn't give the reason either.
- Cost: a moment.

**6. A negative value runs and is then misdescribed**
- What happens: `_is_whole_number` accepts negatives, so `interaction_models: -2` only warns. `compared[:-2]` then fits every compared model except the worst two.
- What the Report then says: "fitted for the 7 models with the best plain fits on Validation … as suite.interaction_models sets."
- Why it matters: a reader trying `-1` or `0` to switch the feature off gets surprising results. `0` does fit none, but only `suite.interactions: 0` is documented as "off".
- Cost: stuck. I had to read the slice to explain it.

**7. "accepted interactions": accepted by what?**
- Where: guide line 32, `CHANGES.md` ("Accepted interactions are fitted only…") and the caption.
- What confused me: this paragraph sits under "When the Toolbox runs or proposes it". The fact that accepted means a Proposal you accepted (from the paired interval and Benjamini–Hochberg test) only comes in the next section. I first read "accepted" as passing the keep rule.
- Cost: a reread.

**8. The same name for a count and a list**
- Where: `steps_explore_interactions.py`, where `setup["interaction_models"]` is still the list of kept interaction model names. In the Run file, `suite.interaction_models` is now a count.
- Why it matters: someone opening the saved models profile in the Study folder sees two meanings for one name.
- Cost: a moment.

**9. The Dashboard doesn't warn**
- What happens: the Dashboard has no range warning or whole-number check for the new key. The ticket's review notes leave this outside Files.
- Why it matters: someone editing the key in the Dashboard gets no warning, while the Python run does.
- Cost: a moment.

**10. Two wordings for the same group**
- Where: `run_file.py` docstring, "how many of the best plain models on Validation are also fitted"; the guide and caption say "best plain fits".
- Cost: a moment, but "plain" feeds stop 2.

## Sentences that claim more than their numbers show

- **The caption and Report sentence:** "The accepted interactions were fitted for the N models with the best plain fits on Validation".
  - "Best" comes from a single point ranking on Validation. Nothing tells the reader whether the model ranked 3rd and the one ranked 4th differ by more than chance.
  - The run already saves `ranking_draws`, but the cut at N doesn't use them.
- **`docs/guide/interaction-features.md:35`:** "An interaction fit stays on the leaderboard only when it outranks its own plain fit on Validation."
  - Outranking by any amount, with no interval or size, keeps the fit.
  - The same page's test needs a paired interval above zero and a Benjamini–Hochberg-adjusted p-value. A reader will assume the keep rule is just as strict.
- **`CHANGES.md`:** "The Report and the leaderboard name the models tried with interactions and those that were not."
  - The leaderboard caption only adds the sentence when some model was left out (`if setup.get("not_tried_with_interactions")`).
  - A class Target of more than two gets no sentence at all, so nothing explains why there are no interaction fits.

## The three costliest stops

1. **Stop 2:** "plain fit" clashes with the glossary's **Plain fit**, which sent me to the wrong meaning.
2. **Stop 3:** "compared models" is undefined, so I can't tell what number "fits every one".
3. **Stop 4:** the Run plan count never shows in a real run, although the ticket and the other docs led me to expect it there.

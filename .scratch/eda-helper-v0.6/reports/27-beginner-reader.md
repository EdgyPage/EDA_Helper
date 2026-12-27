# Beginner reader: build ticket 27

**Scope.** I read the changed text: the `Run.build_scripts` docstring, the guide entry `docs/guide/replay-script.md`, `CHANGES.md`, `copilot/01-studies-and-runs.md`, and the new Report, README, print and refusal wording. I did not reread the whole Toolbox or a Workflow notebook, since no notebook changed. To see real wording, I ran 7 of `tests/toolbox/test_run_scripts.py`'s tests on small synthetic data (all passed) and read the Reports they left. I also called `build_scripts` with a wrong name and with a step it can't write. I did not see an effects or experiment Report. Line numbers are from the worktree `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-27`.

I opened `CONTEXT.md` once, for "Recipe" (stop 1).

## Stops

**1. Stuck. `eda_helper/replay_script.py:746`, and the same in `eda_helper/predict_script_text.py:398`**

As the Report's opening shows it:
> "late-logit-full has no Replay script yet, because this recipe has the step 'fit_generalized_line', which this Toolbox can't write in a Replay script. Build it with the version of EDA Helper that wrote the recipe, or make a new run."

- I expected a reason and something I could do.
- "This recipe" points at nothing. The Report's opening and the Model card never mention a recipe, so I had to look the word up.
- `fit_generalized_line` is an internal function name. I guessed it means the logistic regression.
- The advice goes in a circle. I read this at the end of a new run, so the version that wrote the recipe is the one I have, and a new run should give the same result.
- "Build it" doesn't name `run.build_scripts`, the call that does it.
- The advice fits an old recipe opened by `build_scripts`. It doesn't fit the end of a run, where this ticket now shows it.

**2. Stuck. `eda_helper/replay_estimates.py:168`, and `_refuse_short_log` in `eda_helper/replay_recipe.py`**

> "because the run log doesn't hold class_balance in a row of model_fitted. Restore the run's Data packet, or make a new run."

> "because the run log doesn't say anything of the action "target_read", so the recipe of late-logit-full can't be made from it. Restore the run's Data packet, or make a new run."

- "Restore the run's Data packet" from where? The run has just written that packet, and I have no other copy.
- `class_balance`, `model_fitted` and `target_read` are log names with no gloss. The README says elsewhere that `run-log-actions.csv` explains such names, but this sentence doesn't point there.
- I couldn't tell whether the scores are still good. The guide says "The numbers stay in the Report", but the sentence in the Report doesn't.

**3. Reread, several times. `eda_helper/report_explore_leaderboards.py:624`**

The leaderboard's new last column, `scripts`:
> "winner | Checked on Confirmation | none used fewer | | no Replay script" and, on the next row, "on its Model card"

- I expected "yes" or a blank for a model that has its scripts.
- "on its Model card" read first as "the reason is on its Model card", so I took those rows for the ones with a problem. It means the opposite: nothing is reported missing, and the card links the scripts.
- The row that lacks one doesn't say where the reason is, though that is the row that needs "see its Model card".
- The column appears only when a model lacks a script, and nothing by the table explains it.

**4. Reread. The same reason repeated for each model (Report opening, card, README)**

With one missing log row, the opening gave the full `target_read` sentence three times, once each for `late-baseline-full`, `late-logit-full` and `late-shallow_tree-full`.

- The opening is meant to name models of one reason together. It can't here, because the reason itself holds the model's name ("so the recipe of late-logit-full can't be made from it").
- Each of these models' lines in "how this run decided" says the whole reason twice, once for each kind of script.
- I compared the copies word by word to see whether they differed. The print groups by the same text, so it should split the same way.

**5. Reread. `eda_helper/run.py:458`**

> "`model` is the model's identifier, which its Model card in the Report gives, such as "late-logit-full"."

- `run.model(target, model, predictors)`, just above it, also has an argument called `model`, and there it means "logit". The leaderboard shows a third form, "logit (full)".
- I first tried `run.build_scripts("logit (full)")`. The refusal was good: it listed the names I could use.
- The docstring could say how the identifier is made up: Target, model, Predictor set.

**6. Reread. `eda_helper/run.py:470-472`**

> "Where it can't build one of the scripts, it builds the other, then refuses, and says why and which it built. The script it couldn't build stays as it was."

- "Builds the other, then refuses" sounded like a contradiction. I worked out that it raises an error after doing half the work, so I get no paths back.
- "Stops with an error that says..." would have been plain.

**7. Reread. `eda_helper/predict_script.py:227`**

> "...or make a new run. If the packet has one, it is unchanged. late-logit-full-predict.py was built."

- "One" comes after two sentences about recipes, versions and runs, so I read it as "a new run" or "a recipe". It means an earlier Replay script.
- The good news, that the other script was built, comes last, after advice that sounds like total failure.

**8. A moment. `eda_helper/replay_recipe.py:72` against `eda_helper/predict_script.py:461`**

> "has no Replay script yet, because" (Report opening, README) and "It has no Replay script, because" (Model card)

- "Yet" made me think one was still being written, or would come if I waited.
- The two places word the same fact differently.

**9. A moment. `docs/guide/replay-script.md:56`, and the heading at `CHANGES.md:398`**

> "A script the Toolbox can't write costs that script alone"

- A script that costs a script: I reread it to find "only that script is missing; everything else is still written".

**10. A moment. `docs/guide/replay-script.md:58-59`**

> "You can't check the numbers of a model with no Replay script this way."

- "This way" has nothing just before it to point to. It means "by running a script".

**11. A moment. `eda_helper/run.py:463-464`**

> "so it works without the Study's data or the saved models. Running a script can still need them."

- "Can" left me asking when. The README and each script's opening answer it, but the docstring doesn't say to look there for this.

**12. A moment. `copilot/01-studies-and-runs.md:35`**

> "`run.build_scripts(model)`: rebuilds that model's scripts."

- Which scripts, and what `model` looks like, aren't said. The next lines show `run.model(target, model, ...)`, so "logit" is the natural wrong guess.

**13. A moment. `eda_helper/report_decided.py:539`**

> "Settings: the run log doesn't say how its classes were balanced"

- Clear in itself, but it stands alone as the whole list of settings. I couldn't tell whether the other settings were at their defaults or also unknown.

## Sentences that claim more than they show

No changed sentence claims a cause, or a "significant" with no size. "The Toolbox hasn't run any" is a good, honest line. Two sentences promise more than happens:

- `docs/guide/replay-script.md:58`, "the leaderboard marks each model that lacks a script", and `CHANGES.md:401`, "the leaderboard marks each model that lacks one". From the code, a model whose weights weren't saved has no predicting script and isn't marked. If the column is there for another model, its row says "on its Model card".
- `CHANGES.md:399-401`, "What `run.go()` prints ... say which script is missing and why". From the code, the print shows at most three reasons, and shortens a longer list to "late-ols-0 and 3 others". It then points to the README, which has them all.

## The three costliest stops

1. **Stop 1:** "this recipe has the step 'fit_generalized_line' ... Build it with the version of EDA Helper that wrote the recipe, or make a new run", shown at the end of a new run, where neither piece of advice helps.
2. **Stop 2:** "the run log doesn't hold class_balance in a row of model_fitted. Restore the run's Data packet", with unexplained names and nothing to restore from.
3. **Stop 3:** the leaderboard's `scripts` column, where "on its Model card" marks the models with nothing reported missing but reads as if it marks the ones with a problem.

## What read well

- The refusal for a wrong name lists the names that work.
- The docstring and the guide both warn that an edited script is overwritten, and say to copy it first.
- The Model card says in one place which scripts there are and which is missing.

The test run's files are in `<scratchpad>/reader27`. I edited nothing in the repo.

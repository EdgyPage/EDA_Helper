Beginner reader report for ticket 42 (worktree `.claude/worktrees/b42`, diff against 83d0aa8)

## What I could read

A user sees no change from this diff yet. It touches only tests (tests/repo/test_offline_policy.py, tests/toolbox/test_predictions.py (new), test_run.py, test_steps_explore.py) and the ticket file. Nothing under eda_helper/, docs/, copilot/ or CHANGES.md changed. No docstring, printout, refusal, Report sentence, guide entry or Workflow notebook text is new. The ticket's Comments explain why: implementation is blocked on the two `ALLOWED` entries.

So steps 3 and 4 of my reading order (a Workflow notebook, its Report, the guide entries) have nothing new to read. I read what this ticket will make live instead:
- the stub docstrings that already exist: eda_helper/run.py:315-335 (`Run.model`) and eda_helper/predictions.py:1-63 (module, `FittedModel`, `.predict`, `.card`);
- the user-facing wording the new tests fix in place: "changed since the run", "loaded", "fit… again", plain-words printing, and refusals that name what the run did fit.

Every stop below is against that text. **This read does not meet the ticket's Done-when line "run.model's docstring, printout and refusal: the beginner reader reads them". The real printout and refusal sentences still have to be read once they are written.**

## Stops

1. eda_helper/run.py:327-328: "A saved file changed since the run is refused, and never fitted again in its place without a word."
   - Expected: either "refused, and never fitted again" or "fitted again, saying so".
   - Confusing: "without a word" suggests it might be fitted again *with* a word. The test (`test_a_file_changed_since_the_run_is_refused_and_never_fitted_again`) says it is simply refused. I also can't tell what I am meant to do next: can I ask for a refit, or rerun the step?
   - Cost: stuck.

2. eda_helper/run.py:321-322 against the card: "`predictors` says which of its two fits to load: "full" … or "pruned"".
   - Expected: as a Python user I took `predictors=` to mean a list of column names.
   - Confusing: it holds a set name. On the card, `card["predictors"]` is the list of Predictors (each with a `name`), and the set name is `card["predictor_set"]`. So one word means two different things in the same object I get back.
   - Cost: a reread.

3. eda_helper/run.py:319-320: "`model` is the model's name, such as "ols", as the Statistics guide's Model library page lists it."
   - Expected: the name I see in the Report.
   - Confusing: the Leaderboard names a fit "ols (full)" (suite_models.py:894, `f"{row} ({set_name})"`). I had to work out that this splits into `model="ols", predictors="full"`. Pointing to the Leaderboard name I already have would save a trip to the guide.
   - Cost: a moment.

4. eda_helper/run.py:324-326 and the ticket's "a kNN or baseline model holds Training values, so no pickle travels with a Report".
   - Expected: no data rows anywhere in what I share, since the card docstring (predictions.py:49-50) stresses "holding no data rows".
   - Confusing: no user-facing text says that the run's `models/` folder *does* hold Training rows for kNN and the baseline. I would not know to keep that folder back when I share a run folder.
   - Cost: a reread. It also matters for privacy.

5. eda_helper/run.py:330-331 and predictions.py:4-6: "its `predict(path)` predicts on new Raw data" / "Neither is built yet in this version of the Toolbox".
   - Confusing: after this ticket, `card` works but `predict` still refuses until ticket 44. The module docstring will be half wrong ("Neither"). `Run.model`'s docstring promises a predict that refuses.
   - Cost: a moment, then confusion when `predict` refuses.

6. eda_helper/predictions.py:49-50: "the same as its JSON copy in the run's Data packet".
   - Confusing: I had to find where that copy is. The tests show `packet/model-card/<target>-<model>-<predictors>.json`, while the model file is `models/<target>/<model>-<predictors>.pkl`. That is two layouts for the same three names.
   - Cost: a moment.

7. eda_helper/predictions.py:58-59: "It also holds a hash of the model's saved file".
   - Confusing: the card's key is `sha256`, and the docstring never names it. I could only match "hash" to `sha256` by guessing.
   - Cost: a moment.

8. The printout, as the tests fix it: "loaded" or "fit … again" (test_predictions.py `fitted_again`).
   - Confusing: when it fits again, nothing fixed in place says *why* (which library couldn't read the file). Nor does it say that it took the run's Run file, Clean dataset version and seed. I would want both before trusting the refit.
   - Cost: a moment (judged before any wording exists).

9. test_run.py `test_run_model_on_a_run_that_fitted_no_model_is_refused_saying_so`: the refusal only has to name the Target.
   - Confusing: for a run whose Workflow fits no models, I would need the refusal to say that this Workflow fits none, not just repeat "revenue".
   - Cost: unknown until it is written.

## Sentences that claim more than they show

- eda_helper/run.py:325-326: "If they can't read it, it fits the model again, exactly, from the run's Run file, Clean dataset and seed."
  - The refit happens exactly when the installed libraries differ from the run's. A refit under other library versions is not shown to be exact.
  - The test makes the file unreadable with a made-up module, under the *same* libraries. It checks only OLS, Logit and kNN, at rtol 1e-9. Forests, boosting and other models are not checked at all.
- eda_helper/predictions.py:58-59: "a fingerprint that shows the file is unchanged since the run".
  - It shows the file matches the hash recorded in `models/models.json`, which sits next to it in the same folder.
  - The tests' own `unreadable_by_the_libraries` rewrites both the file and models.json, and the loader accepts the result as a matching file.
  - So "unchanged since the run" is more than the check proves. That matters more because the loader opens a pickle, which runs code.
- eda_helper/run.py:326-327: "It prints which it did." This is fine as a promise. The tests fix only the words "loaded" or "fit … again", not a reason.

## The three costliest stops

1. run.py:327-328, "never fitted again in its place without a word". I can't tell whether a changed file can ever be refit, or what to do after the refusal.
2. run.py:321-322 with the card: `predictors="full"` (a set name) versus `card["predictors"]` (a list of Predictors), with the set name under `predictor_set`.
3. No user-facing text says the `models/` folder holds Training rows (kNN, baseline), while the card stresses "holding no data rows". I could share data without knowing it.


## Beginner reader report for ticket 42

I read the changed docstrings, printed summaries and refusals alongside the OLS, Logit and kNN test examples. The example `run.model("order_value", "ols")` and the mapping from `ols (full)` to its arguments were clear.

| File and line | Wording that stopped me | What I needed | Duration |
|---|---|---|---|
| `eda_helper/predictions.py:169` | “Restore it from this run.” | I’m already in the run whose `models/models.json` is unreadable. I couldn’t tell where another copy would come from or how to proceed without a backup. | Stuck |
| `eda_helper/predictions.py:172` | “does not list the files and their hashes.” | I understood what was wrong. I needed the recovery action, especially whether I should start another Explore run. | Stuck |
| `eda_helper/predictions.py:275` | “The installed libraries couldn't read the saved {model} model.” | I understood why the Toolbox fitted again. After reading `fitted.card["sha256"]`, I had to work out that this hash still describes the original saved file. I would like to know whether the refit replaced that file or exists only for this call. | A reread |
| `eda_helper/predictions.py:150` | “changed since the run. The saved model file is missing.” | “Changed” first made me think I had opened an altered file. The second sentence told me there was no file to open. I wanted the filename, then the recovery action. | A reread |
| `eda_helper/predictions.py:50` | “Link:” | In a printed Model card I first read this as a link I could open. The `card` docstring supplied the statistical meaning. | A moment |
| `eda_helper/run.py:338` | “Only load models from runs you trust.” | The preceding advice explains why I should keep Training values private. I paused to work out the separate reason for trusting the source of a saved model before opening it. | A moment |

**Claims exceeding the evidence.** The reviewed changes contain no Report or Statistics guide sentences. The loaded and refitted messages describe what the Toolbox did.

**Three costliest stops.** Restoring the unreadable index came first, recovering from a malformed index second, and understanding which file the card describes after a refit third.

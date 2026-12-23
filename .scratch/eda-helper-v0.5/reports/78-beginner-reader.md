# Beginner reader: ticket 78, the Run plan remade alone

**What I read:** the changed text in `CHANGES.md`, `docs/workflows.md`, Copilot files 08 and 16, the Dashboard's help, the `open_run` printout, and the changed docstrings in `workflows.py`, `run.py` and `checkpoints.py`. The diff changes no Report sentence, Statistics guide entry or refusal, so I didn't run a Workflow or read a Report. I saw the printout by calling `progress_text` on explore's step names with stubbed Checkpoints, not after a real run. All paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-78/`.

**Verdict:** the main sentence ("the Run plan is made again and the run goes on from the models step, keeping the steps between") is clear on first reading. The stops are around it.

## Stops in what a user sees

1. **`docs/workflows.md:97`, also `suite.add`'s help in the Dashboard (from `eda_helper/workflows.py:682`)**. Stuck.
   > "A change to a test, chart or technique that an earlier step runs goes on from that step instead: the distributions step, the unusual rows and drift step or the predictors against targets step."
   - I expected to learn which step my own entry reruns from. It lists three steps and doesn't say which entry belongs to which.
   - "Technique" misled me. `smote` and `without_unusual_rows` are techniques too, but they go on from the models step. Only `mahalanobis` goes on from an earlier one. I had to read `added_kinds` in the code to find that out.
   - "Instead" reads as if the Run plan is not made again. It is.
   - Possible wording: "A control chart, run rule or capability study goes on from the distributions step; `mahalanobis` from the unusual rows and drift step; a test from the predictors against targets step. Anything else goes on from the models step."

2. **`docs/workflows.md:99`**. Stuck.
   > "If the new Run plan changes a Proposal you decided on, the run waits for your Decision again. A changed Proposal to leave out a Predictor then runs every later step again."
   - I expected to know whether changing `suite.budget` will stop my run for an answer. The text doesn't say which changes alter a Proposal, or whether that is usual or rare.
   - The second sentence seems to contradict "keeping the steps between", three lines up. I reread it to see that it is the exception.
   - "Then" could mean after the plan is remade or after I answer.
   - `CHANGES.md:109-110` has the first sentence without the exception, so a reader there still believes the earlier steps are always kept.

3. **`eda_helper/checkpoints.py:393`, the `open_run` printout**. A reread.
   > "next   run_plan_proposal: runs again from its start, because something it reads (a dataset, a Run file section, an earlier step's result) or the Toolbox's version has changed since it ran."
   - The same long sentence now prints twice, for `run_plan_proposal` and for `models`. I compared the two to look for a difference, and there is none.
   - I had changed one key, `suite.budget`. Neither line names it, so I couldn't tell whether one change or two caused this.

4. **`eda_helper/checkpoints.py:363-366`, the printout's heading**. A reread.
   > "5 of this run's 9 steps are done, each saved as a Checkpoint. Call run.go() to carry on at run_plan_proposal, then at models."
   - "Then at models" could mean that I call `run.go()` twice. It could also mean that the steps between are lost. The "done" lines below settle it.
   - The printout says `run_plan_proposal` and `models`. The Dashboard and overview say "the Run plan" and "the models step". I had to match them myself.
   - Possible wording: "...to carry on at run_plan_proposal, keep the finished steps after it, then go on at models."

5. **`docs/workflows.md:94`**. A reread.
   > "The Run plan counts the fits from these keys, and the steps after it don't read that count:"
   - I expected the list's purpose, which is where a run goes on from after a change. This gives an internal reason instead.
   - It made me ask why the models step runs again if nothing after the plan reads the count. The answer, that the models step reads the keys themselves, isn't stated.
   - Possible wording: "Where a finished run goes on from after you change one of these keys:"

6. **Dashboard, `suite.add`'s help (`eda_helper/dashboard.py:478`)**. A reread.
   > "Tick a model below to add it. In explore: After a change here, the Run plan is made again..."
   - The capital after the colon looks like a missing piece of text.
   - The field's help was already five sentences with four example formats. The two new ones make it the hardest help text in the panel.

7. **Dashboard, the help of `only`, `search`, `rounds`, `budget` and `interaction_models`**. A moment.
   > "The amount sets no clock deadline. After a change here, the Run plan is made again and the run goes on from the models step, keeping the steps between."
   - On a first run nothing is finished, so "goes on" and "keeping" have nothing to refer to. "After a change here in a finished run" would fix it.
   - Fields such as `leaderboard` and `pin` say nothing about reruns, so I wondered whether changing them reruns everything or nothing.

8. **`CHANGES.md:106`**. A moment.
   > "`suite.only`, `suite.add`, `search`, `rounds`, `budget` or `interaction_models`"
   - The prefix is dropped halfway through, so `search` looked like a top-level key. Copilot file 08's A3 does the same.

9. **`eda_helper/study.py:118-119`, `open_run`'s docstring (not changed by the diff)**. A moment.
   > "print how far it got: each step done, and the step `run.go()` carries on at."
   - The printout can now name two steps, so the docstring describes the old one.

10. **Copilot 08, A3 (lines 113-116)**. A reread.
    > "the Run plan is made again, then the run goes on from its models step (a test, chart or `"mahalanobis"` in `add`: the step that runs it)."
    - Naming `"mahalanobis"` is clearer than the overview's "technique". But "the step that runs it" is never named, so Copilot can't tell the person which step. Copilot 16's A3 has the same gap.

11. **Copilot 20, Output step 3 (`copilot/20-the-guided-search.md:85-86`, not changed by the diff)**. A reread.
    > "and one to the budget, `suite.only` or `suite.add` from its first."
    - This contradicts files 08 and 16. The ticket already records it for the maintainer. A user asking Copilot about the budget gets a different answer depending on the file pasted.

## Stops in docstrings only a maintainer reads

12. **`eda_helper/workflows.py:90-92`**. Stuck.
    > "`own_reads` are those of its `reads`, each one key, that no later step takes from its result: a change to one runs this step again, and the later steps only where they read that key themselves, so each that needs it names it."
    - A key isn't something a step "takes from its result", and "it" changes meaning twice. The module docstring at lines 30-34 explained it better.

13. **`eda_helper/checkpoints.py:2-3`**. A reread.
    > "and keeps each later one whose does"
    - I lost what "whose does" refers to. "And keeps each later step whose fingerprint still matches" reads straight through.

14. **`eda_helper/checkpoints.py:155`**. A reread.
    > "but for an input the step hands on no trace of"
    - I had to look up `own_reads` to understand it.

I read `CONTEXT.md` for **Checkpoint** (one stop, a moment). It says a run "resumes at the first step whose saved work no longer matches", which doesn't mention that later matching steps are now kept.

## Sentences that claim more than they show

There are no statistical overclaims, since the diff adds no cause, certainty or "significant". Two sentences on behaviour are stated without their exception:

- `CHANGES.md:107-108`: "It keeps the distributions, the unusual rows and drift, the tests and the pruning it had." This is untrue when a changed `leave_out:` Proposal reruns every later step, or when an entry in `suite.add` belongs to an earlier step. Only the second exception follows.
- `CHANGES.md:110-111`: "The results are the same as a new run's." The ticket's comparison leaves out the Run summary, step times, the count of Confirmation openings and the time estimate. A reader comparing two Reports could see those differ.

## The three costliest stops

1. **Stop 1**: which `suite.add` entry goes on from which step, with "technique" pointing the wrong way.
2. **Stop 2**: when the run will wait for my Decision again, and the exception that seems to contradict "keeping the steps between".
3. **Stops 3 and 4, the `open_run` printout**: one reason printed twice without naming what changed, under a heading that can read as two calls.

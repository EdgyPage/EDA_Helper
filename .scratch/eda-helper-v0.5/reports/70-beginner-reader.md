**Beginner reader, ticket 70 (Target gate)**

**What I read**
- The diff from 8e998b8, uncommitted in `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-70`: `eda_helper/target_gate.py`, `docs/guide/target-gate.md` and the new `CONTEXT.md` entry.
- The shuffle test guide entry, which this one builds on.
- The printed sentences. No Workflow calls the module yet, so there is no Report to read. I called `target_gate_of` on small synthetic data (300 Training and 100 Validation rows) for passed, stopped and could-not-check cases.
- I did not reread the whole cheat sheet, the other docstrings or a notebook, because this ticket doesn't change them.

**Overall:** the guide entry reads well. The worked example (4.1 / 4.0 / 4.2, 30 of 99, p = 0.31) and "What it can't tell you" answered most of my questions. The stopped sentence is honest about what the check can miss.

## Stops

**1. `eda_helper/target_gate.py:103` and `:107`: stuck**
> `def target_gate_of(target: str, target_type: str, *, ...`

- The docstring never mentions `target_type` or its allowed words, and it has no `>>>` example.
- I guessed `"continuous"`. It raised no error, treated each distinct number as a class, and printed: "The search stopped for Cycle time... The Brier score on Validation... 1.003 for the baseline... (p = 1.000)".
- With `"numeric"`, a Target built the same way (three times one Predictor, plus noise) passed: median absolute error 2.235 for the baseline, 0.4918 for the linear fit, p = 0.010.
- So a wrong word gives a confident wrong decision. I found the right words only in `suite_models.py:154-155` (`numeric`, `integer`, `categorical`, `ordinal`).
- Suggestion: name the four words in the docstring, refuse any other, and add a short example.

**2. `target_gate.py:85`, the printed evidence: a reread, then a look-up**
> "The Brier score on Validation (lower is better) was 0.2745 for the baseline, 0.274 for the linear fit and 0.2763 for the nearest-neighbour fit."

- I don't know the Brier score, and the sentence gives no scale. I couldn't tell whether 0.27 is good.
- "Baseline" isn't explained in the sentence either.
- The guide says 0 is perfect and 2 is worst, but the sentence doesn't point to the guide.
- For a number Target, "median absolute error" is printed without the Target's unit.
- Suggestion: add "(0 is perfect, 2 is worst)", say "the baseline, which uses no Predictor", and link the guide entry where the sentence is shown.

**3. `target_gate.py:96` and `docs/guide/target-gate.md:21`: a reread, then a look-up**
> "To search anyway, set `rounds` to `off` in the Run file."

- I expected a setting named after the gate. `rounds` suggests a number of repeats, and `off` looks like it would turn the rounds off, not the check.
- Neither place says what `rounds` is or what else `off` changes. I searched the Toolbox, `copilot/` and the guide and found no such setting. Ticket 51 adds it, so today the instruction can't be followed.
- Suggestion: once it exists, say in a few words what else `off` changes.

**4. `target_gate.py:88`, printed: a reread**
> "In 99 shuffles of the Training Target from seed 7, 0 did at least as well as the real rows (p = 0.010)."

- "Did at least as well" at what? Three scores come just before it, and the quantity compared (the baseline's score less the better model's) is never named in the sentence.
- I also wondered how 0 of 99 gives 0.010. Only the guide explains that.
- Suggestion: "in 0 of 99 shuffles the better model beat the baseline by at least as much".

**5. `target_gate.py:167`, printed: a reread**
> "A shuffle swaps whole Units with as many rows as each other, and too few Units match in size to give enough different shuffles."

- "With as many rows as each other" took two readings.
- "Too few" and "enough" have no numbers. The guide gives 20, but the sentence doesn't.
- In my run the three Units were all the same size, so "too few match in size" sent me looking for a size mismatch. The real problem was only three Units (6 possible orders).
- Suggestion: "Only Units with the same number of rows can be swapped, and these Units allow fewer than 20 different shuffles."

**6. `docs/guide/target-gate.md:19`: a reread**
> "It is made for one Target at a time, on the Training and Validation rows."

- The heading asks when the Toolbox runs it. The answer names no Workflow or step.
- Suggestion: start with the Workflow and the moment, such as "Explore runs it before the guided search".

**7. `docs/guide/target-gate.md:13`: a moment**
> "the nearest-neighbour fit, predicts the mean of the 25 most similar Training rows"

- For a Target of classes, a mean of classes makes no sense at first. I worked out that it means the share of each class among the 25 rows.
- "Similar" isn't explained as similar in their Predictors until "Going further".

**8. `target_gate.py:158`, printed: a moment**
> "The Target gate could not check NoPred. It has no Predictor to read."

- "It" could be the gate or the Target.

**9. `target_gate.py:49-54` and `:107-111`, docstrings: a moment**
- "Copies" here is "shuffles" in the sentences and the guide.
- "Without a column of ones" is regression jargon. "Without an intercept column" would be easier for me.

## Sentences that claim more than their numbers show

1. `target_gate.py:98`, passed: "At least one of two simple models showed predictive evidence on these rows."
   - The guide says about 1 Target in 20 passes by chance, and that a passing Target may have no useful model. The passed sentence has neither caution, while the stopped sentence has its own.
   - It also doesn't say which model did better or by how much, so the reader must subtract.
   - Suggestion: add "A Target with no relation passes about 1 time in 20."
2. `docs/guide/target-gate.md:69`: "so having two tries earns the real rows no advantage."
   - This is stated flatly, but it holds only if the shuffles are valid. The same entry says rows that depend on their neighbours in time break that. Mild.

I found no causal claim, and no "significant" anywhere in the new text.

## The three costliest stops

1. `target_type`: its words aren't documented, and a wrong word silently gives a wrong decision (stop 1).
2. The Brier score printed with no scale, beside an unexplained baseline (stop 2).
3. `rounds` set to `off`: the name doesn't suggest what it does, and the setting doesn't exist yet (stop 3).

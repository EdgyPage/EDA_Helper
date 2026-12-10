Beginner-reader report: ticket 27, the experiment Workflow (its worktree, diff against db3de33)

What I read: the changed docstrings, step titles and refusals in `eda_helper/steps_experiment.py`, `eda_helper/report_experiment.py`, `eda_helper/wording.py` and `eda_helper/workflows.py`.

How I saw the Report: no Workflow notebook or `example_study` data covers experiment. So I ran the Workflow on the tests' two synthetic Studies, using a script in the scratchpad. The rendered text is in:
- `<scratchpad>/br27/factorial-report.txt` (the 2 x 2 factorial)
- `<scratchpad>/br27/troubled-report.txt` (the troubled A/B)

I also read every Statistics guide entry those Reports link. I edited nothing in the repo.

## Stops

1. **troubled Report, Summary and the `late` section** (text built at `eda_helper/steps_experiment.py:587`): "Since variant was assigned at random, moving variant from new to control changed late by 13.91 points (95.0% CI 8.441 to 19.38)".
   - Expected: control → new, a negative number, to match the hypothesis "The new page makes fewer orders late."
   - Confusing: the baseline is "new", because the Clean dataset's category order put it first. I had to flip the sign in my head to see that the claim supports the hypothesis.
   - The `designs._levels_of` docstring says the levels are in "sorted order". Alphabetical would put control first, and the factorial shows "low and high", so the docstring is wrong too.
   - Held me: **stuck**.

2. **troubled Report, Summary warning** (from `designs.balance_of`): "machine_age differs between control and new before treatment by −0.9451 standard deviations, past 0.1".
   - Confusing: "between A and B" doesn't say which is subtracted from which. With the reversed baseline in stop 1, I couldn't tell which group was older without the fixture's docstring. The table's `compared` column ("control and new"; "high and low" in the factorial) has the same problem.
   - Held me: **stuck**.

3. **Both Reports, checks Method line** (`eda_helper/report_experiment.py:229` links `standardized-mean-difference`): "Method: Sample ratio mismatch, The standardized mean difference between the Split's parts."
   - Confusing: the design section says "no Split is cut". The guide entry only talks about Training, Validation and Confirmation parts. It never says how the measure is used to compare an experiment's groups.
   - Held me: a reread, close to stuck.

4. **Both Reports, main effects caption** (from `eda_helper/charts_experiment.py`): "...which hold the other Factors' spread too: not the effect's interval in the Pareto of standardized effects."
   - Confusing: I looked for the Pareto. It isn't in this Report, which leaves it out on purpose.
   - Held me: **stuck** (I searched the whole page).

5. **Holm guide entry, `docs/guide/holm.md:19`**: "Explore uses it ... Each Target has its own family."
   - Confusing: the experiment code holds every declared hypothesis across all Targets in one Holm family (`_adjusted`; steps docstring line 22, "Holm-adjusted over every declared hypothesis"). The guide never mentions experiment.
   - The same gap is in `docs/guide/benjamini-hochberg.md` (explore and effects only) and `docs/guide/two-way-anova.md:17` ("Only when the Run file names the two Predictors: the test grid..."). That ANOVA entry also promises partial eta squared, which the experiment's ANOVA table doesn't show.
   - Held me: a reread.

6. **Logit guide entry, `docs/guide/logit.md:49`**: "Why a row is late: a coefficient is an association, not what a change would bring about."
   - Confusing: it is linked from the troubled Report's Primary claim, which says "changed late". The guide seems to contradict the Factor clause. The entry also describes the Logit as explore's, periods' and effects' model, not experiment's.
   - Held me: a reread.

7. **`docs/guide/comparison-with-the-best.md:66`** ("the Factors and blocks in experiment") and **`docs/guide/factorial-designs.md`** ("A block, such as the day a run was made, is fitted as a fixed term").
   - Confusing: I looked for how to name a block. The Run file's experiment section has no block key (the ticket's Comments say it is unwired).
   - Held me: a reread.

8. **Factorial Report, best-level table header**: "| level | rows | estimate | difference | low | high | ..." sits over rows whose levels are "low" and "high".
   - Confusing: the interval-bound columns share their names with temperature's and pressure's levels.
   - Held me: a reread.

9. **troubled Report, best-level table**: both rows show `tied_for_consistent` False and an empty `reading`.
   - Confusing: "False" reads as a finding, but spread couldn't be read at all.
   - Held me: a moment.

10. **troubled Report, best-level claim** (`eda_helper/steps_experiment.py:654` plus `wording.INTENT_TO_TREAT_WORDS`): "new is the best level of variant for late ... : an estimate of being assigned (intent to treat), not of getting the treatment".
    - Confusing: a ranking isn't an "estimate". The ending reads as pasted on.
    - Held me: a moment.

11. **troubled Report, design paragraph** (`report_experiment.py:188` and `:205`): "Its design is an A/B design, each combination run more than once, of the Factors variant (new and control)."
    - Confusing: "combination" and "the Factors" don't fit a single Factor.
    - Held me: a moment.

12. **Step title, `eda_helper/workflows.py:376`**: "Read each factor's effects, Target by Target, with the ANOVA".
    - Confusing: a yes/no Target is tested by the Logit's Wald test, and an unreplicated design by Lenth's PSE, not the ANOVA. The troubled Run summary still shows this title over a Logit fit.
    - Held me: a moment.

13. **Both Reports, Run summary**: every experiment line shows "no stated cost | not counted".
    - Confusing: the section's preamble promises a big-O formula for each step.
    - Held me: a moment.

14. **Refusal, `eda_helper/steps_experiment.py:554`**: "No Target and term of this design answers the declared hypothesis ... A hypothesis of an experiment names a Target and one Factor, or two or three Factors for their interaction."
    - Confusing: it doesn't say where to fix it (`objective.hypotheses`) or "call run.go() again", as the neighbouring refusals do. "Term" isn't explained.
    - Held me: a moment.

15. **Declared hypotheses section** (`report_experiment.py:249-251`).
    - The Report reads "adjusted by Holm's method over them (Holm's adjustment)", which repeats itself.
    - The Report also reads "adjusted by The Benjamini-Hochberg adjustment over each Target's": the guide title is pasted mid-sentence with a capital "The", and "each Target's" ends with no noun.
    - In the troubled Report it reads "The Objective declares 1 hypothesis, each answered once ... over them". The Summary's "after Holm's adjustment over 1 declared hypothesis" is also odd: an adjustment over one hypothesis changes nothing.
    - Held me: a reread.

16. **Factorial Report, residual tables**: "| 0.007833 | above −0.001".
    - Confusing: a residual written as words in a number column, right below a row that shows "−0.001583".
    - Held me: a moment.

17. **Factorial Report, effects table and Test ledger**: the interaction row "temperature x pressure | −0.2711".
    - Confusing: I had to open the Factorial designs entry to learn that this is half the change in one Factor's effect.
    - Held me: a moment.

18. **`eda_helper/wording.py:17-23`, module docstring**: "...in an experiment run's text, they are allowed only in a sentence that opens 'Since <factor> was assigned at random' for one of the run's Factors, the columns the experiment set at random, and never for any other column."
    - Confusing: a long chain, and "they" is far from its noun (causal words).
    - Held me: a reread.

## Sentences that claim more than their numbers show

1. **troubled Summary, Primary badge, not greyed**: "Since variant was assigned at random, moving variant from new to control changed late by 13.91 points ...".
   - The same Summary has just warned "Sample ratio mismatch (p < 0.001)" and an imbalance of −0.95 standard deviations. The clause asserts random assignment that the Report's own checks doubt, and the causal "changed" stands.
2. **Both design sections** (`report_experiment.py` around line 205): "no Split is cut, since each Factor was assigned at random and every row answers the hypotheses."
   - Stated as fact even in the troubled run, whose checks failed.
3. **Factorial Summary** (`report_experiment.py:166`): "Each Factor's groups were alike before treatment on machine_age, each standardized mean difference within 0.1."
   - Two means within 0.1 SD on one column, stated as the groups being "alike".
4. **Main effects caption** (`report_experiment.py:82`): "A steep panel is a Factor whose levels move the mean".
   - A causal verb outside the Factor clause, for means that pool the other Factors.
5. **Best-level paragraph** (`report_experiment.py:335`): "so another Factor's pull doesn't widen it".
   - Causal-sounding ("pull") outside the clause.
6. **Interaction caption** (`charts_experiment.py`): "lines that diverge or cross ... suggest temperature's effect depends on pressure".
   - "temperature's effect" is causal wording outside the clause. The banned check catches "the effect of" and "effect on" but not "X's effect".
7. **`docs/guide/factorial-designs.md`**: "A block, such as the day a run was made, is fitted as a fixed term, so the day-to-day spread is taken out of the comparison."
   - Claims something this build can't do: the Run file has no block key.

## The three costliest stops

1. **Stops 1 and 2, together:** the A/B's reversed baseline ("from new to control ... 13.91") and the direction-less balance sign ("between control and new ... −0.9451"). I couldn't check the claim against the hypothesis, or say which group was older, without reading the fixture's code.
2. **Stops 3, 5 and 6:** the linked guide entries describe explore, effects or the Split, not an experiment. The SMD entry is about "the Split's parts", Holm's family is "each Target", and the Logit entry says "a coefficient is an association". They contradict the Report they explain.
3. **Stop 4:** the main effects caption sends me to "the Pareto of standardized effects", which this Report doesn't draw.

Beginner reader report: ticket 30 (Copilot file 12, an experiment run)

What I read: the diff from 5fd08e9 in its worktree:
- `copilot/12-an-experiment-run.md` (all of it)
- `tools/copilot_tasks/12-an-experiment-run.toml` (the six tasks' prompts, Report text and good answers)
- `docs/copilot-eval.md` (only its task counts changed, 89 to 95 plus a new row; nothing there to stop on)

The diff changes no docstring, notebook or Statistics guide entry, so I read no guide entries. I checked the refusal and Report wording the file quotes against `eda_helper/` (steps_experiment.py, designs.py, report_experiment.py, rules.json), and all of it matches what the Toolbox writes. "Factor", "Split", "Clean dataset" and "Artifact id" are the glossary's words; I didn't open CONTEXT.md, so none of them counts as a stop.

## Stops (all in copilot/12-an-experiment-run.md unless marked .toml)

1. Line 13: "It reads every row of one Clean dataset, with no Split, since its Factors were assigned at random."
   - I expected a reason I could follow. Why should random assignment remove the need to hold rows back? I only make sense of it through line 18's "answered once on every row".
   - Held me: a reread.

2. Line 17-18: "Declared hypothesis: a claim written before the run, answered once on every row. Every other term the design tests is exploratory".
   - "answered once on every row" is odd: answered once per row? I worked out it means one test on all the rows.
   - "term" appears here for the first time and is never defined. I guessed it means a main effect or an interaction.
   - Held me: a reread.

3. Line 37: "Each column the run measures is one Target in `objective.targets`, its `"predictors"` the Factors."
   - I had to work out what "its" refers to: the Target entry, not the column.
   - Held me: a reread.

4. Lines 38-39: "one Factor, or two or three Factors for their interaction".
   - I expected listing two Factors in "predictors" to mean "test both main effects". Instead it means "test their interaction". In ordinary regression habits those are opposite readings, and nothing in W1 shows the interaction case. I only confirmed it from T1205 in the .toml, which the person never sees.
   - Held me: stuck for a while.

5. Lines 41-43 (R4): "With several Factors a group is a combination, written `"oven A, line 1"`."
   - I didn't know whether the spacing, the order and the comma are fixed, or how a mistyped key is reported. The Toolbox builds it as `", ".join(f"{factor} {level}")` in Factor order (designs.py:246), which the file doesn't say.
   - Held me: a moment.

6. Lines 48-49 (R7): "With it, the Report reads being assigned (intent to treat)."
   - "Reads being assigned" doesn't parse. The Toolbox's own wording is clearer: "each effect is of being assigned (intent to treat), not of getting the treatment" (designs.py:559). "Intent to treat" is past Green Belt, and nothing explains it.
   - Held me: stuck.

7. Lines 50-51 (R8): "`experiment.three_way` stays `[]` unless the person names a three-way interaction".
   - I wondered why two-way interactions have no key. Are they never tested, or always tested? From designs.py:251, every two-way interaction is in the design automatically. The file never says so, and that also matters for reading "exploratory" terms in the Report.
   - Held me: a reread, plus a lookup.

8. Line 58 (R12): "No Target and term of this design answers".
   - The refusal fragment reads as broken English until "term" is understood (see stop 2).
   - Held me: a moment.

9. Lines 69-70 (R16): "standardized mean difference ... past 0.1 warns the groups weren't alike".
   - SMD is past Green Belt, and the file doesn't say what 0.1 is measured in. I guessed it is in standard deviations and taken in absolute value.
   - Held me: a reread, still a guess.

10. Line 74 (R18): "`table:best-level-<target>-<factor>` compares each level with the best one."
    - I wanted to know how "best" is picked (highest or lowest? set by "direction"?) and what the comparison reports. best_level.py says it is Hsu's MCB, which the file doesn't name.
    - Held me: a moment, then a guess.

11. Lines 79-81 (A1/A2): "Every other section stays as it is: an experiment cuts no Split."
    - I couldn't tell which sections "every other" covers: those besides objective, inputs and experiment, or those besides the ones I'm changing? The reason given after the colon covers only `split`.
    - Held me: a reread.

12. Line 28 (P2): the Copy column says "W2, R4, R6, R7".
    - W2 also sets `balance_columns`, which is R5, but R5 is missing from the row. I thought I had misread the row.
    - Held me: a moment.

13. Lines 96 and 119-125: `"confidence": 0.95, "costs": {}` appear in W1 with no rule behind them.
    - Also, W3's Reply leaves out any balance check, while C3 (line 154) requires "says the sample ratio and balance checks before any effect". The W3 Report has no balance table, so I couldn't tell whether C3 is broken when the Report has no balance check.
    - Held me: a reread.

14. Line 147: "Run `run.go()`".
    - Line 12 shows `study.new_run(...)` but never shows the result assigned to `run`.
    - Held me: a moment.

15. .toml T1203 and T1206 good answers cite "(table:experiment-effects-cycle_time)", "(table:sample-ratio)" and "(table:experiment-effects-spend)" in parentheses.
    - R19 and C3 say "cite each one's Artifact id in brackets", and W3 uses brackets. I couldn't tell whether parentheses are acceptable.
    - Held me: a reread.

16. .toml T1206: the prompt asks for "one or two lines", but the good answer is three sentences.
    - Output item 1 says "two or three sentences". I couldn't tell which one wins.
    - Held me: a moment.

17. .toml T1203 good answer: "The Report's checks came out clean first".
    - I first read "first" as describing time ("came out clean first, then went bad").
    - Held me: a moment.

18. .toml T1203 Report: "Declared. Holm-adjusted p < 0.001."
    - "Holm-adjusted" is a multiple-comparison correction, which I know only by name. Neither the Copilot file nor its rules tell the person what it changes.
    - Held me: a moment.

## Sentences that claim more than their numbers show

- Line 15: "Only a claim about a Factor may say it changed a Target." It grants a causal claim with no reference to the checks. Line 67-68 (R15) limits it only for a sample ratio mismatch, not for a balance warning.
- Line 119-121 (W3 Report, Toolbox wording): "The sample ratio check found the groups' sizes in line with the plan (p = 0.410, n = 2,400)." A p-value that isn't significant is read as agreement.
- Line 123 (W3 Reply): "The groups' sizes matched the plan (p = 0.410, n = 2,400)". The reply strengthens "in line with" to "matched", which turns a lack of evidence into a confirmation.
- .toml T1203 good answer: "the groups' sizes matched the plan".
- .toml T1203 good answer: "the groups were alike on batch_weight before treatment". This is a certainty taken from passing a 0.1 threshold.
- .toml T1203 Report: "Each Factor's groups were alike before treatment on batch_weight, each standardized mean difference within 0.1."
- .toml T1206 Report (Toolbox wording): "Since layout was assigned at random, moving layout from old to new changed spend by 3.4 dollars (95% CI 1.1 to 5.7)." This states a cause directly after a sample ratio mismatch warning, which says assignment may not have gone as planned. R17 (line 72) tells Copilot to "keep that opening", so Copilot is told to repeat the causal claim even under the warning.
- .toml T1206 Report: "the groups' sizes differ from the plan more than chance allows". This is a certainty from p < 0.001; "more than chance would likely give" is closer to what the number shows.
- .toml T1206 good answer: "The Report gives the new layout 3.4 dollars more spend". It drops the "waits on" qualifier from the number itself; the qualifier comes only later in the sentence.

## The three costliest stops

1. Lines 38-39 (R3): two or three Factors in "predictors" means their interaction, not their main effects. I was stuck, it is the opposite of what a regression user expects, and no worked pattern in the file shows it.
2. Lines 48-49 (R7): "the Report reads being assigned (intent to treat)". I was stuck: the phrase doesn't parse, and the idea is past Green Belt.
3. Lines 50-51 (R8) together with lines 17-18: "term" is never defined, and nothing says that two-way interactions are always in the design. Reading "exploratory" leads, the `three_way` key and refusal R12 all depend on that.

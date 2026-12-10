Beginner-reader report: build ticket 31 (the Copilot file for a forecast run)

Scope: the diff against 5fd08e9 in the worktree `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b431`. The wording a user sees is in two new files: `copilot/13-a-forecast-run.md` and `tools/copilot_tasks/13-a-forecast-run.toml`. The toml's Report text and refusals are fixtures quoted from the Toolbox. The diff changes no docstring, Report code or Statistics guide entry. To check the file's claims I read `eda_helper/forecasting.py`, `eda_helper/steps_forecast.py`, `eda_helper/split.py` and `docs/guide/mase.md`, and changed nothing.

## Stops (paths are relative to the worktree)

1. copilot/13-a-forecast-run.md:65, R11: `For "needs at least <n> weeks": the run needs 52 weeks plus twice the horizon.`
   - What I expected: one rule covering every "too few weeks" refusal.
   - What confused me: a very short series hits a different refusal first. When weeks <= 2 x horizon, `split.week_split` (split.py:302) refuses with "A forecast 13 weeks ahead needs more than 26 weeks: 13 to validate on, 13 to confirm on and some to fit on; the series has 20." That says "needs more than", not "needs at least", so neither P3 nor R11 matches it. R11's own fallback ("Under 60 weeks ... more history") would be the right answer, but a reader can't reach it from that wording. The same refusal also says "some to fit on", while R11 says a whole year.
   - How long: stuck. I worked it out from the code, and a reader without the code would not.

2. copilot/13-a-forecast-run.md:66-67: `Set forecast.horizon to the largest whole number from 4 to (weeks - 52) / 2. Under 60 weeks, set no horizon`
   - What I expected: a plain formula.
   - What confused me: "the largest whole number from 4 to X" reads as a range, and I had to work out that it means round (weeks - 52)/2 down, at least 4. I then had to check that 60 is the point where it reaches 4. W3's worked "(80 - 52) / 2 = 14" settled it.
   - How long: a reread.

3. copilot/13-a-forecast-run.md:97 (W1), and the same in T1301 and T1305: `"confidence": 0.95, "costs": {}`
   - What I expected: R6 (line 52) to say what goes in `objective`.
   - What confused me: R6 names only `question`, `targets` and `hypotheses`. The worked example adds `confidence: 0.95`, which no rule explains. The Report's intervals are 80% (R14), so I asked whether 0.95 changes them, or whether I should set it to 0.80.
   - How long: stuck. Nothing in the file answers it.

4. copilot/13-a-forecast-run.md:44: `"count"`, naming the row's id column as `measure`.
   - What I expected: count to need a column whose values it counts.
   - What confused me: why name a column at all, and what if there is no id column, or it has blanks? The code (forecasting.py:134) counts rows with a valid date and ignores the measure column's values. The column only labels the series and must exist.
   - How long: a moment.

5. copilot/13-a-forecast-run.md:24-25: `MASE (MAE against seasonal naive's)`
   - What I expected: the method's Validation MAE divided by seasonal naive's Validation MAE. The T1304 fixture fits that: 4,210 / 5,880 = 0.716, shown as 0.72.
   - What confused me: the guide (docs/guide/mase.md:10-16) divides by seasonal naive's MAE over all the weeks before Confirmation, and warns "compare each method's MASE with seasonal naive's, not with 1". The Copilot file's short gloss invites the wrong reading, and a Copilot answer built on it would mislead too.
   - How long: a reread, plus a look-up in the guide.

6. copilot/13-a-forecast-run.md:23: `Methods: seasonal naive (...), ETS, ARIMA and STL.`
   - What I expected: a short gloss for each, as seasonal naive gets one.
   - What confused me: ETS and STL are only names to me. ARIMA I know by name only.
   - How long: a moment. I don't need them to fill in the Run file.

7. copilot/13-a-forecast-run.md:46-47 (R3): `Past 8 values, the 7 with the most rows get their own series and the rest one "Other" series.`
   - What confused me: "past 8" plus "the 7" read like an off-by-one. The code means more than 8 values, which keeps 7 plus Other. The Report labels that series `Other (n levels)`, not "Other", and calls them "levels", not "values".
   - How long: a reread.

8. copilot/13-a-forecast-run.md:72-73 (R13): `The run holds back the last horizon of weeks (Confirmation) and the horizon before them (Validation).`
   - What confused me: "the last horizon of weeks" reads oddly. It means the last <horizon> weeks.
   - How long: a reread.

9. copilot/13-a-forecast-run.md:75 (R13): `STL is left out unless the weeks before Validation span 2 years.`
   - What confused me: the Report's own note (forecasting.py:343) says "Training holds {n}", and the file never uses or defines "Training". There is also a second case the file doesn't mention: a series under 2 years drops STL and runs ARIMA without the year's shape (forecasting.py:339), so the Report can show an STL note the file doesn't explain.
   - How long: a moment.

10. copilot/13-a-forecast-run.md:79-80 (R15): `cite the Artifact id beside each`
    - What confused me: "Artifact" is capitalised like a defined word, but Terms doesn't list it. The example id made the meaning clear.
    - How long: a moment.

11. copilot/13-a-forecast-run.md:30-32: the Patterns table's `Copy` column header (e.g. `W1, R1 to R6`).
    - What confused me: rules are followed, not copied, so I asked whether I should paste R1-R6 into the answer.
    - How long: a moment.

12. tools/copilot_tasks/13-a-forecast-run.toml:181 (a Report fixture quoting forecasting.py:545): `(Ljung-Box and known inputs, p = 0.41)`
    - What I expected: one test, one p.
    - What confused me: two tests (Ljung-Box on what's left after the known inputs, and an F-test of the known inputs) combined into one p by a Bonferroni-style min x count (forecasting.py:333). I would not know that "known inputs" means holidays and the year's shape. Nothing in the Copilot file explains it.
    - How long: stuck.

13. tools/copilot_tasks/13-a-forecast-run.toml:98 and 182 (the Toolbox's sentence from forecasting.py:532): `revenue in the week of 2025-04-07 are expected`
    - What confused me: "revenue ... are" is a grammar slip in the Toolbox's own sentence. The good answer silently corrects it to "is". The ticket defers this as outside its Files.
    - How long: a moment.

## Sentences that claim more than their numbers show

- toml:96 (Report fixture, forecasting.py:540): "ETS beat seasonal naive (the same week a year before) over the 13 Validation weeks, with an MAE of 4,210 against 5,880 (MASE 0.72), so it is kept." The sentence gives sizes, but "beat" on 13 weeks comes with no interval or test, so a reader takes it as a sure win.
- toml:104-105 (good answer T1304): "That forecast comes from ETS, which missed by less than the same week a year before". This is a comparison with no size: the 4,210 vs 5,880 is dropped.
- toml:181 (Report fixture, forecasting.py:545) and toml:187 (good answer T1307): "The weeks show no sign of a pattern to carry forward beyond their level (... p = 0.41)". A p of 0.41 means a pattern wasn't detected, not that none is there. "No sign" reads as absence.
- copilot/13-a-forecast-run.md:24-25: "MASE (MAE against seasonal naive's)". This states the scale more simply than the guide's definition (docs/guide/mase.md:10-16), so a reader takes MASE < 1 as "beats seasonal naive".

R14, C4 and the forward-line wording ("If the weekly pattern ... continues ... expected between ... (80%)") are careful and don't overclaim.

## The three costliest stops

1. Stop 1, R11 against the second refusal (split.py:302 "needs more than"): a short series gets a refusal that no Pattern or rule matches.
2. Stop 3, `objective.confidence: 0.95` in W1: no rule explains it, and it sits beside a Report that gives 80% intervals.
3. Stop 12, "Ljung-Box and known inputs, p = 0.41": a combined p from two tests that nothing in the file explains, which T1307 asks Copilot to explain.

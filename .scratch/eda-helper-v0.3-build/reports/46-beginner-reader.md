Beginner-reader report for ticket 46 (worktree `.claude/worktrees/b346`, diff against 9ce164f).

Scope: the ticket changes only Copilot text: `copilot/10-a-run-s-models-afterwards.md`, `copilot/11-describe-and-comparing-runs.md`, their task TOMLs and `docs/copilot-eval.md`'s counts. It changes no docstring, printout, refusal or Report sentence. I read both Copilot files in full. I checked each new claim against `eda_helper/predictions.py` (the `FittedModel.predict` docstring), `eda_helper/comparing.py`, `eda_helper/steps_describe.py` and `eda_helper/steps_explore.py`, and against these guide entries: comparing-runs-paired, conformal-prediction-intervals, prediction-sets, population-stability-index, gaussian-graphical-model and cost-weighted-rule. I did not run a Workflow, because the change touches no Report.

## Stops

### copilot/10-a-run-s-models-afterwards.md

1. **Line 1**, "Copilot file 10: A run's models afterwards (EDA Helper 0.1.0)"
   - Expected: the file now teaches 0.3 columns (prediction intervals, sets, decisions), so I expected a 0.3 label.
   - Confusion: `version.txt` does say 0.1.0, so the label is consistent. But a reader matching it against `CHANGES.md` would wonder whether this file covers their Toolbox. Raising the version is the user's decision.
   - Cost: a moment.

2. **Lines 68-70**, "it aims to include the share of actual outcomes in `card["conformal"]`"
   - Expected: `card["conformal"]` to be a number, the coverage.
   - Confusion: in `predictions.py` it is a dict (`card["conformal"]["coverage"]`, `["levels"]`). The sentence points at a dict and calls it a share. Task T1009's answer just prints the whole dict, so it doesn't settle which field holds the share either.
   - Cost: a reread, then a code lookup.

3. **Line 70**, "It is about one row's outcome, not a coefficient."
   - Confusion: I had not thought it was about a coefficient. The sentence only makes sense if you know the old R10 line "A coefficient interval describes a coefficient" was moved here. On its own it reads as a non sequitur. "Not a confidence interval for the mean" or "not a coefficient's interval" would land better.
   - Cost: a moment.

4. **Lines 71-73**, R13: "...that aim to include that share of outcomes. One row's set can miss; it is empty when no class made it"
   - Confusion: "that share" refers back to R12, which is about number Targets. A reader who skips to R13 for a class Target has no share to refer to. "No class made it" is idiomatic: made what, the cutoff? The cutoff idea is only in the guide.
   - Cost: a reread.

5. **Lines 74-76**, R14: "It applies the card's `decision` rule from those costs, so it can differ from the likelier class and from `prediction_set`."
   - Expected: told whether the rule is a threshold (yes/no) or the least expected cost (several classes). The docstring says both.
   - Confusion: "the likelier class" assumes two classes.
   - Omission: the docstring says a threshold rule whose calibration check failed has no `decision` column. The file's "appears only when the run stated the costs" implies the column always appears once costs are stated, which is not so.
   - Cost: a reread and a docstring lookup.

6. **Lines 77-79**, R15: "that level had under 500 Validation rows, or none: its coverage holds only as far as it behaves like the Validation rows."
   - Confusion: the two "it"s have different referents. The first "its" means the pooled interval's coverage; the second "it" means the level. The docstring says "the new level behaves like the Validation rows". "Pooled over all levels" also doesn't say pooled over what: all levels' Validation rows.
   - Cost: a reread.

7. **Line 20**, "A **Grouping column** splits results by its levels, such as `depot`."
   - Confusion: "levels" is not glossed. The docstring adds "(one of its values)". It is minor, but R15 depends on this word.
   - Cost: a moment.

8. **Lines 62-67**, R8: the old sentence "One row can count under several reasons" was cut to save characters.
   - Confusion: R7 says predict prints "counts by reason". Without that sentence, a reader whose reason counts add up to more than the row count will think something is wrong.
   - Cost: a moment while comparing with the old text. A real user would be stuck at the printout instead.

9. **Line 129**, W3: "If the card's first level for depot is North, compare depot coefficients with North. If a prediction row flags..."
   - Confusion: this one physical line is about 150 characters, unlike the rest of the file. The two instructions run together and are easy to misread as one rule. It is cosmetic, but it held my eye.
   - Cost: a moment.

### copilot/11-describe-and-comparing-runs.md

10. **Lines 18-21**, Terms: "...each measure week by week, and the parts R14 reads."
    - Confusion: a glossary entry points forward to a rule. Worse, "parts" is the word the new Split term (lines 28-29) uses for Training/Validation/Confirmation, and R14 also says "between parts". I first read "the parts R14 reads" as Split parts.
    - Cost: a reread, close to stuck.

11. **Line 41**, P6: "describe's adjusted associations, unusual rows or drift"
    - Confusion: "adjusted associations" appears nowhere else in the file. R14 says "partial correlation" and "Gaussian graphical model". The matching section title is only in the code and the T1107 report. I had to guess that "adjusted associations" and "Gaussian graphical model" mean the same table.
    - Cost: a reread and a guess.

12. **Lines 78-82**, R14: "partial correlation ... isolation forest or robust Mahalanobis distance ... population stability index"
    - Confusion: four methods beyond Green Belt, named with no hint of how to read their size. The guide gives PSI's 0.10/0.25 reading lines and says partial correlation runs from -1 to 1. The file says neither and doesn't point to the guide. "Say what it shows" leaves Copilot unable to say whether 0.27 is large.
    - Cost: stuck until I opened the guide.

13. **Lines 79-80**, R14: "`table:unusual-rows`, the rows least like Training"
    - Expected: rows from outside Training.
    - Confusion: the code (`steps_describe.unusual_rows_and_drift`, "rank unusual Training rows"; caption "the highest-scoring 1% of eligible Training rows") says these are Training rows, least like the other Training rows. The file's wording misstates what the table holds. T1107's own answer says it correctly: "the least like the rest".
    - Separately, the file doesn't say when robust Mahalanobis distance is used instead of isolation forest (only when `suite.add` names "mahalanobis").
    - Cost: stuck until I read the code.

14. **Lines 84-86**, R15: "each difference newer less earlier with its interval"
    - Confusion: the shortened phrase has no verb or article, and I parsed it twice. "Each difference is the newer run's score less the earlier run's" (the guide's wording) is clear.
    - Omission: the Report's own caveat ends "the difference is a description of these rows". R15 drops that half and keeps only "slightly flattering", which loses the point that the difference describes these rows only.
    - Cost: a reread.

15. **Line 83**, R15: "When both runs read the same Clean dataset and Split"
    - Confusion: "Split" here means the Split's settings, the same part for each row. The Term defines Split as a cut of rows, not settings, so "the same Split" across two runs was ambiguous until R16 said "Split settings".
    - Cost: a moment.

16. **Lines 73-74**, R13: "For 'which hasn't finished': run it to the end first, name a finished one, or set `null`."
    - Confusion: the old text said "tell the person to run that run to the end first". The new imperative reads as if Copilot should run it. Copilot can't, so it will either claim to have done so or stall.
    - Cost: a reread.

17. **Lines 158-165**, Output: "For P6 or P7, only sentences citing the given Artifact ids." Item 3 still says "Next: 'Run `run.go()`'".
    - Confusion: should a P6/P7 reading reply end with "Run `run.go()`"? "Only sentences" suggests no, but the list is numbered as if all three items always apply.
    - Line 154 compounds it: Steps say "When you know what changes", while a P6/P7 request changes nothing.
    - Cost: a reread.

18. **Line 42**, P7: "'Compared with': the paired difference"
    - Confusion: the guide says the paired difference runs only for explore runs, since a describe run fits no models. The file sits in a describe-focused document and doesn't say so. A reader comparing two describe runs would look for a paired difference that never appears.
    - Cost: a moment.

### Task TOMLs (dev only, not shipped)

19. **`tools/copilot_tasks/11-describe-and-comparing-runs.toml`**, T1107's good answer: "It shows which columns move together, not why."
    - Confusion: for a partial correlation, "move together" drops the "with the other columns held fixed" that the same answer stated one sentence earlier.
    - Cost: a moment.

## Sentences that claim more than their numbers show

- `copilot/10-a-run-s-models-afterwards.md:43-44`: "`run.model` refits from the original data, settings and seed, and prints which it did". The old text said "tries refitting". The new wording states as certain an action that can fail.
- `copilot/10-a-run-s-models-afterwards.md:74`: "`decision` appears only when the run stated the costs of each kind of miss". Read with R14's rest, it implies the column always appears once costs are stated. The docstring says a failed calibration check leaves no `decision` column.
- `copilot/11-describe-and-comparing-runs.md:79-80`: "`table:unusual-rows`, the rows least like Training". This misstates the set of rows as non-Training, rather than claiming too much about a number.
- `copilot/11-describe-and-comparing-runs.md:85-86`: "so each run's own score may be slightly flattering". "Slightly" has no number behind it. The same word is in `comparing.PAIRED_CAVEAT`, so the Report makes the same claim. Dropping the Report's "the difference is a description of these rows" makes the file's version read less bounded than the Report's.
- `tools/copilot_tasks/11-describe-and-comparing-runs.toml`, T1107's good answer: "so its values are spread more differently in the Confirmation part". PSI 0.27 is "large" by the guide's lines. The answer gives a direction with no size reading and no thresholds, so it reads as "significant" without a size.
- `docs/guide/population-stability-index.md:32-34`: "Read a value below 0.10 as stable, 0.10 through 0.25 as moderate, and above 0.25 as large." These are conventional cut-points stated as a reading rule. The guide follows with "These thresholds describe a shift", which partly hedges them. This text is unchanged by this ticket.

## The three costliest stops

1. **11:78-82 (R14).** Four beyond-Green-Belt methods are named with no size reading or guide pointer. Combined with stop 13, "the rows least like Training", which is wrong against `steps_describe.py` (they are the top 1% of Training rows scored as unusual), I was stuck until I read both the code and the guide.
2. **10:68-73 (R12/R13).** `card["conformal"]` is presented as "the share", but it is a dict, with the share at `["coverage"]`. R13's "that share" and "no class made it" lean on R12 and on the guide's cutoff idea. Stuck until I looked at `predictions.py`.
3. **11:18-21 with 41 (Terms "the parts R14 reads" and P6 "adjusted associations").** The forward reference collides with the Split's "parts", and the P6 phrase matches no term or table name in the file. Rereads and a guess before I could route a request.

Also noted, already in the ticket for 00-start-here's owner: its routing doesn't send requests about describe's new tables or the paired difference to file 11.

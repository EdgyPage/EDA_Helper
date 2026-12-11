Beginner reader report, ticket 32 (Copilot files 02, 05 and 08). Worktree: `.claude/worktrees/b432`. Diff against 72c9de4.

What a user sees in this diff is only the three Copilot files: copilot/02-writing-a-run-file.md, copilot/05-reading-a-report.md and copilot/08-choosing-models.md. The change to docs/copilot-eval.md is only task counts, and the rest is tests and tasks. No docstring, Report or guide entry changed. I checked the new teaching against docs/guide/process-capability.md, comparison-with-the-best.md, detectable-difference.md, nearest-site.md and location-clusters.md, and against eda_helper/survival.py and report_explore_models.py. CONTEXT.md was not opened, so no stops came from it.

## Stops

### copilot/02-writing-a-run-file.md

1. **L87-88**, R17: "`"radius_km"`, to count rows within it". I expected this to count rows near each row. The guide (docs/guide/nearest-site.md L11-21) and locations.py L131 say something else: the radius counts the **sites** from `sites.csv` that lie within that distance of each row. It also only runs when the Study has a `sites.csv` file, and this file never mentions `sites.csv`. As written the line is wrong, and Copilot would write a setting that silently does nothing. **Stuck** (I needed the guide to resolve it).

2. **L89-91**, R18: "`{"start", "end"}`, two date columns, plus `"censor_date"` (`"2026-06-30"`) if follow-up stops then; or `{"duration", "event"}`, how long, and whether it happened". Three things are missing:
   - It doesn't say that a still-waiting Unit is a row with an empty `end`.
   - It doesn't say that `censor_date` defaults to the data's latest date (survival.py L130).
   - It doesn't say what values the `event` column holds: yes/no, 1/0 or True/False.

   "If follow-up stops then" made me wonder whether every Unit is cut off at that date. **Reread, then stuck on the `event` column type.**

3. **L64**, R9: "A method named: ask its name; else `"auto"`." The `split` example that showed the `"method"` key was removed. Nothing now says which key takes `"auto"`, or what "a method named" means. **Stuck.**

4. **L47-48**, R3: "`smallest_difference` (in its units)", with W1 L107-108 setting `"smallest_difference": 0.05` on the yes/no Target `late`. What are a yes/no Target's units? I guessed that 0.05 means 5 percentage points of the late rate, but nothing confirms it. **Reread.**

5. **L48**, R3: "`spread_by` (a column to read its spread across)", with W1 using `"spread_by": "week"`. The guide says this should be a column that groups rows into periods (batch, shift, date part), and that a yes/no Target needs it before spread can be read at all. I couldn't tell whether "week" must already exist as a column or is a grain the Toolbox derives. **A moment.**

6. **L120-121**, W1: `"location_clusters": {"store": 8}` beside `"locations": [{"name": "store", ...}]`. Only from the example could I work out that the key is the location's `name` and that 8 is the number of clusters to look for. R17's "per location" doesn't say so. **Reread.**

7. **L70-71**, R11: "`"capability:<column>:<LSL>:<USL>:<target>"` (lower and upper spec limits, then any value aimed at; leave an unknown limit empty: `"capability:fill_time::9"`)". "Any value aimed at" took a second to read as the target value. The guide also says the target is optional and changes no index, which this line doesn't say. "Unknown limit" made me ask whether an empty limit means "I don't know it" or "one-sided spec"; the guide means one-sided. **A moment.**

8. **L66-67**, R10: "`"sum"` and `"product"` more". The old text said "two or more"; "more" now reads as "more than two". **Reread.**

9. **L79-80**, R14: "`periods` is `{"grain": "week", "notes": ""}`, or `"day"`." The trailing `or "day"` is detached from the key it belongs to. **A moment.**

10. **L22**: "**Derived set**: a column a run kept." The trim removed "made" and the Period-column example. Every run keeps columns, so the term no longer says what sets a Derived set apart. **A moment.**

11. **L87**, R17: "`"terms"`, the terms kept per text column". Only W1's `"terms": 80` showed me this is a count. "`"word_pairs"` and `"tfidf"`, text columns" doesn't say what either one adds. **A moment.**

### copilot/05-reading-a-report.md

12. **L112-114**, R15: "Ppk: the nearer limit's distance; Cp, Cpk: the same, spread within weeks". The Ppk gloss stops halfway: the guide's definition is the nearer limit's distance from the mean over 3 overall SD. "Against the Report's reference" is never defined; capability.py shows it is 1.33. The line also skips the percentile method (shape not normal) and the one-sided case (Pp and Cp don't show), so Copilot may go looking for indices the Report doesn't give. **Reread.**

13. **L116-118**, R16: "Benchmark (best and most consistent), Erratic best (best, not consistent), ...". The guide and best_level.py say "**tied for** best" and "**tied for** most consistent". I read "Benchmark" as "the single best and steadiest level", which contradicts the same rule's "not shown to run worse ... (never the same)". **Reread.** This is also listed under claims below.

14. **L87-90**, R6: "Quote its detectable difference, which its rows would have found 80% of the time." "Found" means detected by a two-sided test at the run's level, which I worked out from the guide. The rule also reads as if every not-detected sentence carries a detectable difference. Per the guide, the power check runs only where `smallest_difference` is stated (and in the Segment table), so R6 and R4 ("the Report doesn't give it") can pull against each other. **Reread.**

15. **L119-120**, R17: "quote each share without the event at a day, with its interval". It doesn't say which days. **A moment.**

16. **L48-49**: "a censored Unit, still waiting at the data's end, counts until then". survival.py also censors Training's follow-up at the Split's cut and at `censor_date`, so "the data's end" isn't always where censoring happens. **A moment.**

17. **L102-103**, R11: "AUC or Harrell's C (share of pairs ranked rightly; 0.5 is chance)". For AUC, "pairs" means one yes row against one no row, and the line doesn't say so. **A moment.**

### copilot/08-choosing-models.md

18. **L112-114**, R13: "0.5, the Kaplan-Meier baseline's, is chance". I had to reread to get "the baseline's score is 0.5 by design". The Report's own sentence (report_explore_models.py L134-139, "0.5 is a coin's toss, which the baseline scores by design") is clearer. **Reread.**

19. **L27-30**: `cox` (a time-to-event Target) is listed among the always-run models. The file doesn't say which other always-run models, if any, also fit a time-to-event Target, so P1's "only cox" left me unsure what the default fits there. **A moment.**

## Sentences that claim more than their numbers show

- **copilot/05-reading-a-report.md L117**: "Benchmark (best and most consistent)". This drops "tied for". The data only show the level isn't clearly worse than the best, not that it is the best. The same applies to "Erratic best (best, not consistent)" and "Steady but off target (consistent, not best)".
- **copilot/02-writing-a-run-file.md L87-88**: "`"radius_km"`, to count rows within it". This isn't an overclaim but a misstatement of what the setting computes: it counts sites, not rows.
- No new overclaim in a Report or guide sentence. The guide entries I read hedge properly ("It may be the process to copy", "not shown to be worse", "read ... not as a pass or fail").

## The three costliest stops

1. **02 L87-88 (R17 `radius_km`)**: the text is wrong. It counts sites within the radius, not rows, and it needs `sites.csv`, which the file never mentions.
2. **02 L64 (R9 "A method named: ask its name; else `"auto"`")**: with the `split` example gone, nothing names the key this sets.
3. **02 L89-91 (R18 time-to-event Target)**: it doesn't say that an empty `end` is censored, what `censor_date` defaults to, or what the `event` column holds.

A close fourth: 05 L116-118 (R16 dropping "tied for").

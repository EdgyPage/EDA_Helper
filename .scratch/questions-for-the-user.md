# Open questions for the user, from the 0.3 and 0.4 build tickets

**Answered 2026-12-09: the user took every recommendation.** The changes are 0.4's ticket 37, 26's Comments (Q8, Q27) and 0.3's 35 (Q39 to Q41).

Compiled from the Comments of the 0.3 and 0.4 build tickets (the 0.3 beginner-reader reports hold no further unfixed items). Gaps G1 to G8 of the 0.4 map are already answered ("All as you said") and are left out. Each recommendation is the tickets' own reasoning where they give one.

## Run file keys and ranges

1. 0.4-03 (and 0.4-02): Names, defaults and refusals of the new Run file keys (`experiment`, `forecast`, a Target's `better`, `smallest_difference`, `spread_by`, `censor_date`, `columns.locations`, `columns.keep_levels`, the new feature keys) were drafted for you to check once. Recommended: accept them as drafted because they follow the Run file's existing shapes and the tests pin them; change a name only if it reads wrongly to you.
2. 0.4-07: Two things have no Run file key: the horizon for the restricted mean survival time ("unless the Run file gives another" is in the guide, but `HORIZON_DAYS` is fixed) and where a `first_date` comes from. Options: add keys, or make the guide say the horizon is fixed. Recommended: make the guide say it is fixed because a new key adds a setting nobody has asked for.
3. 0.4-09 and 0.4-24: A latitude or longitude of 0 is read as missing, so a real place on the equator or the prime meridian is lost (each column is read alone). Options: keep it, or read the pair together so only (0, 0) counts as missing. Recommended: keep it for 0.4 because a pair check needs both columns' profile at once and such places are rare in the work data.
4. 0.4-03: With two Factors, which groups does `planned_shares` describe? Recommended: the first Factor's levels only, said in the Run file's help, because shares per combination are not asked for anywhere else.

## Models and search

5. 0.3-38: Where a model's searched settings are shown. The board does not show the settings halving tunes, and a winner's own terms cannot be read in one place. Options: add them to the board, or leave them to the model card. Recommended: leave them to the model card because the board is already wide.
6. 0.3-38: The search's added cost per searched model (one card and Segment evidence) may need thinning, or a bound. Recommended: keep the allowance of operations (`suite.budget`) as the only bound because you already chose it (G3, G15).
7. 0.4-11: The baseline says "which every model should beat". Strictly it is a check, passed only by more than the interval's width. Recommended: reword to "a model should beat it by more than its interval's width" because that is what the code checks.
8. 0.4-11 and 0.4-26: The cox row's family name `survival` sits beside CONTEXT.md's avoided word "survival time". Ticket 26 owns the settling. Options: `survival`, `time to event`. Recommended: `time to event` because that is the glossary's word.
9. 0.4-11: The short symbols `m_t`, `m_tc`, `k_km` in the stated costs were kept (review declined renaming them). Recommended: keep them because they are internal to the cost table.
10. 0.3-45: Do two runs' models count as the same model when they have the same name and Predictors but different settings? Recommended: yes, pair them and say so in the Report because the Predictors decide what the model is.
11. 0.3-45: Leave `large_miss_share` out of pairing (each run counts misses past its own 90th percentile, so the two shares count against different lines)? Recommended: leave it out, as built, because the two lines differ.
12. 0.4-07: Which two levels does the RMST difference and hazard ratio compare, and should a horizon past a group's last day warn? Recommended: the best and worst by the Target's `better`, with a warning for a horizon past the last day because the number is then read off nothing.

## Report wording

13. 0.3-45, 0.4-18, 0.4-20: The numbers print as "95.0%" (`level_text`) and with mixed digits (`number_text`), and the unit is missing in the median sentence (the Target's unit is not carried). Recommended: print "95%", one precision per sentence, and add the unit to the paired median sentence because the stray ".0" and the missing unit are what a reader trips over; one small fix in those two shared helpers.
14. 0.3-45: In a "less" sentence the interval is flipped and may cross 0; "slightly flattering" and an unconditional "narrower" are pinned by tests. Recommended: say "about the same" when the interval holds 0, because the sentence would otherwise claim a change that is not shown.
15. 0.3-38: "does about as well" and "just as good a choice" are written where the interval holds 0, which does not show the two are equal. Recommended: say "no difference was shown" because that is all the interval says; likewise word the case where the plain fit is clearly better on Confirmation.
16. 0.4-04: Capability claims: "the process shifted" on one rule-1 point, a 0-to-0 interval at zero rows outside, "Cpk well above Ppk", the Cp/Cpk counterfactual, and "benchmark" (against CONTEXT.md's Avoid list). Recommended: soften the first (one point is a flag, not a shift) and rename "benchmark" to "reference" because the glossary avoids it; keep the others.
17. 0.4-05: The detectable-difference sentence's claims ("alike"), TOST fixed at 5% whatever the run's level, and the Holm level named in the Report (ticket 13). Recommended: state the 5% in the sentence because a reader assumes the run's level.
18. 0.4-06 and 0.4-17: "Other" counts in comparisons and may tie for best but is never named best, reference or most consistent; a best is named even where every Segment ties; `tied_for_best` and `difference_from_best` appear with no `better`. Recommended: name no best where every Segment ties, and say why "Other" is never named, because a name there would be meaningless.
19. 0.4-06: The readings' advice ("The process to copy", "Find what its good days have", "A centering fix") and the sentence "Steady but off target" for "Other". Recommended: keep the advice but add "may" because a spread comparison does not show cause.
20. 0.4-07 and 0.4-10: Claims in the survival and forecast sentences: cox "at any moment", RMST without "on average", the median as a counted fact; seasonal naive's "adds nothing", "beat" read from one Validation window, an 80% interval wider than the model's 95% on white noise. Recommended: reword each to what is measured because each overstates by a word.
21. 0.4-10: Keep seasonal naive on white noise when a level method has half its MAE? And the line "If the weekly pattern of the last n weeks continues" beside "no sign of a pattern". Recommended: keep seasonal naive (it is the reference), and drop the "continues" line when no pattern is shown because it contradicts the sentence next to it.
22. 0.4-15: SRM and balance warnings' verdicts, "widens the intervals to match", and Lenth's "pass" with no multiple-comparison note; `design`'s Factors have no check of random assignment. Recommended: add the multiple-comparison note and say randomisation is taken as stated because it cannot be checked.
23. 0.4-20: Experiment chart choices: a second Factor of more than 8 levels is refused in the interaction plot (the palette's 8 colours), the non-Lenth Pareto divides by interval half-width (its line is 1), and "stands out" rests on Lenth's sparsity assumption. Recommended: keep them, and say "percentage points" for a percent Target's effect, because 8 colours is the limit of readable lines.
24. 0.4-22: Effects best-level wording: "the best site" said flatly beside ties, the overall p inside the Benjamini-Hochberg family, and "same step" when a pair is found again. Recommended: say "tied for best" where there are ties because the data cannot separate them.
25. 0.4-08, 0.4-09, 0.4-12, 0.4-18: Smaller claims left open: the text-feature Confirmation sentences have no pass rule; "says little about new places"; "the same as checking every site" at ties; "No row was left out" beside Units; the forecast caption's unqualified band and coverage claims; the "effective rows" word for the weighted Pareto interval. Recommended: add a pass rule in one line and qualify each claim with "usually" because each is true only on average.

## Statistics guide

26. 0.4-02 to 0.4-22: Does every guide entry keep the line "Source checked: no"? Recommended: keep it because it is every entry's convention and says honestly that no source was checked.
27. 0.4-11 and 0.4-26: `docs/guide/cox.md` should describe the library's multi-Predictor cox scored by Harrell's C, and `baseline-model.md` should cover a time-to-event Target (ticket 26 owns it). Recommended: yes, both, because the entries now describe the old behaviour.
28. 0.4-10, 0.4-12, 0.4-18, 0.4-20: New entries asked for: Ljung-Box, a section on the weighted Pareto interval (and `pareto_chart` in "Runs as"), the place hexbin, the half-normal plot and the Pareto of standardized effects; a pointer from the process-capability entry to its chart. Recommended: add all four short entries and the pointer because each is a word the Report now prints.
29. 0.4-09: Haversine's level in the guide (Black Belt or Green Belt). Recommended: Green Belt because it is a distance formula needing no statistics.
30. 0.4-08: The plain odds against the formula in the text-feature entry, and guide sentences describing wiring the ticket defers. Recommended: give the plain odds first and the formula second, and cut the sentences that describe unbuilt wiring because they are untrue until 14.

## Glossary words

31. 0.4-02: The CONTEXT.md definitions beyond the bare words ("experiment", "Factor", "Most consistent") need your check; open points are whether forecast is a Workflow (the Workflow list and an entry), which spread "Most consistent" uses, the Factor entry's causal claim, and `smallest_difference`'s missing entry (0.4-05). Recommended: forecast is a Workflow (ticket 23 builds it as one), "Most consistent" reads the raw spread (as built), and the Factor entry says "the change goes with" not "causes".
32. 0.4-02: `INTERVAL_Z` is fixed at 95% against the run's Confidence level; 10,000 values for the percentile method; what "checked as the same place" does in `locations`. Recommended: tie the interval to the run's level because the Report otherwise shows 95% for an 80% run; keep 10,000 as a cap because larger data is sampled.
33. 0.4-05 and 0.4-06: Public names `is_alike`, `power_to_find`, `means_are_alike`, and the argument `level` (the confidence level, pinned by tests). Recommended: keep them because the tests pin them and renames cost more than they help.

## Copilot

34. None open. The 0.3 and 0.4 Copilot rounds are compressed into 0.4-35 by your decision of 2026-12-08, and no ticket Comments hold an unanswered Copilot question.

## Other

35. 0.4-35: The Toolbox version for this release. Recommended: 0.4.0 because it adds whole new Workflows; the build never raises it itself.
36. 0.4 map, "Not yet specified": CI's 30-minute job budget (oldest-version jobs were cancelled at 30 minutes). Options: raise the budget, or split the jobs further. Recommended: split further because a higher budget only delays the same failure.
37. 0.4-03: After a run, the README, `new_run` docstring and notebook say experiment and forecast "aren't built yet"; and a time-to-event Target is read by no Workflow yet. Recommended: leave until 27 and 28 land, then drop the sentence, because it is true until then.
38. 0.4-20: Which level is "first" for an effect and what sign the effect has (the row name does not show which level is subtracted). Recommended: name the subtracted level in the row because the sign is unreadable without it.
39. 0.3-35: Where conformal quantile regression's fits don't converge (as on the example's order_value), the intervals fall back to the absolute Validation misses, and the table's caption says so. Recommended: accept, because the fallback is still a valid conformal interval, only wider.
40. 0.3-35: In the Data packet, `coverage` means the target share in prediction-intervals-* but the measured share in confirmation-coverage-*, and `quantile` holds a half width. Recommended: rename to `target_coverage`, `measured_coverage` and `half_width`, because one word with two meanings misleads a reader of the files.
41. 0.3-35: The Report says a baseline covers "100.0% (100.0 to 100.0)" with no reason, and calls the interval "uncertainty interval" where the guide says "confidence interval". Recommended: say why a baseline's band covers everything, and use the guide's word, because both stop a reader.

## Count per section

- Run file keys and ranges: 4
- Models and search: 8
- Report wording: 13
- Statistics guide: 5
- Glossary words: 3
- Copilot: 0 (one note, no open question)
- Other: 4
- Models and search, Report wording (0.3-35, added by the maintainer): 3
- Total: 40 questions

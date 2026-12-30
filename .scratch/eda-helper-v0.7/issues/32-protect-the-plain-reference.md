# 32 · When does one model replace another

Type: research
Status: open
Blocked by: 04, 28

Design decisions · [D39](../decisions.md#d39---q4), [D40](../decisions.md#d40---q5)

## What to measure

On fresh assignments compare the existing ranking with mean squared error for numeric outcomes and Brier loss for Boolean probabilities. Include all-feature plain linear or logistic fits, the best current shared model, conditional transforms, partially pooled slopes and hard routing with the same eligible source information and fitting budget. Test local comparisons and full sets. Derive a practical improvement threshold relative to the incumbent, measure stability across internal resamples and test an override. Fix the protocol before the main run.

**Two findings pull apart, and this ticket settles them.** D39 prefers the simpler model where the gain is unsure. 04 found that a strict bar on Validation loses
1.3 points at 5,000 rows and 10.1 at 1,200, and spares under 1 false split in 100. Measure a strict bar, a loose one and a bar that depends on the rows, on the same tables,
and put the price of each in points caught and in false finds.

**The lean, by the user** ([D50](../decisions.md#d50---round-1-of-2026-12-29-and-what-moves-to-08)): towards the gain inside the search, and towards the simpler choice when the finished set meets the one-model rival. This ticket sets the numbers, and says what each lean costs.

**One rule for the whole search.** It is asked at every branch, of a term, a curve, a ratio and a split alike, and again of the whole set.

## Scope

It touches no product code, so it runs on a research branch before 0.6 is done. Its scripts start from 04's and 28's. Uses D32, D34 and D35. Preserve older rankings until the comparison supports a change. Hand the tested default and override semantics to 15 and 36.

## Done when

Report paired uncertainty, support, fit counts, Training gaps, complexity, sensitivity to units, split order and irrelevant predictors. Include rare outcomes, ties, no split and overlapping fitting samples. Respect Units and time. Measure false alarms, missed relationships and power. Keep Confirmation frozen. Report missed bars honestly. Do not tune the margin on public benchmarks or apply D34’s grid margin to individual replacements.

## Comments

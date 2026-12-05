# A claim's test and p-value

Type: grilling
Status: resolved
Release: 0.3
Blocked by: 32, 34

## Question

How does `Claim` record the test that ran and its p-value, as the Holm and Benjamini-Hochberg
guide entries say a claim shows? Graduated from the fog by round 5 (the new measures with
intervals in tickets 32's permutation importance and 34's cost at a threshold, Q13 and Q20) and
round 6 (36's detectable difference reads each claim's interval and the level it is judged at,
Q5), the user's answer of 2026-12-05. Settle the fields `Claim` gains (the test's name, its
statistic and p-value, the level it is judged at), which claims carry them (every grid claim, and
which of the new measures), where a Report shows them (beside the interval, never leading it:
sizes in business units lead), how Holm's and Benjamini-Hochberg's adjusted values are shown, and
the Source-line work it goes with (ticket 14).

To be built beside 32 and 34 in 0.3, and read by 36's detectable difference in 0.4.

## Comments

## Answer

Resolved 2026-12-05 by grilling (round 8, `.scratch/eda-helper-v0.2/round-8.md`, Q9 to Q13): the user answered "all as you said", so every recommendation is the decision.

### Q9 - How a claim records its test

`Claim` gains one field, `ledger_id`, naming its Test ledger row, which already holds `method`, `p_value`, `adjusted_p_value` and `family`. The p-values live in one place, the ledger, so a claim and its ledger row can't disagree. The level a claim is judged at follows from the row's family (5% for exploratory, Holm's level for declared), which is what 36 reads.

### Q10 - Which claims carry one

Every claim that comes from a hypothesis test: the grid's, the declared hypotheses' and their Confirmation checks, Segments' found p-values, period tests, and 26's interaction gains. A measure with only an interval (a model's score, permutation importance, cost at a threshold, conformal coverage, a capability index) carries none, and neither does effects' graph check, which judges a strength against its threshold and gives no p-value at size: its interval is the evidence, and the Report shows no p-value for it.

### Q11 - Where and how the Report shows it

After the interval and n, in the guide entries' form: "(95% interval $9.50 to $26.50, n = 1,200; p = 0.004, 0.012 after Holm's adjustment over 3 declared hypotheses)". An exploratory claim says "after Benjamini-Hochberg over 140 tests". Below 0.001, "p < 0.001". The size in business units still leads the sentence, the p-value comes last, and no word judges it ("significant" stays banned). The claim links its Test ledger row.

### Q12 - Source lines (ticket 14)

A graph drawn for a claim names the claim's test and its Test ledger row in its Source line (and the SVG's `<desc>`), with no p-value on the graph itself, so a graph stays about sizes.

### Q13 - The guide's promise until 0.3

The Holm and Benjamini-Hochberg guide entries are changed now (v1) to say the Test ledger shows the p-value and the adjusted one, since a guide entry says what the code does today; this is built separately as v1 build ticket 66. 47 gives the claim sentence back to those entries when it is built.

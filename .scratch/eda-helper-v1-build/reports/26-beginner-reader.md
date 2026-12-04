# Beginner reader: ticket 26, the test grid

2026-12-04, `.claude/agents/beginner-reader.md` on Opus. It read the 19 new guide entries in
`docs/guide/`, the claims and Test ledger notes of a seeded run of `grid_of` on the test file's
synthetic columns, and the docstrings and user-facing strings of `eda_helper/suite_tests.py`.
It advises only; what changed is in the ticket's Comments.

## Stuck

1. welch-t: "It always runs, and never instead of the pooled t-test chosen by a check of the
   spreads" read as the opposite of what is meant, and the paired t-test "runs in its place"
   broke "always runs".
2. A claim: "omega squared -0.00661 (95% CI 0 to 0)": a negative share, outside its own
   interval, and an interval that looks certain.
3. wilcoxon-signed-rank: "lean" meant symmetric in one sentence and shifted in the next.
4. suite_tests.py's docstrings cite ADR 0001, v1-17 Accept B, Q81, G7, G8 and v1-06, which
   don't ship.

## Guessed

5. The claims print shares as fractions ("-0.0525") where two-proportions and chi-square
   promised percentage points; the guides' examples carry "$", the claims bare numbers; the
   claim said "the Predictor's 25th" where the guide said "staff's 25th".
6. "yes less no, difference in shares of yes": the first yes is weekend's, the second late's.
7. Spearman read "as a difference in distribution", though a correlation has no groups.
8. "late by staff ... Welch's t-test": the effect is a slope and the test compares staff
   across late's levels.
9. fisher-exact: "Its statistic is the chance of the table seen" reads as its p-value.

## Reread

- paired-t: "it finds a smaller gap" (means detects); "A pair" used for the Target and
  Predictor beside paired rows.
- games-howell: "After Welch's ANOVA says the levels' means are unlikely to be all alike", then
  "whatever that test's p-value".
- "more than 25 times its squared skew": more than 25 times what?
- suite_tests.py: "those two" after naming three; tier "always" on paired_t, which runs only
  on paired rows; "where the two part" for disagree.
- "counted once with it in the adjustment": which adjustment?
- p-values in scientific notation in claims, decimals in the guides; "W" for Levene's,
  Brown-Forsythe's and Wilcoxon's statistics; two-way-anova's Runs as written differently.

## Reads as wrong

- welch-t: "Where both Welch's and Mann-Whitney's assumptions fail, the claim is shown
  greyed": Mann-Whitney checks no assumption, so that can't happen.
- welch-t and correlation-test: "the claim says ... read Mann-Whitney's/Spearman's", but the
  claim didn't carry the main test's note.
- spearman-test: SciPy's p-value "accurate past about 500 rows", run at n = 300 unremarked.
- Example numbers that don't add up: correlation-test's p, spearman-test's p, f-two-variances'
  p and interval, one-variance's two intervals.

## Says more than its numbers show

- "The groups' spreads differ (Brown-Forsythe p = 0.003)": a p-value stated as fact.
- brown-forsythe: "It assumes nothing about the shape".
- fisher-exact: "within about 0.01 of the exact one", stated as certain.
- The disagreement sentence: "so the result leans on how the values are spread", a cause read
  from p-values that may sit either side of 0.05.

## Costliest three

1. welch-t's garbled policy sentence.
2. The negative omega squared with "95% CI 0 to 0".
3. Units: fractions for points, bare numbers for dollars, "the Predictor's" for the column.

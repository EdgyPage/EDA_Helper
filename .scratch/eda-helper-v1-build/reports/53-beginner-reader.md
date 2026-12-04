# Ticket 53: beginner reader's report

2026-12-04, Opus, on the twelve entries ticket 53 changed most: leads, adjustment-sets,
if-the-drawn-graph-is-right, e-value, robustness-value, anderson-darling, total-effect-model,
games-howell, smearing, block-bootstrap, welch-t and vif-pruning. Advisory; the reader returned
its report as text and this file records it, with what was done (**Done**) or left (**Left**).

It recomputed the E-value (7.26, 3.0), the robustness value (13.9%, 7.6%), A² per row, the VIF
pair threshold, the arch block length, the Games-Howell p (0.0001) and Welch's p: all right.

## The three costliest stops

1. **"Per unit" examples against the 25th-to-75th percentile contrast** (adjustment-sets,
   if-the-drawn-graph-is-right, against total-effect-model). **Done:** both examples now use
   total-effect-model's contrast wording and numbers.
2. **Leads' column check** doesn't say why the Segment's median miss is taken off, nor what a
   miss is for a yes/no Target. **Done:** both added, from `leads.py`'s docstring; the large
   misses' overall share is now said to be 10%.
3. **Splitting protects Segments but not clusters** (leads, Going further), with no reason.
   **Done:** the reason added (clusters are drawn to differ on the columns tested; Segments are
   picked by misses fresh rows don't share).

## Overclaims

- Total-effect-model's O-set "smallest variance" lacked "in large samples ... independent
  noise". **Done.**
- Total-effect-model's 20-day example showed no warning though the entry says one is given
  under 30 days. **Done:** the example now says the warning follows.
- The fixed Lead sentence "No column we have explains the gap" says more than its check (one
  model of the misses closes under half the gap). **Left:** the wording is `wording.py`'s fixed
  sentence (v1-25 Q77), not the entry's; for the user.
- Welch-t quotes "Brown-Forsythe's test finds the groups' spreads likely differ (p = 0.003)",
  reading a p-value as a chance. **Left:** the sentence is `suite_tests.py`'s, quoted as the
  Report gives it; for the user.
- Block-bootstrap's intervals are labelled 95% while its own trial shows about 89% coverage at
  300 values. **Left:** the entry already says the interval is likely too narrow; the label is
  the Report's.

## Smaller stops (left, noted for a later wording pass)

- leads: "crossed with time" not explained; two "so"s in one sentence; "skill" ratio or
  difference; "scored with the overall model".
- adjustment-sets: "marked as recorded before the exposure", marked where.
- if-the-drawn-graph-is-right: "times run against a drawn link"; "twice as strongly" as what;
  "in one direction" means only something unmeasured, not a wrong arrow.
- e-value: a risk ratio "with the exposure" for a numeric exposure; the example's ratio not
  shown.
- robustness-value: which variation is "left unexplained" in the exposure; "Data packet".
- anderson-darling: "41 behind" (AIC points); the "so" after the 2.5 critical value.
- total-effect-model: "HC3", "HC0" unglossed; four-figure contrast ends.
- games-howell, robustness-value, block-bootstrap: sources that are code files (SciPy's
  `_hypotests.py`, sensemakr's `sensitivity_stats.R`, arch's source) are hard for a Green Belt;
  kept, since they were the free pages that state the formulas.
- smearing: Duan (1983) isn't cited; Duan's factor rests on a 2026 arXiv paper's appendix and
  a PMC review. Kept: Duan's paper isn't freely readable.
- welch-t: the yes/no Target's percentile contrast isn't from a t-test; the "at least 30 rows"
  half of the rule has no source (a Toolbox convention, on the whiteboard).
- vif-pruning: "dropped" where only proposed for dropping.

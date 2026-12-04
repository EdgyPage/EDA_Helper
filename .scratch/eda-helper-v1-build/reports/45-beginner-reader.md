# Beginner reader: build ticket 45, explore's Report

2026-12-04, `.claude/agents/beginner-reader.md` (Opus), run on the example Study's explore
Report (`<scratchpad>/r45/run1/study/run-explore-first-look-explore-1/report.html`: three
Targets, order_value a number, late a yes/no, priority an ordered category), its Data packet
and `eda_helper/report_explore.py`. The stops are ranked worst first, each with what was done.
Stops in other tickets' text are at the end, as hand-ons.

## Stops in this ticket's text

1. **Stuck: the Confirmation part's graphs said "on the Validation part".** The model-errors
   and Segment-gaps charts drawn from `table:confirmation-scores-<t>` and
   `table:segments-confirmation-<t>` kept ticket 24's wording ("How far each model misses
   order_value on the Validation part", "Scored on the Validation part", "over every
   Validation row"). *Done:* a chart drawn from the Confirmation part's scores names that part
   in its title, caption, graph and method (`_on_the_confirmation_part`); a test holds it.
   *Not done here:* the Segments note "Found by searching these same Validation rows" is
   `segments.FOUND_NOTE` (hand-on to 41/36).
2. **Reread: "Columns a transform of prepare's pairs, ...".** *Done:* "prepare transformed
   some columns, and explore reads both the column as read and its transformed partner;
   Distributions shows each pair side by side. explore proposes no transform of its own."
3. **Reread: "Share of the gap the columns close: −0.3739".** *Done:* the Leads lead-in says
   what 1 and below 0 mean, and a negative share reads "−0.3739, below 0, so none of it".
4. **Minor: "13.94 percentage points" in a ranked line beside "0.139" in its claim.** The
   ranked lines and the effect-size graph write a yes/no Target's share in percentage points
   (ticket 26's note); the claim's sentence is ticket 26's (hand-on).
5. **Minor: "Measures in the Target's own units (priority's units)".** An ordered Target has
   no effect in its units, so none is drawn on that axis; the caption is ticket 24's
   `effect_sizes_chart` wording (hand-on).
6. **Minor: "over 2.001 years of history".** *Done:* one decimal, "2.0 years".
7. **Minor: large_miss_share and calibration unexplained; the ranking mixes measures (a 25th-
   to-75th change beside a largest level gap).** Not done: the ranking's order is ticket 26's
   (v1-17 Q81, by the effect in the Target's units); the measures' meanings are the guide's
   `segment-error-measures` and `calibration-curve` entries, linked from the Models part.

## Stops in other tickets' text (hand-ons)

- **41 / 36 (steps, segments):** the Confirmation re-scoring promised "the worst-looking one,
  re-formed on the Confirmation part's rows" holds only "overall" for late and misses
  order_value's worst Segment; `FOUND_NOTE` says "Validation rows" in a Confirmation table;
  "items > 3.5 and items > 4.5" is a redundant rule; two_way_anova's claim doesn't name its
  second factor; "items's".
- **31 (Run plan):** "This run's Report will have 6 sections for 3 Targets" where the Report
  has three Target sections; the "order_value by site" rows read as sections.
- **35 (models):** "19,776 of 28,915 training rows ... left out" (32% of Training, 4% of
  Validation) and the Box–Cox Proposal's "on 19,776 sampled Training rows" don't say whether
  these are complete rows or a sample; `skill` beside `skill_against_baseline` (the baseline's
  own skill −0.010); priority's AUCs all near 0.50 with no sentence saying no model beats the
  baseline; the Box–Cox entry it cites isn't in the Methods appendix.
- **38 (shell):** "4 Proposals still open, waiting for its Decision" after the Confirmation
  part was opened: can such a model still be confirmed fairly?
- **25 (associations):** Cramér's V estimates outside their own 20-resample interval.
- **23 / 24 (graphs):** the fit table's n column (40,346) against its caption's 40,455; two
  fits with aic_rank 1 and "among its kind" undefined; a moving range above its limit isn't
  flagged.
- **21 (Lead wording):** "No column we have explains the gap ... Something here may not be
  measured" where the Segments are large orders, and misses grow with order_value's level.

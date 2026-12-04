# Beginner reader: build ticket 47, effects' Report

2026-12-04, `.claude/agents/beginner-reader.md` (Opus), run on the effects Report a test run
writes over ticket 43's synthetic three-Node Study with three Causal graphs (the third adds an
unmeasured Node, `weather`). Read as text. The stops are ranked worst first, each with what was
done about it; "hand-on" means the sentence is written outside `report_effects.py` and the
ticket named is asked to change it (ticket 47's Comments, "For other tickets").

1. **Stuck: claims don't name their graph.** The Summary's claims all open "If the drawn graph
   is right and complete", with no graph named, so claims identical under two graphs read as
   repeats; the Segment block was one flat list. *Done:* the Segment block and the
   Confirmation part now sit under one "Under causal-graph-N" heading per graph. *Hand-on 43
   (and 38):* the claim's text, which the Summary shows, should name its graph.
2. **Stuck: causal-graph-2's staff estimate.** The graph draws no path from staffing to the
   Target, yet its estimate reads "If the drawn graph is right … changes by −1.486", and the
   warning that the data contradict that graph sat only in a table caption. *Done:* under each
   contradicted graph's heading (every Unit and Segments), "The data contradict causal-graph-2
   (chip), so each estimate under it rests on a graph the data disagree with: read it as a
   check of the graph." *Hand-on 30/43:* word a no-path estimate as a check, not an effect.
3. **Stuck: the check's threshold.** "strength 0.159 (95% interval 0.015 to 0.297) … below the
   threshold 0.405, as the drawn graph says" read as agreement despite an interval above 0.
   *Done:* the checks section now says how a pair is judged: its threshold is 0.02 or twice
   the noise floor, and a strength below it, even with an interval above 0, can't be told from
   chance at that many rows, so it doesn't contradict the graph and doesn't show the pair
   unrelated. *Hand-on 15/21:* "as the drawn graph says" and the search's "correlation r" (a
   strength, from 0 to 1) and which part each figure is from.
4. **Reread: "Units passing on days" for items**, a column with a Unit key, because the model
   is clustered by day. *Hand-on 30* (`is_keyless=day_column is not None`).
5. **Stuck: why causal-graph-1 holds items and site fixed for staff** (the precision set); the
   blank minimal set reads as "not computed". *Hand-on 14/30.*
6. **Reread: the Confirmation part** gives no verdict on whether an estimate held up, and the
   steps differ between the parts. *Done:* one "Under" line per graph. *Hand-on 43:* a
   per-unit comparison and a verdict.
7. **Stuck: Primary against Exploratory**: every claim is Exploratory though the Objective asks
   the staff question. *Hand-on 38:* say no hypothesis was declared.
8. **Reread: the Run plan** says 2 Target sections; the Report has 3 (reached the end), and
   its columns are explore's. *Hand-on 31.*
9. **Reread: the search section**: depth 2 against the guide's 4, "strength 0.3238" at four
   figures, two names for one measure. Left: the depth sentence gives the depth reached, and
   the inside-Node strength is `number_text`'s four figures, as every table shows it. *Hand-on
   15:* say why the search stopped where it did.
10. **Reread: the Calendar Node Proposals**: "for  (change:" with nothing after "for", and what
    accepting records. *Hand-on 38* (empty `columns`) *and 14.*
11. **Reread: "formula … not yet checked"** beside the guide's "Source checked: yes". *Hand-on
    30/53:* `SENSITIVITY_FORMULAS_CHECKED` and its test turn together.
12. **A moment: reached the end cites the delivery_days tables.** *Hand-on 43* (its rows live
    in the first Target's table).
13. **A moment: graph boxes give no units.** Left: a box holds 26 characters; the effects chart
    beside it names the units.
14. **Small wording**: "1 pair … for none of them" (21), "None of the 1 pair" (43), "4 Proposals
    still open, waiting for its Decision" (38), "hide part of the how items affects" (14),
    "−0.0 percentage points" (30). *Hand-ons* as named.
15. **Reread: the OLS, Logit and Benjamini-Hochberg entries' "When"** cover only explore.
    *Hand-on 54.*

## Overclaims

- "Under causal-graph-1, the data support every drawn edge the search tested." *Done:* now "the
  search found no drawn edge that the data don't support."
- "below the threshold 0.405, as the drawn graph says": answered by the threshold sentence (3);
  the step's wording is hand-on 15/21.
- causal-graph-2's estimates under a contradicted graph: answered (2).
- The Calendar Proposal's "would count that shared movement": *hand-on 14* ("could").
- "The Confirmation part is opened once, so it is a fair check": *hand-on 43*, with (6).

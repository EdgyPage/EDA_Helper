# Beginner reader: ticket 25, the Statistics guide

2026-12-04, `.claude/agents/beginner-reader.md`, reading the 14 new guide entries (the eight
Ideas and six Methods in `docs/guide/`), `eh.guide()`'s docstring and the guide page's
introduction in `tools/build_guide.py`. It advises only; what changed is in the ticket's
Comments.

## Stops, most costly first

1. **Stuck.** the-split: "A Unit sits in one part ... A Unit seen across at least half the
   data's dates, such as a site, is seen in every part." The two contradict each other, and the
   glossary's Unit is an order, a shipment or a person, not a site.
2. **Stuck.** leads: "the skill against the Segment's own median": skill never defined, and
   whether "median error" keeps its sign unclear.
3. **Stuck.** leads: persistence "can't be tested" under three years, yet Segments are
   "confirmed only on the Confirmation part", which every Split has.
4. **Stuck.** if-the-drawn-graph-is-right: "a small one means a modest unmeasured quantity
   could account for the whole estimate": no scale for the E-value or the robustness value.
5. **Stuck.** periods: "the cost curve" and "a modified BIC" never explained.
6. **Reread.** adjustment-sets: a Node with several columns, "the graph file", and the
   d-separation sentence.
7. **Reread.** the-split: "with fewer, the usual two"; "better than a true forecast" read as
   the method being better; "three times that"; "a shape drawn at random".
8. **Reread.** standardized-mean-difference: a part too small "gives 0", which reads as a
   perfect match.
9. **Reread.** energy-distance: is the value given D² or D?
10. **Reread.** stratum-weights: a too-small stratum "keeps its share", beside the Split's
    merges into "other".
11. **A moment.** aic: "a few points (under about 2)".
12. **A moment.** qq-plot: "the straight line through the corner"; a shifted straight line
    also gives a correlation near 1.
13. **A moment.** why-no-stepwise: "but those pruned" (meaning "except").
14. **A moment.** why-no-significant: which adjustment applies when; "family".
15. **A moment.** the page's introduction: "a row of one of its tables" (which tables?), and
    how far to trust entries that all say "Source checked: no".

`guide()`'s docstring and the page's header read cleanly.

## Sentences that claim more than their numbers show

- why-no-significant: "the interval says it is at most 0.3 days".
- why-no-stepwise: pruning blind to the Target "leaves every p-value honest".
- adjustment-sets: the O-set "gives the narrowest interval any valid set allows", a result
  for linear models.
- why-no-mean-for-skewed-data: the mean "describes almost no actual row".
- the-split: holding rows out "also covers the choices made by eye", true only if the eye
  never saw the held-out rows.

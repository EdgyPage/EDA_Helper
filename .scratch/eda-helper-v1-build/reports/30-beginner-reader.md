# Beginner reader: build ticket 30, each Node's effect

2026-12-04, `.claude/agents/beginner-reader.md`, run on `eda_helper/effects_models.py` (its
claims, its sentences, its refusals and its docstrings) and the three new guide entries:
`total-effect-model.md`, `e-value.md` and `robustness-value.md`. The stops below are ranked
worst first, each with what was done about it.

1. **Stuck: the robustness value's sentence.** "explain at least X% of the spread ... in both"
   read as a share of both together, and "equally strongly" was missing, so the sentence
   overclaimed. *Done:* "Something unmeasured that went equally strongly with both would have
   to explain at least X% of the variation left unexplained in E, and as much in T, ... to
   bring this estimate to zero". The guide entries put "equally strongly" in the definition.
2. **Stuck: a clustered estimate's robustness value.** It reads the plain standard errors, so
   it can look sturdier than the clustered interval. *Done:* a second sentence says so.
3. **Stuck: a Segment's contrast.** Each Segment moved its own quartiles, so the Segments'
   estimates didn't compare. *Done:* every Segment uses the every-Unit contrast, and the guide
   says so.
4. **Reread: the drop-out share in a Segment.** "12.5% of Units" read as the Segment's Units.
   *Done:* "of the run's Units".
5. **Reread: no p-value and no ratio of shares.** A Green Belt looks for p, and the E-value
   cites a ratio the sentence never showed. *Done:* each estimate's first sentence gives p and
   its Benjamini-Hochberg value (or says it is the Target's only estimate); a yes/no Target's
   ratio of shares and its 95% CI precede the E-value.
6. **Reread: figures given to many digits.** *Done:* the change and its interval are rounded so
   the interval's width shows two figures.
7. **Reread: the keyless claim's percentile order.** "at 10.6 rather than 8.3 (its 25th to 75th
   percentile)" read backwards. *Done:* "(its 75th and 25th percentiles)".
8. **Reread: the category refusal.** It didn't say where the category was or what to do.
   *Done:* it names the role (the Target, or the column to estimate) and says to give a yes/no
   column for each level.
9. **Reread: "yes against no" and "yes rather than no" both appeared.** *Done:* "yes rather
   than no" throughout.
10. **Moments in the guide entries.** The benchmark advice ("far stronger than anything seen")
    asked for a comparison the Toolbox doesn't make: removed. "A bend shows as a contrast that
    moves in a Segment" wasn't so: removed. "A day of a hundred Units counts nearer one row"
    now says "where its Units move together". The O-set is glossed. "Which Node matters most"
    now says why contrasts in different columns aren't one scale.

Left for other tickets (in ticket 30's Comments):
- `graph.py`'s same-Node note reads "could hide part of the how", and its gloss "(put in the
  effect model beside ...)" reads as the opposite of "not held fixed" (ticket 14).
- `if-the-drawn-graph-is-right.md` says an E-value of 1 means anything unmeasured could explain
  the estimate, and `adjustment-sets.md` says the O-set gives the narrowest interval without
  its conditions (tickets 25 and 53).

The reader ran before the last wording fixes (a comma in the E-value sentence and the
single-estimate p-value sentence), which it didn't see.

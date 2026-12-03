# What the Report and Data packet look like

Type: prototype
Status: open
Blocked by: 11, 13

## Question

HITL. A cheap, rough Report from synthetic data: one Predictor's raw and transformed views side by side, one association table, one model summary, a Proposal with its evidence, Citations linking into a Data packet, and a Statistics guide link. Built with the approach ticket 11 recommends and held to ticket 13's standard. Call `prototype` and `dataviz`. The question is how it should look and behave: navigation, hover, show and hide, and how a reader gets from a claim to its Artifact.

## Comments

2026-12-03, the user (round of Q32–Q42): the work computer runs Chrome; assume a standard, recent version, nothing excessive. Keep Reports a modest size: standard, not excessive.

2026-12-03, defaults the user accepted ("Accept B"), from the research tickets' open questions. The grilling session confirms them and settles what's left.

HTML:
- SVG drawn in Python, so a Report reads with scripts off.
- About 2,000 sampled points drawn over an all-rows hexbin.
- Histogram bins by Freedman–Diaconis, capped at 100.
- Raw and transformed views only for transformed Predictors.
- A standalone SVG of each graph in the Data packet.
- SQL-Composer's `html_page.py` and its "HTML pages" rules ported.

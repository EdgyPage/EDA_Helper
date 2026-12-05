# What the Report and Data packet look like

Type: prototype
Status: resolved
Blocked by: 11, 13
Prototype: branch `prototype/18-report-anonymized` (80ad86a), file `.scratch/eda-helper-v1/prototypes/18-report/make_prototype.py`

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

2026-12-03, the user, after flipping through three layouts: "A (Article)".

## Answer

Settled with the user, 2026-12-03, from a prototype of three layouts of one Report on
synthetic data (branch `prototype/18-report-anonymized`): **the Article**.

- **Layout:** one long page by topic (Summary, Data, Split and Lineage, each Predictor,
  Associations, Model, Test ledger), with a sticky contents rail; one column below about
  900 px wide.
- **Claims** open the page, each with its primary or exploratory badge, its n, its Citation
  chips and its Statistics guide links; each claim is repeated in the section whose evidence
  it rests on.
- **Claim to Artifact:** a Citation chip previews its Artifact on hover or keyboard focus
  (title, graph, caption) and opens the Data packet file on click; without scripts it is a
  plain link.
- **Show and hide:** "How this was computed" and each Predictor's Lineage sit in collapsed
  sections; nothing a claim needs is hidden.
- **Figures** carry their id, n, bin or interval method, and their Data packet files (a
  standalone SVG and its CSV or JSON) in the caption; native tooltips on bars and dots.
- **The Proposal** shows inline in its Predictor's section with its evidence side by side
  and its Decision.

Left for the build, not decided: the coefficient chart set terms with different units on one
axis (effects in business units may suit it better), and the association grid shaded by
size with the sign only in its text, since it mixes three measures. Both meet ticket 13's
rules either way; the reviewer judges them when the page module is written.


# The honesty standard every Report keeps

Type: grilling
Status: open
Blocked by: 08

## Question

HITL. From ticket 08's rules: what must every claim in a Report carry (its Citation, n, uncertainty, the test's assumptions and whether they held)? What is always shown (rows dropped and why, every Decision, samples and their size, the raw view beside the transformed one)? Which multiple-comparison control applies, and over what family? Which words are banned ("significant" alone, causal verbs without a Causal graph)? How is a failed assumption shown, rather than hidden? Which of these rules can a test enforce on the Report's HTML, and which does the reviewer judge? The answer becomes a section of `docs/agents/standards.md`.

## Comments

2026-12-03, the user: Every Predictor a Report uses links to its lineage, and a model built on a mix of transformed and untransformed Predictors says which are which, and why.

2026-12-03, the user (round of Q32–Q42): (Q37) yes to a held-back confirmation split; hypotheses written into an Objective are mostly the user's own notes. (Q33) Splits are not imposed top-down: where a method needs one (held-out seasons, confirmation rows), the prepare Workflow says so in its cleaning steps, and the user decides the partitions from a column in the data. (Q34) Calendar effects the data can't explain, such as a Christmas staffing hit, are named plainly in the Report rather than modelled away.

2026-12-03, defaults the user accepted ("Accept B"), from the research tickets' open questions. The grilling session confirms them and settles what's left.

Honesty:
- Benjamini–Hochberg for exploratory screens; Holm for declared hypotheses; a family is one
  Objective's findings.
- No "statistically significant" in the narrative; p-values live in Artifacts, always beside
  the estimate and its CI.
- Effects in business units first, standardized second, never labelled small/medium/large.
- 95% CIs, analytic by default, bootstrap when skewed or groups are small.
- Bars and areas can't zoom off zero; a graph whose drawn proportions misstate the data's
  (lie factor outside 0.95–1.05) fails a test.

# The honesty standard every Report keeps

Type: grilling
Status: resolved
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

2026-12-03, the user (Q48): "sounds like a good training, validate, test split. Add in ways
to pick the most informative data besides just random splits unless it is explicitly random
among segments. don't split randomly without segmenting. I feel like my data is not
homogenized among segments." Accept all else (Q49-Q52).

2026-12-03, the user (Q61, Q62): the Split's parts are the **Training part**, the
**Validation part** and the **Confirmation part** ("test" already means a statistical test);
a versioned set of columns one run writes for later runs is a **Derived set**.

## Answer

Settled with the user, 2026-12-03 (Q48-Q52). These become a "Reports are honest" section of
`docs/agents/standards.md` when the Toolbox is built, and tests where marked.

- **The Split** (Q48). prepare proposes one three-part split per Clean dataset before any
  analysis: a part models are fitted on, a part Segments and model choices are judged on,
  and a last part opened only by a run's final confirm step (60/20/20 by default). **Never a
  plain random split**: by time where a date column exists, grouped so a Unit sits in one
  part, and stratified by Segment (the Run file's cluster columns, Q38, and Target-blind
  clusters); the user may pick partitions from a column (Q33). Ways to pick the most
  informative rows are researched in ticket 26. The Report counts each opening of the
  confirm part and warns past one. The parts' names are settled in round 2.
- **Every claim carries** (Q49): its Citations; n after every filter; the estimate with its
  95% CI; the effect in business units first; primary (answers a declared hypothesis or the
  Objective) or exploratory; each assumption checked and whether it held.
- **Every Report shows** (Q49): rows dropped at each step and why; every Decision; every
  sample with its size and seed; the raw view beside the transformed one; each Predictor's
  Lineage; the confirm-open count; software versions; a test ledger appendix of every test
  run, shown or not.
- **Multiplicity** (accepted B): Holm over declared hypotheses, Benjamini–Hochberg over the
  rest; a family is one Objective's findings.
- **Banned wording** (Q50), one list a test reads: "significant"; "proves"; "accept the
  null"; "no effect" or "no difference" from p > α (write "not detected" with the CI);
  "normal" from a normality p-value; "average" of a skewed measure; causal verbs ("causes",
  "drives", "impacts", "the effect of") outside effects, and there only inside "if the drawn
  graph is right". The reviewer judges subtler overclaiming.
- **A failed assumption** (Q51) is shown: which failed and which test ran instead (for
  example "variances differ, Levene p = …, so Welch's t"). Where no test's assumptions hold,
  the claim is shown greyed with the reason, never dropped.
- **A test holds** (Q52), on the Report's HTML: every Citation resolves to a Data packet
  file; every number carries n; banned wording; bars and areas from zero; lie factor within
  0.95–1.05; every method links its Statistics guide entry; every Predictor links its
  Lineage. **The reviewer judges** plainness, overclaiming and honest captions.

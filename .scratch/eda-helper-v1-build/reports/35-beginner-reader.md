# Beginner reader: ticket 35, the proposed, named and out models

2026-12-04, `.claude/agents/beginner-reader.md` on Opus. It read the 16 new guide entries in
`docs/guide/`, the filled-in reason, warning and refusal sentences of `eda_helper/suite_models.py`
(printed from the test file's synthetic Targets), the rows' `alternative` text, and, for context,
`CONTEXT.md`, `ols-hc3` and `poisson-regression`. It advises only; what changed is in the
ticket's Comments.

## Stuck

1. Gamma and log-OLS, refused for a Target with zeros, each proposed the other, though both need
   values above zero; `log-ols` read as if the Gamma model reads zeros.
2. The random forest was proposed "so reading it doesn't rest on one method", yet its entry says
   it has no coefficients and its trees can't be read: what reading?
3. The negative binomial's reason said Poisson's HC0 standard errors stay close to right without
   saying what goes wrong; its entry said the intervals change. "Spread 3.43 times as widely" is
   a ratio of variances, read by a Green Belt as one of standard deviations.

## Reread

4. λ far below 0 with the log proposed: does the log still fit? And "below 1" has no size guard,
   unlike the overdispersion check's 1.2.
5. The outlier check fired on the intercept, where a skewed spread of misses alone moves Huber's
   estimate; the sentence never gave the distance in OLS's standard errors its entry promises;
   number formats differed within one sentence.
6. Negative skill against the baseline went unremarked.
7. Elastic net: "Since the Target picks the terms it keeps" was hard to parse; the entry said the
   Validation part was "used only for the intervals", though it also scores the models; a
   cross-reference named an entry by a title it doesn't have; λ means two things across entries.
8. Small stops: "one term per level but its first"; 20,000 rows per tree beside a 200,000-row
   sample; how a split groups neighbouring codes; "a neighbouring class" for an unordered
   category; QDA's "or read LDA", when LDA runs only when named; "typed as boolean, categorical
   and ordinal" ("or"); kNN's "N, n"; "8 TB of them" as a count; HC0 named without a pointer; "when
   such rows lead OLS"; a bare column name read as a word; a negative α with no note; the uncapped
   forest's size growing with "rows times the log of the rows" in its entry but "the rows" in its
   refusal.

## Claims past their numbers

- "so the misses grow", "so a few rows with large misses pull OLS", "so the Target bends": each
  states a cause where the numbers show a sign.
- "so the counts spread as Poisson's do", "so no rows ... pull OLS": no evidence read as proof of
  none.
- `k-nearest-neighbours`: "puts every two levels the same distance apart" is false for 0/1
  columns with a first level dropped.
- "gradient boosting ... is among the strongest models for tables of business data", unsupported.

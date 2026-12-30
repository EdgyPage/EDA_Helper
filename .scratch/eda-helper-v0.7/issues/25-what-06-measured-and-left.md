# 25: What 0.6 measured and left

Type: research
Status: open
Blocked by: 20

Design decisions · [D39](../decisions.md#d39---q4), [D40](../decisions.md#d40---q5)

## Question

**Retest outstanding 0.6 comparisons.** Recheck robust scaling for distance models, omitted families and multiclass interactions under the revised funnel. Retain measured negative results. D08 continues to limit routing and breaks to numeric and Boolean outcomes.

[D02](../decisions.md#d02---the-rest-of-the-handoff-is-researched-after-the-main-build) and [the handoff](../handoff-notes.md#scaling-that-06-measured-and-left). After 0.7's search, which of these still gains: scaling that resists extreme values, for kNN and the kernel SVM alone;
scaling for models never measured (Poisson, Gamma, robust regression, LDA, QDA, naive Bayes); and interactions for Targets
of several classes, which get no test today?

## Done when

The figures are here with a recommendation, and the user has decided.

## Comments

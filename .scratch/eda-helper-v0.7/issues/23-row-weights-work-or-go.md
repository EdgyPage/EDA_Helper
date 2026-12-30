# 23: Row weights: make them work, or take them out

Type: research
Status: open
Blocked by: 20

Design decisions · [D40](../decisions.md#d40---q5), [D42](../decisions.md#d42---q7)

## Question

**Keep the weight decision.** Trace nonuniform weights through fitting, selection, saved prediction and replay, or propose retiring the unsupported route. Resampling and class boosting do not demonstrate weight support. Always present raw counts separately.

[D02](../decisions.md#d02---the-rest-of-the-handoff-is-researched-after-the-main-build) and [the handoff](../handoff-notes.md#row-weights-that-no-fit-reads). `suite.fit_weights: "stratum"` passes every check and no fit reads it. Would weights change a model anyone would
pick? Making them work touches every fit, score, weights' file and script, so taking them out is a fair answer.

## Done when

- Keep outcome costs, raw counts and fitting weights distinct in the audit. A cost-sensitive threshold does not demonstrate that a fitting algorithm reads weights.

The figures are here with a recommendation, and the user has decided.

## Comments

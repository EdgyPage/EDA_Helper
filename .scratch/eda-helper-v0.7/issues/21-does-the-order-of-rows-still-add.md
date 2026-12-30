# 21: Does the order of a Unit's rows still add?

Type: research
Status: open
Blocked by: 20

Design decisions · [D39](../decisions.md#d39---q4)

## Question

**Keep research on row order.** Measure incremental held-out value within Unit beyond the new predictors, including Boolean AUC harm. Preserve time order. A forward monitor answers a different question.

[D02](../decisions.md#d02---the-rest-of-the-handoff-is-researched-after-the-main-build). 0.6 measured +7.33 points where order matters, and stopped at a possible harm in one yes/no Study
([the handoff](../handoff-notes.md#the-order-of-a-units-rows)). With 0.7's search, is there still a gain, and is the harm real? Judge yes/no Targets by AUC,
on fresh Studies, more of them yes/no.

## Done when

The figures are here with a recommendation, and the user has decided.

## Comments

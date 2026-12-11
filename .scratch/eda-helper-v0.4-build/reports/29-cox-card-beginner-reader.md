[Beginner-reader report, ticket 29, cox wording. Its stops, in short:
1. Two "baselines": the card's Breslow curve at the centres vs the Kaplan-Meier baseline model (report_explore_cards.py:269-270, cox.md:29-30).
2. A category term's "Training mean" centre (0.2589) is unexplained; cox.md:17 "each Predictor's mean".
3. No hazard ratio on the card; nothing says which sign means sooner.
4. "risk" is the hazard in the Report (267) and the log hazard ratio in the guide (cox.md:16) and `CoxModel.risk_of`.
5. Unseen level 'mars' reads "read as 'Other'" with no Other term; the row gets the first level's (east's) shares (predictions.py:1206).
6. A blank region gets east's shares and no reason (predictions.py:1203, vs the docstring at 147).
7. `__str__` prints "Link function: log" for cox; the share is baseline^(e^formula).
8. The Target name "signup_date to churn_date" reads as a ratio of dates; `run.model`'s name for it is undocumented.
9. "Of them, only cox has a Model card, and this run fitted no cox" (50-51): "of them" is unclear; cox.md:25 says cox always runs.
10. "Its formula, which rebuilds each prediction by hand" (277): the formula gives the log hazard ratio, and it is rounded.
11. The rebuild message's hash sentence (predictions.py:374-384) doesn't say what to do.
12. The pooling Lineage sentence (suite_models.py:847-851): an ambiguous "its", "complete Training rows" vs Units, "for the models" vs "for the cox models only".
13. cox.md:76-77 "the baseline hazard's share".
14. The predict docstring (119-145) doesn't say a time-to-event table has no interval; no proportional-hazards caveat.
15. "It has no settings to choose" (103).
16. Intervals crossing 0 (south −0.31 to 0.0075) are unexplained.

Overstatements:
- predictions.py:120-122 gives a share with no interval and no PH caveat;
- predictions.py:374 "exactly";
- report_explore_cards.py:277 "rebuilds by hand";
- cox.md:54-55 "orders best";
- cox.md:48 "churn at 2.0 times" comes before its caveat.

Costliest: 1, then 5 and 6, then 2 and 3.]

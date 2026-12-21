# 06: The cost of permutation importance and kNN

Type: grilling
Status: resolved
Blocked by: 05, 15, 16, 17, 18

## The decision

[D14](../decisions.md#d14---the-cost-of-permutation-importance-and-knn). Bring the user 05's
numbers and the options that move results, and record their choice. kNN's cost is decided in
this map (the user: "keep knn in .5"). Folds in
`.scratch/explore-performance/issues/01-knn-prediction-cost.md`.

Options to put, each with its saving at the profile's row counts and what a reader of the
Model card would see change:

- importance only for the models the leaderboard keeps; other cards say it wasn't measured;
- a smaller stated sample of Validation rows for the costliest models, stated on the card;
- a smaller kept sample for kNN (`KNN_ROWS`), stated on its card;
- fewer shuffles than `IMPORTANCE_REPEATS` (5), with the interval that widens;
- leaving a cost as it is, stated in the Run plan's estimate.

## Done when

The user's choice is a `D..` entry; this ticket writes the task tickets for it, each a result
change (D07) with its `CHANGES.md` line, and opens the version item (D01) for the user.

## Comments
- 2026-12-20, maintainer, from 16: `_halve` divides the budget by 1.44 to pay for rounds 2 and 3, which cost no fits under 25k Training rows (the loss cache). Pricing them as free buys about 44% more candidates for the same budget. A result change: picks and Reports move. Offer it with 06's options.
- 2026-12-20, maintainer, from 17: LinearSVR (the SVM for number Targets) reaches liblinear's 1,000-iteration cap at every ratio, so it never converges, though it shows no cost jump. Settling it (a tolerance, more iterations, or a dual choice) is a result change: one of 06's options for the user.

## Answer

The user's choices are D28, D29 and D30 (2026-12-20). Task tickets: 61 (importance on 500 resamples), 62 (importance where it's read), 63 (Segment tables for the top 5), 64 (the budget counts free rounds), 65 (convergence is the stop), 66 (the beginner readers' stops). KNN_ROWS and the importance sample stay. The version is 0.5.0.

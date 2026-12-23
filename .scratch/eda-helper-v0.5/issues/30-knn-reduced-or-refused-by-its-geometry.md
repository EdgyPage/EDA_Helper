# 30: Offer a reduced Predictor list to kNN

Type: task
Status: open
Blocked by: 15, 27, 60, 71

## What to build

[D19](../decisions.md#d19---the-reduction-and-stop-rules-are-verified-before-any-ships),
[D24](../decisions.md#d24---which-rules-now). The reduction procedure that
[15](15-verifying-the-reduction-procedure.md) verified, with its changes
([findings](../research/15-reduction-procedure.md)), for kNN in explore's search. A **result
change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): kNN's
Predictors, scores and pick can move, so it is stated where the result is read and in
`CHANGES.md`, and it opens the version item for 0.5.0 (D01).

Steps 1 to 3 are built by [71](71-the-reduced-neighbour-space.md):
`reduction.fit_neighbour_space` fits the space and holds d, both contrasts, q and k. This ticket
builds step 4, the saved fit's use of the space, and what the card says.

`fit_knn` builds the same design its own way (`_design_of(..., constant=False)`, then
`StandardScaler`). Make `fit_neighbour_space` the one maker of what kNN reads, the full design
included, or say in this ticket why both stay. The space takes row positions in pandas columns,
while `ModelRows` holds level codes. A design past the fit memory limit (over about 1,448
columns) is refused by `fit_neighbour_space`: catch that before the search, so kNN still
has its full list.

On each Target, before kNN is fitted, on the design kNN reads (standardized, one-hot, q
columns), fitted on the Training rows only:

1. **Measure** on a seeded sample of at most 5,000 Training rows: TwoNN's intrinsic
   dimension d (each row's second-nearest over nearest distance, by maximum likelihood) and
   the median relative contrast RC, (D_max - D_min) / D_min over 200 sampled rows.
2. **As is** where q <= 15: kNN reads the design unchanged.
3. **Otherwise reduce:** PCA on the Training rows, keeping k = ceil(d) components, capped
   by the Toolbox's 90% variance count (`RETAINED_VARIANCE_SHARE`). No parallel analysis:
   it over-counts one-hot designs (15: 5 to 13 for a planted 3). RC is measured again on the
   k standardized scores, as kNN reads them.
4. **Compare the lists.** Offer the reduced space alongside the full design and the other
   distinct lists in kNN's search. Apply D28 through 60: keep the full list unless the
   paired Validation interval shows the best alternative is better. Keep the fitted
   transformation with a chosen fit so later steps and predictions use the same space.
   Report d and RC as descriptions. Neither disqualifies a fit. Ticket 54 owns refusal.

Not in this ticket: the report's step 6 (pruning by boosting's importance), which 15
rejected; the report's step 8 (the kernel SVM's `gamma` from the reduced space), which 15
didn't test; or a decision about whether kNN beats chance.

## Files

- `eda_helper/reduction.py`, only where offering `fit_neighbour_space`'s space needs it.
- `eda_helper/steps_explore_models.py` and `eda_helper/search.py`: kNN's reduced list
  and the comparison in step 4.
- `eda_helper/suite_models.py`, only where kNN's fit reads the reduced scores.
- The Model card and Run summary writers that state the result change.
- `tests/toolbox/test_steps_explore_search.py` (71's `test_reduction.py` holds the
  procedure's own tests on planted data). Check that Validation and prediction on new rows reproduce the Training transformation.
- The Statistics guide: entries for the intrinsic dimension (TwoNN) and the relative contrast,
  which 71 added and this ticket first shows a user, and kNN's entry if it names its Predictors.
- `CHANGES.md` (the line below) and this ticket.

## Done when

- The search's tests pass on planted data like 15's scenarios (a) to (d), at a few
  thousand rows.
- The byte check runs against this ticket's base. Every Workflow without kNN in its search
  is byte-equal. Each difference is in kNN's Predictor choices, scores, pick or evidence, and the
  ticket lists them.
- The Model card states kNN's space (as is, or k components of q, with d and RC). The Run
  summary names the change.
- `CHANGES.md` carries the line below. The version item for 0.5.0 is opened for the user.
- The beginner reader has read the new wording, and its report is linked here.

`CHANGES.md` line:

- **kNN reads fewer columns where the data allows.** Before fitting k-nearest neighbours,
  explore measures how many dimensions the rows really span. On wide data, kNN is offered
  that many principal components in place of every column. It keeps them only where its
  Validation score is clearly better. The Model card describes the space used. kNN's
  scores and pick can differ from 0.4's.

## Comments
- 2026-12-20, maintainer: the refusal becomes 27's shuffle test (D25), a Proposal: refuse kNN where its neighbour table doesn't predict the Target better than 95 of 99 seeded shuffles of it. The contrast is reported, no longer a gate. Waits on 27.
- 2026-12-20, maintainer, from D26 and D27: rewritten when 27 reports. The reduced space becomes one of kNN's competing Predictor lists, measured on Validation like the others (with the q <= 15 'as is' list and the full list), not a special path; the refusal is 27's shuffle test. Don't build from this text until then.
- 2026-12-20, maintainer, from 27: the refusal now lives in 54 (on the shuffle-test module, 50). Rewrite this ticket to the reduction alone: kNN's reduced space as one of its competing lists (D26, D28), measured on Validation beside the full list.

- 2026-12-22, maintainer: [71](71-the-reduced-neighbour-space.md) builds steps 1 to 3 (the measures and the fitted space). This ticket keeps the rest.

- 2026-12-23, maintainer. Built beside 52, which owns the predictors stage's options and their
  deduplication for the stand-in models. Keep kNN's own comparison apart from those, in
  functions of its own, and leave the stand-ins' options alone.

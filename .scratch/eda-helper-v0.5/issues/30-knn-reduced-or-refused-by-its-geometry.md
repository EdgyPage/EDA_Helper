# 30: kNN on fewer columns, or refused, by the data's geometry

Type: task
Status: open
Blocked by: 15, 27

## What to build

[D19](../decisions.md#d19---the-reduction-and-stop-rules-are-verified-before-any-ships),
[D24](../decisions.md#d24---which-rules-now). The reduction procedure that
[15](15-verifying-the-reduction-procedure.md) verified, with its changes
([findings](../research/15-reduction-procedure.md)), for kNN in explore's search. A **result
change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): kNN's
Predictors, scores and pick can move, so it is stated where the result is read and in
`CHANGES.md`, and it opens the version item for 0.5.0 (D01).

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
4. **Refuse** where the RC of the space kNN would read is below **1.85**, with the reason
   ("nearest neighbours mean little here: the nearest row is about as far as the farthest").
   There is no refusal by d alone: a d above about 20 refused the orders data, where kNN
   beats the baseline.
5. **Keep the reduction only where Validation shows it.** The search scores kNN on all
   columns and on the k components. It keeps the components only where the paired
   Validation interval of "all columns less components" is above 0. Otherwise kNN reads
   every column. This rule is its own, whatever ticket 18 makes of the predictors stage's
   rule.

Not in this ticket: the report's step 6 (pruning by boosting's importance), which 15
rejected; the report's step 8 (the kernel SVM's `gamma` from the reduced space), which 15
didn't test; and any limit on whether the Target relates to the columns, which geometry
can't see (15's 12-column noise is never refused). The leaderboard's baseline comparison
answers that.

**The user's to decide before the build:** what a refusal does. Either kNN is not fitted
and its Model card says why, or it is fitted as a comparison only and is never the pick.
The report allows both.

## Files

- `eda_helper/reduction.py` (TwoNN, the relative contrast, the reduced list and its
  replay), or a new module beside it if the registry's import rules want one
  (`tools/toolbox_registry.py`).
- `eda_helper/steps_explore_models.py`: kNN's reduced Predictor list and the step 5 rule,
  and the refusal's reason.
- `eda_helper/suite_models.py`, only where kNN's fit reads the reduced scores.
- The Model card and Run summary writers that state the result change and the refusal.
- `tests/toolbox/test_reduction.py`, `test_steps_explore_search.py`, and a test of the
  procedure on small planted data like 15's (a 3-dimensional sheet in 40 columns gets k
  within 3 ± 1; 40 noise columns are refused; 12 relevant columns are left as is).
- `CHANGES.md` (the line below), the Statistics guide entry for kNN if it names its
  Predictors, and this ticket.

## Done when

- The procedure's tests pass on planted data like 15's scenarios (a) to (d), at a few
  thousand rows.
- The byte check runs against this ticket's base. Every Workflow without kNN in its search
  is byte-equal. Each difference is in kNN's Predictors, scores, pick or refusal, and the
  ticket lists them.
- The Model card states kNN's space (as is, or k components of q, with d and RC) or its
  refusal and reason. The Run summary names the change.
- `CHANGES.md` carries the line below. The version item for 0.5.0 is opened for the user.
- The beginner reader has read the new wording, and its report is linked here.

`CHANGES.md` line:

- **kNN reads fewer columns where the data allows.** Before fitting k-nearest neighbours,
  explore measures how many dimensions the rows really span. On wide data, kNN is offered
  that many principal components in place of every column. It keeps them only where its
  Validation score is clearly better. Where nearest neighbours mean little (the nearest row
  is about as far as the farthest), kNN is refused, and its Model card says why. kNN's
  scores and pick can differ from 0.4's.

## Comments
- 2026-12-20, maintainer: the refusal becomes 27's shuffle test (D25), a Proposal: refuse kNN where its neighbour table doesn't predict the Target better than 95 of 99 seeded shuffles of it. The contrast is reported, no longer a gate. Waits on 27.
- 2026-12-20, maintainer, from D26 and D27: rewritten when 27 reports. The reduced space becomes one of kNN's competing Predictor lists, measured on Validation like the others (with the q <= 15 'as is' list and the full list), not a special path; the refusal is 27's shuffle test. Don't build from this text until then.
- 2026-12-20, maintainer, from 27: the refusal now lives in 54 (on the shuffle-test module, 50). Rewrite this ticket to the reduction alone: kNN's reduced space as one of its competing lists (D26, D28), measured on Validation beside the full list.

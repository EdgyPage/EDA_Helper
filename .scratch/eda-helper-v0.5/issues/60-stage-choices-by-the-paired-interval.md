# 60: The predictors stage keeps every Predictor unless another list is shown better

Type: task
Status: open
Blocked by: 27 (D28 settles D26's clause)

## What to build

[D19](../decisions.md#d19---the-reduction-and-stop-rules-are-verified-before-any-ships),
[D24](../decisions.md#d24---which-rules-now). S3 in the form that
[18](18-verifying-picks-by-interval-and-a-noise-cap.md) verified
([findings](../research/18-picks-by-interval.md)): rule "S3d from the plain fit's list".
This is a **result change**
([D07](../decisions.md#d07---a-speed-up-should-move-no-number)). The predictors stage's
choice, and so the searched models' Predictors, scores and picks, can move. It is stated
where the result is read and in `CHANGES.md`, and it opens the version item for 0.5.0 (D01).

In `search.run_search`'s predictors stage, for each stand-in:

1. Score every option as today. Every list stays measured and reported (D26).
2. Find the option with the smallest Validation loss, as today.
3. Keep the plain fit's list ("full") unless the paired Validation interval of its loss less
   the best option's lies wholly above 0. Then take the best option. This is the runner-up
   check's test (`_runner_up_result`: `interval[0] > 0`), on the same Validation rows,
   level and seed.
4. Where "full" has no score or no paired interval, keep today's rule and warn, as the
   runner-up check does.

The paired interval needs both options' Validation predictions. The stage's `fit_stage`
returns only a loss and an interval today, so the stage needs the paired difference from
"full" (for example a `fit_stage` that also returns it, as `_runner_up` does). Under 25,000
Training rows this adds paired intervals, not fits.

What 18 measured, on the judging seeds: within one Confirmation SE of today's pick in
0.987 (0.968 to 0.995) of 314 decisions; no loss on the truth rows (-0.002 SE, -0.027 to
0.019); a different pick in 27%; and the chance two seeds pick the same list up by 0.26. 18
measured only the predictors stage: the other stages (fills, rote features, interactions,
class balance) are left on today's rule. Extending the rule to them is the user's call,
without evidence.

**Not this ticket's pick: the smallest competitive list.** The coordinator asked 18 to
measure "the smallest list within one SE of the best" as each model's pick. It missed D23:
0.949 (0.919 to 0.968). It holds for OLS (1.00, truly a little better) and fails for
gradient boosting (0.898, truly worse by 0.20 SE). So it belongs in the Report, beside each
model's best with its paired interval, in D26's Predictor-count buckets (27's tickets). It
is never the pick. Ticket 27 measures the lists themselves; this ticket and 18 only the
pick rule.

**D28 settles the choice:** keep every Predictor unless another list is shown better by
the paired interval. Every option is still measured and reported.

## Files

- `eda_helper/search.py`: the predictors stage's choice and its docstring ("Smaller
  Validation loss wins a stage, even when the intervals overlap" becomes true only of the
  other stages).
- `eda_helper/steps_explore_models.py`: the stage's paired difference from "full" (beside
  `_stage_loss`), and the search stages table's wording where it says why an option was
  chosen.
- The Model card and Run summary writers that state the result change.
- `records.py`, the search's Stage and Trial evidence, its Checkpoints and
  `report_explore_leaderboards.py`, plus directly affected tests. Rebuild
  the guide after changing its source.
- `tests/toolbox/test_search.py` and `test_steps_explore_search.py`. Test the rule on stub
  scores: a better list whose paired interval holds 0 is not chosen, and one wholly above 0
  is. Test it on a small planted sample like 18's (a), where OLS's pruned list ties "full".
- `CHANGES.md` (the line below), the Statistics guide's "Guided search" entry, and this ticket.

## Done when

- The tests above pass.
- The byte check runs against this ticket's base. Every Workflow whose predictors stage
  offers one list, or whose best list was "full", is byte-equal. Each difference is in the
  predictors stage's choice and what follows from it, and the ticket lists them.
- The Report's search stages table says which list was kept and whether another was shown
  better. The Run summary names the change.
- `CHANGES.md` carries the line below. The version item for 0.5.0 is opened for the user.
- The beginner reader has read the new wording, and its report is linked here.

`CHANGES.md` line:

- **The search changes its Predictor list only on evidence.** Explore still tries every
  Predictor list on each model's stand-in. It now keeps every Predictor unless another list
  is clearly better on Validation, by the same paired interval the runner-up check uses.
  Before, it took whichever list scored lower, even by less than the noise. So the lists it
  chooses change less from one run to the next.

## Comments

- D30 has already set 0.5.0. Apply D28 only to the Predictor stage. Leave
  the other stages and pins alone. Keep every option and its score visible.
  Preserve the direction of the paired gain (full minus alternative). A
  lower endpoint equal to zero keeps full. Missing evidence differs from a
  tie. Preserve 28's distinction between an explicit refusal and no score.
- Reuse the existing paired loss calculation, same Training sample, Validation
  rows and Units. Include the actual comparison and reason for the choice in
  the saved stage so a resumed search gives the same answer and wording.
  Check a stop within the stage as well as between stages, including when
  a loss was already in the cache. Avoid retaining all options' models or
  predictions. Count fits at the cache boundary. The rule itself must not
  require an extra fit on a small uninterrupted search.
- Distinguish the stage's decision from the later runner-up comparison.
  Explain any wording-only differences separately in D08. Check the frozen
  choice and the option scores directly when the winning list has not
  changed.

- 2026-12-22, maintainer. Built beside 51. In `steps_explore_models.py` change only the stages'
  scoring and choice and what saves them. Leave the entry to each Target's search, the Run file
  and the Run plan alone. The byte check now includes an explore run with the guided search on,
  so its differences are this rule's: list them.

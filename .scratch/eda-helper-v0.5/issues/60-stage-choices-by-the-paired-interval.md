# 60: The predictors stage keeps every Predictor unless another list is shown better

Type: task
Status: resolved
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
- Tests phase. The seam is `search.run_search`'s new optional `compare_lists`, beside
  `check_runner_up`: `compare_lists(stand_in, current_choices, alternative_choices, settings,
  training, validation)` gives (gain, interval), "full" less the alternative, or a
  `ScoreRefusal` or None. It is asked once for each stand-in whose smallest loss isn't "full".
  Left out, the stage takes the smallest loss and says nothing. `SearchStageResult.comparisons`
  (empty by default) holds a `records.StageComparison` for each, its `reason` saying "was shown
  better", "was not shown better" or "no paired Validation interval" (gain and interval None;
  this also where "full" has no score). The search profile Artifact holds the reasons under
  "comparisons", only where there are any, so other runs' Artifacts stay byte-equal.
  `test_search.py` tests the rule, missing evidence, resuming and the runner-up check on stub
  scores (from `test_every_predictor_is_kept_unless_...`). `test_steps_explore_search.py` tests
  the models step on a tied pruned list and a clear elastic net list (from
  `test_a_pruned_list_better_...`): the choice, no extra fit, a stop within the stage, the Run
  summary, the Model card and the Report. `test_records.py` pins the fields.
  `test_a_search_whose_best_list_is_every_predictor_says_nothing_new` passes already, a guard.
- For the builder: a stage Checkpoint saved before this rule has no comparisons, and 0.5.0 is
  already the version, so the predictors stage's fingerprint must change with the rule. No test
  holds this, nor that at most two fits a stand-in are kept for the comparison.
- Implement phase. Built `compare_lists` as `_list_gain`, which reads the stage's own fits
  (`_SearchRows.stage_fits`, at most two a stand-in: every Predictor and the best other) and
  fits again only what a stopped search no longer holds. The predictors stage's fingerprint
  now names the rule, so an older stage Checkpoint is not read back. Choices the ticket left
  open: the rule's sentence is `search.PREDICTOR_LIST_RULE`, said by the stages table, the
  Report, the Run summary's caption and a searched model's card (`list_choice`), and each says
  it only where the search compared lists. Without a paired interval the smallest loss wins.
  Where "full" has no score, its skip warning says no paired interval can be made.
  `SEARCH_PROFILE` moved to `run_summary.py`, which reads it. Also changed, as the writers the
  ticket names: `run.py`, `run_summary.py`, `model_cards.py`, `report_explore_cards.py`, and
  `steps_explore.py` for the moved constant. `guide.html` regenerated.
- Fix phase. `test_steps_prepare.py::test_raw_comparison_pass_growth` failed on timing (8 to 16
  columns, 2.67x against 2.5x). No code or test was changed. The job runs only `cache.py`,
  `read.py`, `split.py` and `steps_prepare.py`, which this ticket leaves alone, and makes the
  same calls here and at the base (121,846 at 8 columns, 216,770 at 16: 1.78x). Rerun alone, it
  failed 2 of 12 times here (once on columns, once on rows) and 0 of 9 at the base, passing the
  last 6 in a row on both. Timed outside pytest, the base also jumped past the bound once
  (fastest 0.1278 s to 0.4041 s, 3.2x), so the timing is this computer's noise.
- Review-fix phase, Rows for the one-function table:
  | The stand-in model whose stage choices a model takes | `search.stand_in_of` (0.5's 60) |
  | Whether a guided search compared Predictor lists | `run_summary.predictor_lists_compared` (0.5's 60) |
- Review-fix phase, fixed: `pairs` is `is_paired_stage`; `stage_fits` of `_SearchRows` is
  `fits_to_compare`, kept by `_keep_to_compare`; `said`, `kept`, `held`, `made`, `full` and
  `froze` are named for what they hold; `_fit_key` is the one key of `found.losses`. A searched
  model's card now says what 0.4 did, in the Run summary's sentence
  (`search.PREDICTOR_LIST_CHANGE`). New tests hold that a choice saved without the rule is made
  again under it, and that at most two fits a stand-in are held to compare and none once the
  halving begins. Each fails when its code is broken.
- Review-fix phase, declined: `StageComparison.current` stays, since the saved record names both
  lists compared and the tests phase pinned it. The Report's `message not in compared` stays: a
  comparison's reason is itself the text warned, one string written once by
  `_comparison_reason`, and a resumed search reads both back. No peak memory was measured: the
  bound on held fits is tested by count, and the memory test can't read a peak on Windows.
- Review-fix phase, left for the finish phase: the byte check with its list of differences (it
  builds a commit, which this phase can't make), D08's note of wording-only differences, and the
  beginner reader's report.
- Wording phase: the beginner reader's report is
  [reports/60-beginner-reader.md](../reports/60-beginner-reader.md) (its absolute path written
  with `<user folder>`, as git holds none). Fixed: the rule and the guide say the paired
  interval compares two lists on the same rows (stop 3, in part); the reasons name the list
  that lowers the loss (4); the Report says the loss is the table's Validation score (5) and
  names the predictors stage as the exception before the rule, not after (6); a card says its
  model "starts from" the stand-in's choice (7, the circular half); "the full list (every
  Predictor)" in the reasons and the guide (8); the 0.4 note reads as history (9); the skip
  warning names the full list (11, in part); `run_search`'s docstring (12). `guide.html`
  regenerated. Left for the user, as they change or add a claim: stops 1 and 2, the interval's
  level (3), whether the card's list was changed (7), "the noise" (9), the rule's place in the
  Run summary (10), the repeated fact (11) and the five over-claiming sentences.
- Finish phase, the byte check:
  [12b7e4a against d541095](../../byte-check/12b7e4a-d541095.md), 120 of 3,034 files differ, all
  of them in the searched explore run. The other six Workflows and the explore run without a
  search are byte-equal. The check shows only each file's first difference, so both commits were
  built again and the searched run's JSON files, stages table, search path and leaderboard
  compared in full. The differences read all follow from one choice, for `order_value`'s
  gradient boosting stand-in:
  - Stages table: no score moved. The mark "chosen" moves from `elastic_net` (46.42) to `full`
    (47.70): the paired gain is 1.278, its interval -2.036 to 3.173, so it holds 0.
  - `gradient_boosting (searched 2)` and `random_forest (searched 2)`, both on that list, are gone,
    with their cards, segments, error bins and Confirmation rows, and the leaderboard has 24 models,
    not 26. With every Predictor kept, each has the plain fit's own choices, so it adds no
    model. The models left keep their scores, and slots 1 and 2 are the same.
  - What reads the leaderboard follows: the search path's point at 12 fits is now the plain
    gradient boosting fit's 45.53, the segments step compares other models, the best model where
    priority = Medium is `gradient_boosting (pruned)`, there are 400 claims, not 401, and the Run
    summary counts one gradient boosting fit fewer.
  - Every other `order_value` Model card loses only the list `searched 2` from the Target's
    recorded design.
  - Wording (D08): the rule, the comparison and its reason are new text on that run's
    `model_selection.html` and in its search profile. The Run summary's caption on
    `how_this_run_ran.html` states the rule too. The check leaves that page out, since it shows
    measured times, so its caption was read directly: it is new in the searched run only.
  `ols` kept `full` as before, and `priority` and `late`, whose searches compared no lists, have
  equal search profiles.
- Finish phase, answers to "Done when": D30 already set 0.5.0, so no version item is opened. The
  timing failure above was noise, and the suite passed after it. Left undone, as `tools/` is
  outside Files: `tools/byte_check.py check` writes its result file, then stops with an encoding
  error when it prints a "−" to a Windows console or file that isn't UTF-8.

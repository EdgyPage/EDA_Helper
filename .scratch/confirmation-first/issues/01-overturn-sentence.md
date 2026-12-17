# 01: The overturn warning names what "first" ranks by and among which models

Status: resolved

## What prompted it

Ticket 10 of the report-readability map wrote harder reader tasks from the frozen practice run
`run-explore-order-value-1` (git-ignored, in `Prototype/report-readability/baseline/practice/`).
In that run the explore Report's overview said "gradient_boosting (with interactions) comes
first by the leaderboard on the Validation part, and gradient_boosting (full) comes first on
the Confirmation part." But the Confirmation page lists gradient_boosting (pruned) at median
miss 49.17 (95% interval 47.84 to 50.88), below (full)'s 49.78. Persona readers asked twice,
in rounds 1 and 2, whether "first" means "chosen" and what it ranks on.

## The task

Find out whether the sentence can contradict the Confirmation table beside it, and decide
which case it is:

- (a) a real fault: the wrong winner, or the wrong set of models;
- (b) a correct ranking by the leaderboard's own rule that the sentence doesn't name;
- (c) both.

For (a), fix the code test-first. For (b), make the sentence say what "first" ranks by and
among which models, in the Report's words, with a test on the sentence.

## Diagnosis: (b)

- `_ranked_pair_of` (`eda_helper/steps_explore_confirmation.py`) ranks the Confirmation scores
  with `leaderboard_of` over `names`. `names` comes from `_mapped_model_names_of`: the models
  the leaderboard marks `checked_on_confirmation`, plus the baseline.
  - In the practice run those are six models: baseline (full), gradient_boosting (with
    interactions), gradient_boosting (full), quantile_median (with interactions),
    random_forest (full) and quantile_median (full). `packet/test/winner-check-facts-order_value.json`
    and `winner-stability-order_value.csv` list the same six.
  - Among them, by the smallest median error, then the smallest 90th-percentile error,
    gradient_boosting (full) at 49.78 is first, ahead of (with interactions) at 49.86. The
    ranking is correct.
- gradient_boosting (pruned) at 49.17 and (searched 1) at 49.57 are on the Confirmation page
  only as Segments' best models (`best-models-order_value.csv`). The check leaves them out on
  purpose, for two reasons:
  - It asks whether the Validation winner holds among the same models on both parts.
  - The stability shares beside it are drawn over that same set (`_saved_ranking_draws`).
- The old sentence named neither the rule nor the set, and "comes first" read as "chosen".

## The fix

- `winner_checks._overturn_of` now writes the warning. It gives:
  - the rule (`segments.ranking_rule_of`, the leaderboard caption's own words, or the
    smallest log loss across all classes);
  - the ranked models by name, read from the facts' `distinct_predictions`, whose keys are
    exactly the ranked set, so the Checkpoint's schema is unchanged;
  - that a model scored on Confirmation only as a Segment's best is not ranked here;
  - that the winner stays the one chosen on the Validation part.
- The test is `test_an_overturn_says_what_first_ranks_by_and_over_which_models`, for a number,
  a yes/no and a several-class Target. `test_report_explore.py`'s placement test now holds the
  new sentence.
- The guide entry `docs/guide/checking-the-winner.md` says the same. Its page,
  `eda_helper/guide.html`, is rebuilt only by a build ticket, as `tools/build_guide.py` says.

## Beginner reader

The report is `../reports/01-beginner-reader.md`. It read a first rewording, which named the
set as "the models marked 'Checked on Confirmation' on the leaderboard, with the baseline".

What it settled: "first" no longer reads as "chosen", and the rule is clear.

What changed after it:

- The sentence lists the ranked models instead of pointing at the badge. On the Confirmation
  page every model carries "Checked on Confirmation", so the badge doesn't pick out the set.
- "A Segment's best model is not ranked here" became "a model scored on the Confirmation part
  only as a Segment's best is not ranked here". gradient_boosting (full) is itself one
  Segment's best.
- The guide bullet drops "mapped" and says when the log-loss rule applies.

Left for the user to decide, outside this ticket:

- In the practice run the overturn is a 0.07 gap with overlapping intervals. The winner still
  comes first in 55% of the Confirmation resamples, yet the warning reports an overturn with no
  size.
- The leaderboard's visible paragraph doesn't say why gradient_boosting (full) and
  quantile_median (full) are checked: each is the plain companion of a kept model with
  interactions, and that sentence reaches only the artifact caption.
- "plain fit" means three things: the baseline (in this guide entry), "not searched" (the
  leaderboard column), and the plain companion (the interactions caption).
- In the overview, the warning carries no Target name.

## Comments

Code review (`code-review` skill, on 9fc3670 against dev):

- **Standards: no hard violations.** Three judgement calls:
  - *The target-type switch appears twice*: the share warning's "by the leaderboard" / "by log
    loss" and the overturn's rule. Kept. Folding them together would reword the share warning,
    which is outside this ticket. That warning has the same "first by what" gap; see
    Follow-ups.
  - *`ranking_rule_of` takes a bool derived from the type*: that is its existing signature.
    Kept.
  - *The tests hold the literal sentence*: kept on purpose, since an expected value must come
    from an independent source and not from `ranking_rule_of` itself.
- **Spec: diagnosis (b) confirmed**, and `distinct_predictions`' keys are the ranked set on
  every target type.
  - *`joined_as_list` would fail on an empty `distinct_predictions`*: no Checkpoint holds one,
    since `checks_of` fills it from the Confirmation predictions, which always include both
    models the sentence names. Only the old hand-built fixture had it empty. No change.
  - *Scope*: the guide line, "the winner stays the one chosen" and the reader's report are
    what the task's "done" and `AGENTS.md`'s Definition of done ask for.

## Follow-ups

- The share warning ("ranks first by the leaderboard in N% of the Unit resamples") names
  neither the rule nor the models either. It could take the same wording.
- Besides that, the four items under Beginner reader's "Left for the user to decide".

# 05: QDA on a class that holds a column still

Type: task
Status: resolved
Blocked by: -

## What happened

0.5 ticket 02's every-model profile stopped in explore's models step: `_seed_plain_losses`
scored a QDA fit whose chances were missing, and `segments._check_rows` refused ("some actual
or predicted values here are missing"), with QDA's divide-by-zero warnings on the wide number
columns. When a class holds a column at one value, its spread along that direction is 0, or
1e-34 once the design is built. QDA's chances are then missing or degenerate.

## The task

QDA's fit is refused when a class has no spread along some direction of its design, so the
run sets QDA aside with the failed-fit warning and its proposed alternative, as for any model
that can't be fitted. QDA is a named model, not one that always runs, so a default run's
results don't change. A fast test holds it.

## Answer

- `suite_models.fit_qda` refuses when `_has_no_spread_along_some_direction` finds a class's
  spread (QDA's `scalings_`) within `numpy.linalg.matrix_rank`'s tolerance of its largest. The
  reason reads: "a class of <Target> holds a Predictor at one value (or a fixed mix of
  Predictors) on the stated sample, so QDA can't measure that class's own spread and gives no
  chances for any row." QDA's alternative now covers this cause: "...or a Predictor it holds at
  one value, merge it with a class like it, leave that Predictor out, or name LDA in the Run
  file's suite...".
- Test: `test_qda_is_set_aside_when_a_class_holds_a_column_still` failed, then passed. It
  checks the reason and the alternative. The existing every-class-chance test holds that an
  ordinary QDA fit still fits.
- `eda_helper/guide.html` was rebuilt, and only its sources hash changed.

## Comments

- Standards review: no hard violation; taken: the rank test named as its own function, the
  test's `== True` replaced. Spec review: met. The tolerance would refuse only a class's
  variances 1e14 apart, the same rank problem scikit-learn warns of as collinear variables.
- Beginner reader (Opus): both of its stops were taken. The reason no longer reads as two
  causes, and the alternative now names this cause and where to name LDA.

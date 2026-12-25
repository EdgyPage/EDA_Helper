# 22: Quantile fits reach their answer, and noise is no component

Type: task
Status: open
Blocked by: -

## What to build

What [D19](../decisions.md#d19---another-environment-is-a-warning-and-close-enough-is-good-enough-there) keeps of D10.
Both are faults on any computer, found by [07](../research/07-can-every-model-replay.md).

- **Quantile regression** stops short of its answer, at a place the last digit sets: up to 9% of a prediction between
  two processors. Solve it exactly, with a stated rule for ties. It moves the median and 90th-percentile models and
  the prediction intervals of every skewed Target.
- **A TF-IDF component with no spread** is rounding noise, published as a Predictor. Leave out one under a billionth of
  the first's. Check the kernel SVM's columns and kNN's components for the same.
- A **result change**, each named in `CHANGES.md`.

## Files

`suite_models.py`, `streamed_fits.py`, `text_features.py`, `conformal.py`, `reduction.py`, their tests and guide entries,
`CHANGES.md`.

## Done when

- Tests: the exact fit's loss is never above today's, on tied and skewed data; text with few words gives no noise
  component.
- Time and peak memory at the scaling tests' sizes, beside today's.

## Comments

- 2026-12-24, from 0.5's closing handoff. A prediction interval's quantile fit used all 100,000 of its solver's steps
  and didn't converge, on 1,285 rows on Linux with the newest libraries, where the others took under 300. The Toolbox
  then gives the plainer interval and says so. The exact fit should settle this one too: test it on Linux.

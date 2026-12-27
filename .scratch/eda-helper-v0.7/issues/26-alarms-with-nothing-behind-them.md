# 26: Alarms with nothing behind them

Type: task
Status: open
Blocked by: 05

## What to build

Found by [01](01-the-adversarial-set.md), on today's Toolbox. Each says something where nothing is planted, or is silent where it shouldn't be.

- **Bins** are proposed in 98 of 100 Studies with nothing planted. `steps_explore_features._fewest_bins` takes any improvement on Validation,
  however small, the best of up to five counts. It needs an interval above 0, as a spline does.
- **Splines and bins are tested once a Predictor with no correction.** On yes/no Targets a spline was proposed in 8 of 50 Studies with
  nothing planted. Count the Predictors tried, by 03's rule for many Predictors.
- **Leads on plain yes/no lines,** in 14 of 15 Studies. Find why before changing anything: a chance near one half is missed by more
  than one near 0 or 1, which may be all it shows.
- **A column measured once a store stops OLS and Logit,** and every bins and spline check with them. The Report says the first and not
  the second. Say both, or leave such a column out of the checks and run them.

## Files

`steps_explore_features.py`, `segments.py`, `steps_explore_segments.py`, tests, the guide, `CHANGES.md`.

## Done when

- On 01's Studies with nothing planted, number and yes/no, each kind of alarm is raised in at most 5%, bins included.
- The planted curves that bins or splines found before are still found, or the loss is here with its figures.

## Comments

# 26: Alarms with nothing behind them

Type: task
Status: open
Blocked by: 05, 31

Design decisions · [D42](../decisions.md#d42---q7), [D44](../decisions.md#d44---q9)

## What to build

**Keep the alarm gate.** Require positive paired improvement for bins, control the family across Predictors for bins and splines, investigate spurious Boolean Leads and report unavailable checks when a store-constant column blocks OLS or Logit. Measure both any finding per null table and per-kind alarms. Preserve power on planted curves and disclose losses. Ticket 51’s forecast permutation test cannot close this.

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

- Keep public alarms, search nominations and independent claim verification distinguishable. Supply the raw test inputs, eligibility and family information to 37. Use separate truth labels for a predictive set and for its irrelevant components.
- On 01's Studies with nothing planted, number and yes/no, each kind of alarm is raised in at most 5%, bins included.
- The planted curves that bins or splines found before are still found, or the loss is here with its figures.

## Comments

- 2026-12-30, from 39: 0.6's finished Report shows the bins' fault in words too. Four Proposals said "improved on the unbinned fit" where the interval of the gain held 0 ([the reading](../../eda-helper-v0.6/reports/41-what-the-reading-found.md), model pages 2). Give the gain with its interval.
- 2026-12-31, maintainer, before the tests phase, **what is ready.** `raw_statistics` and the log's `statistics_kept` (31) hold each fit's counts, and `option_offered`, `option_chosen` and a feature check's purpose (30) name what was tried. The search of Segments is held ([D73](../decisions.md#d73---the-search-is-held-until-its-pieces-are-right)): this ticket is today's bins, splines and Leads, and builds nothing for 14.
  - *Every step's gate counts the Predictors tried,* and its interval is by whole Units. Give the gain with its interval wherever a page says "improved".
  - *Size of the check:* enough empty Studies that 5% can be told from 10%, small ones, and marked `slow` where they take long. The figures go in this ticket.
  - *Built beside this one:* 45. `docs/guide` and `CHANGES.md` are shared: keep to your own entries.

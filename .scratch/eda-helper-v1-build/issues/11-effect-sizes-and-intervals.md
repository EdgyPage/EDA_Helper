# Effect sizes, intervals and multiplicity

Type: task
Status: open
Blocked by: 01

Gap G7 (the rank tests' effect size) must be answered before that function is written; the
rest of this ticket doesn't wait on it.

## What to build

`eda_helper/effect_sizes.py`: the effect sizes the libraries lack, each with a 95% interval,
analytic by default and bootstrap when the data are skewed or groups small: Cohen's d and
Hedges' g, η² and ω², the rank tests' effect size as G7 decides, the odds ratio and risk
difference, and the 25th-to-75th-percentile contrast for a continuous exposure. Effects are
given in business units first and standardized second, never labelled small, medium or large.
(Cramér's V is ticket 13's, as an association measure.)

`eda_helper/intervals.py`: the one bootstrap interval; the block bootstrap with the block
length chosen from the data's autocorrelation and stated; the interval that resamples whole
Units (or locations); Holm over declared hypotheses and Benjamini–Hochberg over the rest, each
over one family, the run's Objective.

## Files

- `eda_helper/effect_sizes.py`, `eda_helper/intervals.py`
- `tests/toolbox/test_effect_sizes.py`, `tests/toolbox/test_intervals.py`
- `docs/guide/` one entry per effect size and for Holm, Benjamini–Hochberg, the bootstrap,
  the block bootstrap and the Unit-resampled interval (their place in the guide's coverage
  waits on G5)

## Implements

v1-06 (effect sizes that must be written: d, η², ω², the rank tests'); v1-10 (effect sizes
with intervals); v1-13 Accept B and Q49 (Holm for declared hypotheses, BH for the rest, a
family is one Objective's findings; effects in business units first, no size labels; 95%
intervals, analytic by default, bootstrap when skewed or small); v1-12 and v1-20 Accept B
(block bootstrap, block length from the autocorrelation, stated); v1-24 and v1-25 Q76
(intervals resampling whole Units); v1-21 Accept B (25th to 75th percentile contrast).

## Done when

- Tests hold each function against a worked value from its source or a library where one
  exists (statsmodels' `multipletests` for Holm and BH, SciPy's interval for a mean difference),
  and the block bootstrap's coverage on a synthetic autocorrelated series.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries are what a
  user sees: the beginner reader reads them; each records whether its source was checked.

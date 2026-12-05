# Checking the winning model's lead

Type: task
Status: open
Blocked by: 33, 42, 50

## What to build

D50 (the user, 2026-12-05): three graphs per Target in the Data packet that show whether explore's
winning model won honestly, and one Report warning when a check fires.

- **The mapped models** (D50 Q2): the set the Confirmation part scores, as ticket 48 left it.
- **The checks** (D50 Q3, Q5), in one new module, each from the Confirmation part's (and for
  the ranking the Validation part's) rows and the same Unit resamples the scores use:
  - the lead by bin: each row's error for the winner minus the runner-up's (the measure that
    ranks them: absolute error for a number Target, log loss for yes/no and classes), averaged
    in bins of each of the top Predictors (quantile bins of a measure, levels of a category,
    small levels pooled), each Segment and each period where the run has a date, each with its
    interval at the run's level; and the share of the lead each bin holds;
  - the ranking's stability: each mapped model's share of Unit resamples in which it ranks
    first, on each part;
  - predicted against actual on the Confirmation part, and each model's count of distinct
    predictions.
- **The warnings** (D50 Q5), one sentence each in the Report's model section, never a stop:
  first in fewer than half the resamples; the parts' winners differ; more than half the lead
  from one bin under a fifth of the rows; fewer than 5 distinct predictions on a number Target.
  Each threshold a Run file key under `suite` with its default, help text and range in
  `rules.json`.
- **The graphs** (D50 Q3), fixed graphs with Source lines (the Chart contract), drawn by default
  in the Data packet, in a new charts module: the lead by bin as one panel per binned column
  with the bins' intervals, the share of the lead marked; the ranking's stability as paired bars
  per model; predicted against actual as small multiples (a calibration curve for yes/no).
- **The guide:** one new entry, `checking-the-winner.md`, saying what each graph shows and when
  each warning fires, regenerating `guide.html` per the map's Notes only if this ticket is given
  that job; otherwise noted for the next regeneration.
- **The registry:** the two new modules' rows in `tools/toolbox_registry.py`.

## Files

- `eda_helper/winner_checks.py` (new), `eda_helper/charts_winner.py` (new)
- `eda_helper/steps_explore.py` (calling the checks after the Confirmation scores),
  `eda_helper/report_explore.py` (the warning sentences)
- `eda_helper/run_file.py`, `eda_helper/rules.json` (the threshold keys)
- `tools/toolbox_registry.py`
- `docs/guide/checking-the-winner.md` (new)
- `tests/toolbox/test_winner_checks.py` (new), `test_charts_winner.py` (new),
  `test_steps_explore.py`, `test_report_explore.py`, `test_run_file.py`

## Implements

D50 Q1 to Q6.

## Done when

- On synthetic data with a planted fragile lead (the winner better only in one Segment), the
  lead-by-bin check names that Segment and the Report warns; on data with an honest lead, no
  warning.
- A planted overturn (the Validation winner worse on Confirmation) warns; a constant-ish model
  on a number Target warns.
- The three graphs are in the Data packet for every Target and pass the Chart contract.
- Memory and time: the checks reuse the scores' resamples and predictions, with no new fit;
  a scaling test holds them within 2.5 times as rows double; `--full`.
- The warnings, the graphs' words and the guide entry: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

# Unusual rows and drift in explore

Type: task
Status: resolved
Blocked by: 19, 20, 28, G13

Blocked by 28 for `steps_explore.py`, `report_explore.py` and `segments.py`.

## What to build

D31 Q10 to Q12 in the explore step G13 adds, and in its Report.

- **Unusual rows** (Q10): shown and described by how they differ (19), with their row numbers
  in a Data packet table; "unusual rows" joins explore's Segments, so the Report says whether
  the models miss them more; fitting without them stays a variant only when named (38).
- **Drift** (Q11): PSI between Training and each other part, and between years when there is a
  date, with its readings; the sentence pointing to a periods run for shifts inside a year.
- **Adversarial validation** (Q12): its AUC and, over 0.7, the 5 Predictors that tell the parts
  apart.
- **The Run summary** records that adversarial validation read the Confirmation part's
  Predictors, and that this is not an opening (Q12).

## Files

- `eda_helper/steps_explore.py`, `eda_helper/report_explore.py`, `eda_helper/segments.py`,
  `eda_helper/run_summary.py`
- `tests/toolbox/test_steps_explore.py`, `test_report_explore.py`, `test_segments.py`,
  `test_run_summary.py`

## Implements

D31 Q10, Q11, Q12; G13.

## Done when

- On the example, the step's tables and sentences show and the Report passes `report_checks`.
- A planted shift between parts is named; the Confirmation part's opening count is unchanged.
- `--full` (run time and Report size). The sentences: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- The frozen tests replaced the empty-step check with a Split and year comparison and a
  real Explore run through Confirmation. Both failed on the base. The fixture later
  retained reference values in every Training decile so the planted shift had a finite
  PSI, and used a Target independent of the ranking of the offered Predictors. A separate
  two-Target check verifies that a column offered as a Predictor for one Target is excluded
  from drift and unusual-row scoring when it is also a Target.
- Explore runs the same scorer and drift methods as Describe once per Clean dataset.
  The scorer uses the top 1% of eligible Training rows to set its boundary and applies
  the fitted scorer and boundary to later parts using Predictor values. The Report
  and packet keep original row numbers. The Report compares each model's share of
  large misses in the unusual rows with its share across all its Validation rows.
  The Run summary marks the adversarial Predictor read separately from actual
  Confirmation openings.
- The standard synthetic study was checked using the saved Models and new executions of
  unusual rows and drift, Segments and Confirmation. The new step took 8.8 seconds and
  peaked at 11 MiB of traced Python allocations. The 5,196,553-byte Report passed the
  5 MiB limit and the Report honesty and chart checks. A separate freshly run planted
  study verified that the Predictor-only read added no Confirmation opening.
- Serial `--full` growth checks passed. Applying the Training scorer to later rows
  took 1.93 times as long at 500,000 as at 250,000 total rows and 1.10 times as long
  at 24 as at 12 Predictors. The width peak stayed within the flat-memory guard.
  PSI grew 2.02 times by rows and 1.99 times at 16 versus 8 Predictors, with its
  width peak also within the guard. Adversarial validation grew 1.30 times when
  the pair population doubled from 250,000 to 500,000 with the sample held at 200,000.
- The independent reviews led to one shared set of offered Predictors per Clean dataset,
  with saved category pooling applied regardless of Target order. Split metadata,
  Targets, columns derived from their Raw data Lineage, and named Derived columns
  without usable Lineage stay out of these diagnostics. Predictor names in the
  Report previews link to their Lineage; the Data packet retains plain values.
- The [beginner reader](../reports/34-beginner-reader.md) read the standard and planted
  Reports. The Guide source distinguishes helper positions from packet row numbers.
  The Report shows unusual-row marks by part and explains the size and definition of
  the large-miss difference. The generated Workflow overview now describes the working
  step. Guide generation remains in ticket 48.
- The Run summary states that its unusual-row estimate excludes applying the scorer
  to later rows. Ticket 36 can carry exact scored row counts into its stated-work
  formulas while retaining the Training sample sizes used to fit.
- On the refreshed dev base, the four focused Explore checks and the repository and
  Run summary guards passed. The standard Report was rebuilt from the saved Models
  and refreshed drift, Segment and Confirmation results. At 5,214,304 bytes it was
  below 5 MiB, with no Report honesty or chart contract findings. The separate
  planted end-to-end run used a fresh Confirmation opening and counted it once.

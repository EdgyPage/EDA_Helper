# Unusual rows and drift in explore

Type: task
Status: open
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

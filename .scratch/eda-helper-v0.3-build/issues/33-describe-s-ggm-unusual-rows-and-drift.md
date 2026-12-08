# describe's GGM, unusual rows and drift

Type: task
Status: resolved
Blocked by: 03, 10, 12, 19, 20, G13

Blocked by 19 for `steps_describe.py`.

## What to build

D46 Q2 ("outliers and drift join with 0.3") and D21 Q8 ("explore's number columns, and
describe's"), in describe's step G13 adds and its Report.

- **The Gaussian graphical model** over describe's number columns (12), drawn with 10's graph;
  an edge claims only "related once every other number column is adjusted for".
- **Unusual rows** (19): the top 1% shown and described by how they differ, with their row
  numbers in a Data packet table; never deleted.
- **Drift** (20): PSI between parts and between years, and adversarial validation; its
  Predictors only.
- Every finding exploratory, worded as association (D46 Q3).

## Files

- `eda_helper/steps_describe.py`, `eda_helper/report_describe.py`
- `tests/toolbox/test_steps_describe.py`, `tests/toolbox/test_report_describe.py`

## Implements

D46 Q2, Q3; D21 Q8; D31 Q9 to Q12 (in describe); G13.

## Done when

- On the example, each section shows and the Report passes `report_checks`.
- `--full` (a whole Workflow's run and Report size). The sentences: the beginner reader reads
  them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests first. Seven cases failed against the stub when they looked for the step's
  evidence, the Example Report's three new sections, and their order. The tests
  exercise the registered Describe step, the real Example run, and a planted
  adjusted relationship in complete Training rows.
- Dependency growth checks. Eight serial cases passed with `--full -n 0 -rP`.
  The Gaussian graph took 1.56 times as long at 8 versus 4 number columns on
  16,000 Training rows, and 1.11 times as long at 500,000 versus 250,000 Training
  rows with 4 columns and a 200,000-row fit cap. Its peak check passed. PSI took
  2.05 times as long at 500,000 versus 250,000 rows with 8 Predictors, and 2.02
  times as long at 16 versus 8 Predictors with 250,000 rows. Its width peak check
  passed. Adversarial validation took 1.37 times as long at 500,000 versus 250,000
  eligible rows per comparison, with 2 Predictors and a 200,000-row sample cap.
  The isolation forest took 1.99 times as long at 500,000 versus 250,000 Training
  rows with 12 numeric Predictors. At 40 Predictors, its working peak went from
  9.3 to 17.6 MiB (1.89 times), inside the allowance for row-sized output and
  scoring vectors. At 18,000 category levels, widening from 4 to 32 Predictors
  moved peak allocation from 1.9 to 2.1 MiB (about 1.11 times).
- Implementation. The checks use the Split's assigned rows and measured source columns.
  They exclude generated columns and Split bookkeeping. The adjusted graph uses number
  columns and keeps Units together when the Clean dataset supplies them. Unusual rows
  retain their original one-based Clean dataset row numbers. Yearly PSI uses the first
  Clean dataset date.
- Standards review. The inline graph is capped at 40 columns and 200 visible edges.
  Larger graphs stay complete in the Data packet. The caption distinguishes Training
  rows outside the draw from sampled rows with unusable numbers. The adversarial table
  uses readable headings and explains that a Training row can count in both comparisons.
  Unavailable findings now use an explicit caption fallback.
- Spec review. The Describe Report Summary cites the saved Predictor-read evidence. The
  separate association check still records one Confirmation opening. Ticket 34 owns
  the shared Run summary CSV wiring for the Predictor-read record.
- Test review. Corrected a literal backspace in the frozen retention assertion to the
  regex word-boundary escape. Added checks for the full packet graph above the inline
  bound and for the saved Predictor-read evidence alongside the Confirmation opening.
- [Beginner reader](../reports/33-beginner-reader.md). Clarified the fitted rows, the
  unusual-row comparison, and what held-out AUC and shuffled columns show. The reader
  saw the stale Describe notebook placeholder in `workflows.py`. The integration
  handoff is to replace the Describe wording separately from the Explore wording there.
  The Report uses the existing guide-link fallback until ticket 48 rebuilds the guide.
- Shared solver dependency. The baseline `GraphicalLassoCV` emitted an invalid-subtract
  warning during cross-validation and a convergence warning in the refit on the
  Example. Strict Example checks used an isolated import overlay of ticket 16's
  recovery snapshots for `graph_data.py` (`f4a31be3ba0b`) and `graphical_models.py`
  (`6296565c9bad`). Integrate with ticket 16's shared solver fix and rerun the strict
  Example check on the combined tree.
- Shared fit accounting. Describe uses the positive penalty grid entries reported by
  the solver. The stated-work formula uses one iteration factor across all CV fits and
  the final fit, so Describe supplies the solver's configured per-fit upper bound and
  labels it as such in the fit evidence. The evidence records the final fit's actual
  iterations separately when available. A fit that returns no accounting metadata
  contributes no quantified solver work, including when an exception interrupts the solver
  after some work has started. The Run summary still measures elapsed time.
- Verification. With the shared solver accounting overlay, 59 focused tests passed
  including stated work. Five unrelated scaling cases were deselected. All six
  Describe end-to-end checks passed. The actual Example Report passed the honesty,
  chart-contract, size and evidence checks. It was 1,291,744 bytes (25% of the 5 MiB
  limit), and the Gaussian graph drew four visible edges from 28,160 of 28,915
  Training rows (97.4%) across five source number columns. The overlay graph growth
  checks passed at 1.57 times for 4 to 8 columns on 16,000 Training rows and 1.16
  times for 250,000 to 500,000 Training rows at 4 columns with the 200,000-row cap.
  Outside the overlay, 199 repository standards checks, the two repository policy
  scans, and the planted graph fit passed.
- Accounting overlay. The newer isolated snapshots were `graph_data.py`
  (`d6c879ee3c21`), `graphical_models.py` (`b45796f7ec03`) and `intervals.py`
  (`caed951a0782`). The Example counted 16 positive grid entries and a cap of
  1,000 solver iterations per fit in the stated work. The fit evidence recorded
  three actual final iterations. The reader clarified that the entries are
  candidate penalty settings.

# Predicting on new data

Type: task
Status: open
Blocked by: 42

## What to build

D20 Q18, D18 Q9, D01 Q24 and D28 Q15: the third public name, `predict(path)`.

- **Its input** (D18 Q9): a path only, a Raw data file or Batch folder, read as strings through
  `read.raw_chunks` and the Study's Cleaning scripts (`cleaning.cleaned_raw_chunks`).
- **Replay** (D01 Q24, D20 Q18): the types, the transforms with their fitted λ, the pooled levels
  and the fills (D28 Q15), chunk by chunk; a level never seen in Training or a value outside the
  range the model saw is named, never silently guessed.
- **The prediction table** (D20 Q18): written to `<run>/predictions/<model>-<date>.csv` as it
  goes, never holding the whole file: the row number and the Unit key where there is one; the
  prediction, or each class's chance; `interval_low` and `interval_high` where the model gives an
  interval; `uncertain_because` ("level 'X' of site not seen in Training", "price 9,400 above
  the Training range", "price missing, filled with 12.4"), empty when nothing applies. It returns
  the file's path and prints a count of rows by reason.

## Files

- `eda_helper/predictions.py`
- `tests/toolbox/test_predictions.py`

## Implements

D20 Q18; D18 Q9; D01 Q24; D28 Q15 (filled values in `uncertain_because`).

## Done when

- Predicting the run's own Validation rows from their Raw data gives the run's predictions.
- Each reason shows on a planted row; a DataFrame passed in is refused with the docstring's
  advice.
- Memory: the peak stays flat as the Raw file doubles (chunks); time doubles at most 2.5 times
  as the rows double (250,000 to 500,000).
- The docstring, printout and table's columns: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

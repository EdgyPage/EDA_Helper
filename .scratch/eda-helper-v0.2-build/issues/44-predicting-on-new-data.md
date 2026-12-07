# Predicting on new data

Type: task
Status: resolved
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

- The [beginner reader](../reports/44-beginner-reader.md) read the new docstring,
  output columns and refusals. The wording now explains when fits share an output
  filename, what the written row count includes, why predictions can be blank, and
  why one row can appear under several reasons.
- The final Spec pass confirmed saved Period replay, fitted fills for failed boolean and
  ordinal parsing, and the missing Unit key refusal. Prediction uses the adaptive Raw reader
  and sizes scoring slices by encoded width and class count.
- Dev's full selection excluding the separately run scaling tests passed (5,328 passed,
  one skipped). The isolated scaling selection passed 63 checks with one expected failure.

- The builder first added a public `FittedModel.predict(path)` test using the original
  Validation rows before implementing the writer. The synthetic Study now also verifies
  replay of a Cleaning script, Box–Cox with the run's λ, a Training fill and its indicator,
  and a number and a yes/no Target.
- The writer stages the CSV until it is complete. It preserves original one-based Raw
  data row numbers for rows kept by Cleaning, and gives no score to a row the model cannot
  encode. The reason and counts explain extrapolation, fills, and novel levels, and the
  reason names a pooled level when one is used. The current models supply point estimates
  or class probabilities through their production predict functions.
- Outside Files: the column cache shares its cast for a single chunk. The Cleaning reader
  accepts the original source name for one new input and can keep row numbers continuous
  across several sources. Default arguments keep prepare's existing behavior. Prediction
  checks the recorded script hash and replays each source in a Batch whose files match
  the original names. For a single new source, its name selects the original where several
  could fit. An ambiguous name is refused. Period search's existing assignment functions
  also accept the labels saved in a Derived set's copy of the Period run's Run file,
  including its Segment restriction and the established `outside` label. A Derived
  column without a recorded recipe still needs its named column in the new input.
- Review fixes: the Model card must still match the opened fit. The CSV requires the
  original Unit key column when the run had one and carries its legitimate missing values.
  An invalid yes/no or ordinal reading receives the saved missing-level fill where fitted
  and records the unreadable level as well as the fill. Sparse reasons are joined in
  balanced passes and training level membership uses sorted labels.
- The input chunk size comes from Raw data's existing adaptive reader. At a fixed fit,
  doubling incoming rows roughly doubles streaming work. File width affects the number
  of Raw field values read, and model width affects the work per chunk and the model's
  design width. The live input and output tables depend on the current chunk, not the
  incoming file's total rows. The original Training encoding is reconstructed once per
  call to recover the model's levels and bounds, then its row-sized arrays are released.
  The effective design and class widths cap each encoding slice using the reader's
  resource-sizing rule. The estimator retains its inner batching. On 250,000 and 500,000
  incoming rows of orders, the fastest of three timings was 1.7909 s and 3.6114 s (2.02
  times), and Python's traced peak was 35.98 and 36.01 MiB (1.001 times). The focused scaling
  test passed.
- Both newest-library CI jobs at `e45f081` reported a pandas warning when the Batch offered
  an unassigned category. Prediction now removes values outside the fitted vocabulary
  after it handles pooling and fills. The original level stays in the uncertainty reason.
  The [beginner reader](../reports/44-beginner-reader.md) checked that wording.

### For CHANGES.md

- A saved model predicts from a Raw data file or Batch folder and writes a CSV with the
  predictions and the reason for any uncertainty.

# Graphs of a model

Type: task
Status: resolved
Blocked by: 01, 02

## What to build

Four fixed graphs in `charts_models.py`, each drawn from 02's record, meeting the Chart
contract (a title, axis titles with units, a legend at two series, a Source line under the
graph and in its `<desc>`) and the palette (no new colour, no `style=`).

- **The model curve** (D32 Q14): the model's average prediction over 20 points from the
  Predictor's 5th to 95th percentile, with 50 faint ICE lines behind it. Its caption says it
  shows the model, not the world, and that Predictors which move together make the curve less
  trustworthy.
- **The learning curve** (D32 Q15): the Validation score at each Training size, with its
  interval.
- **The cost curve** (D34 Q22): expected cost per row against the threshold, the chosen
  threshold and 0.5 marked, the interval as a band.
- **The search's path** (D25 Q7): the best Validation score so far against the fits spent.
- Each joins `test_chart_contract.py`'s fixed graphs.

## Files

- `eda_helper/charts_models.py`
- `tests/toolbox/test_charts_models.py` (new), `tests/toolbox/test_chart_contract.py`

## Implements

D32 Q14, Q15; D34 Q22; D25 Q7; D01 Q15 (a Source line on every graph).

## Done when

- Each graph passes the contract check, and the colour and `style=` test.
- The model curve's time is flat in the rows (it draws a fixed 2,000-row sample's lines).
- The captions are what a user reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: the four public `charts_models` functions consume ticket 02's records and join
  the fixed-graph contract, including the Report's Source line and palette. The model curve
  uses the same 2,000-row sample record at 250,000 and 500,000 source rows; its 20 points, 51
  lines and SVG element count stay fixed. A separate timed check uses the shared scaling
  helper on that same renderer workload. The focused `pytest --full -n 0 -p no:cacheprovider`
  run over the two chart test files had 22 expected failures (the four renderers are missing)
  and 84 passes.
- Implement phase: the four renderers share the frame, marks and Source line helpers and carry
  the values they draw in their data tables. The model curve counts the sampled rows supplied
  by its caller. The other curves count the rows of their input summaries, which carry no
  source-population counts or Validation score units. The Report wiring can take
  `charts_models.CSS` alongside the shared frame CSS.
- Implementation checks: 255 passed across the two chart files, colours and styles, and
  planning references, using `pytest --full -n 0 -p no:cacheprovider`. The Windows serial
  run of `pytest tests/toolbox/test_charts_models.py --full -m scaling -n 0 -rP` measured
  0.97× when source-row metadata doubled from 250,000 to 500,000 (bound 2.5×). Both cases
  rendered the same precomputed 2,000-row sample's 20 Predictor values and 51 lines. The
  timing covers rendering and the chart's data table. The record producer owns the sampling
  and predictions.
- Standards review: the model curve's default series and the frame's default legend now use
  explicit conditions. The cost curve reads the interval endpoints from its data table and
  reuses them for the band and axis range.
- Spec review: both Validation charts accept optional `score_title` and `score_units` keyword
  arguments. Existing calls retain their labels. A separate SVG test checks that both the
  vertical axis and the plotted points identify median miss in days.
- Review-fix checks: 256 passed across the chart, colour and style, and planning reference tests
  with `--full -n 0 -p no:cacheprovider`. The fixed-record rendering check measured 1.01x with
  the same precomputed record at 250,000 and 500,000 source rows (bound 2.5x).
- The model curve caption starts with the Predictor varied, the inputs held fixed and the
  sample used for prediction. The summary captions explain their counts. The cost caption
  identifies 0.5 as the comparison cutoff on predicted probability. The cost and search
  captions describe Confirmation as a separate check. [Beginner reader report](../reports/06-beginner-reader.md)
- For Workflow wiring, pass `score_title` and `score_units` from the scoring rule to the
  learning and search charts. Explain which direction is better using that rule in the
  surrounding Report text. Identify the Split part used to estimate the plotted costs and
  report any cost check on Confirmation separately. Read the figures in the live Report to
  check that the captions and Source lines make the sample and summary counts clear.
- Wording checks: 344 passed across the model charts, chart contract, Report, colour and
  style, and planning reference tests with `--full -n 0 -p no:cacheprovider`.
- Suite fixes: replaced the search renderer's lambda with a named marks function and
  wrapped the chart and test lines flagged by Ruff. `ruff check --no-cache .` passed.
  The repo standards, model chart, and chart contract tests all passed (111 tests,
  using `--full -n 0 -p no:cacheprovider`).
- Finish check: the plain suite with the default workers and `-p no:cacheprovider`
  passed (5,518 passed, one existing SciPy version skip).
- For CHANGES.md: added fixed graphs for a model's predictions, Validation scores at
  different Training sizes, expected costs across thresholds, and the search's best
  Validation score over completed fits.

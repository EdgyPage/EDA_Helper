# The undirected graph and calibration's two curves

Type: task
Status: resolved
Blocked by: 06

Blocked by 06 for `test_chart_contract.py` only.

## What to build

Two changes to `charts_findings.py`, each meeting the Chart contract and the palette.

- **The Gaussian graphical model's drawing** (D21 Q8): the Causal graph's layout code, with
  undirected edges only, each edge's width showing its partial correlation, edges under 0.02
  hidden, from 02's record. Its caption says an edge means "related once every other number
  column is adjusted for", never a direction or a cause.
- **The calibration chart with both curves** (D23 Q22, D01 Q27): before and after the repair,
  for a model whose chances were reweighted or resampled; one curve as today otherwise.

## Files

- `eda_helper/charts_findings.py`
- `tests/toolbox/test_charts_findings.py`, `tests/toolbox/test_chart_contract.py`

## Implements

D21 Q8 (the drawing); D23 Q22 and D01 Q27 (both curves).

## Done when

- Both graphs pass the contract check and the colour and `style=` test; the undirected graph
  is checked as a diagram, as the Causal graph is.
- No edge under 0.02 is drawn; a planted pair of curves shows both with a legend.
- The captions: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase covers the public Chart seam for `undirected_graph_chart` with the shared
  `UndirectedEdge` records and `calibration_curve_chart` with optional `after_repair` bins.
  The fixtures check signed partial-correlation widths, the 0.02 boundary, both calibration
  curves on one pair of probability axes, their legend, and unchanged one-curve rendering.
  The Chart contract covers Source lines, the diagram's one axis, the calibration axes, and
  the palette and style rules.
- The rendering checks count SVG marks. The diagram keeps 40 columns with three drawn edges
  as the supplied weak edges grow, and in a separate case as source-row metadata grows from
  250,000 to 500,000 with the same 200,000-row sample. Calibration renders the same two sets
  of four bins at those source-row counts. Fit and bin computation are covered separately by
  their owning tickets.
- The focused pytest run on both chart test files had 15 expected failures and 156 passes.
  The new renderer is absent and the existing calibration renderer does not yet accept
  `after_repair`. Ruff and `git diff --check` passed. The tests-only patch is frozen in
  `.pytest_cache/v03-tests-phase.diff`.
- Implementation shares the Causal graph's box and arc layout. The undirected renderer
  filters by magnitude before laying out arcs, shows the signed values in tooltips and
  the table, and counts Training sample rows in the Source line. The calibration overlay
  uses the same panel drawing as the single-curve chart and counts the Validation rows once.
- The rendering checks held 40 boxes and three arcs with 774 additional hidden edges
  supplied. At 250,000 and 500,000 source rows, the same 200,000-row sample produced the
  same undirected diagram marks, and two sets of four bins produced eight calibration
  marks. The graph scans the supplied edges once before layout. The calibration chart
  reads its bin summaries. Neither visits individual records.
- Review fixes rank the forward edge slots once per box and direction. Each drawn arc
  then looks up its coordinates. The Causal graph SVG matched the base byte for byte
  on a mixed-direction fixture, with reversed edge order, and with a repeated slot.
- The chart's width check from the frozen tests now checks the group's stroke width
  and the CSS that makes each edge inherit it. The redundant width on each path was
  removed. The width order, positive minimum, threshold, and absence of arrowheads
  are still checked.
- The paired Calibration renderer raises `ValueError` when the two bin summaries total
  different numbers of Validation rows. The new 40-versus-44-row test failed before the
  guard and passed after it. The prior single-curve path still passes its original test.
- In the focused serial scaling run, doubling visible arcs from 4,096 to 8,192 at
  192 Nodes took 2.00 times as long. Doubling Nodes from 96 to 192 at degree 24 took
  2.26 times as long. Doubling source-row metadata from 250,000 to 500,000 at fixed output
  took 0.93 times as long and passed the shared flat-peak check. The layout timings
  isolate ranking and placement. The SVG and data table still need one entry per
  visible edge, so a dense diagram's output can grow quadratically with its Nodes.
  One earlier run measured 2.85 times at fixed degree, above the 2.5 bound. The focused
  serial rerun and the subsequent grouped run passed with the same workloads and bound.
- Reproduce with `.venv/Scripts/python -B -m pytest --full -m scaling -n 0
  -p no:cacheprovider -rP tests/toolbox/test_charts_findings.py`. The grouped `--full`
  no-cache run over the two
  chart test files and the repo standards, one-way, and colours and styles checks passed
  all 260 tests.
- The [beginner reader report](../reports/10-beginner-reader.md) prompted both caption
  revisions and the undirected graph's Source wording. The arcs describe an estimated
  association while holding the other number columns fixed and show how the cutoff applies
  to either sign. The Source line counts rows outside the fit without assigning a reason.
  Each calibration curve groups the same Validation rows by its own predictions. The
  caption distinguishes the reference diagonal from the dashed after-repair curve.
- The frozen caption assertion now checks for an estimated association holding the other
  number columns fixed. The Source assertion keeps the original row counts and also checks
  that omitted rows are described as outside the fit.
- The Standards and Spec reviews are addressed in the fixes above.
- Repo-wide `-m ruff check --no-cache` passed, and the separate Standards and One Way run
  passed all 43 tests. The ordinary `-m pytest -p no:cacheprovider` run passed 5,739 tests
  in 840.65 seconds. One test was skipped for the SciPy version and two for the Windows
  alias-creation privilege. The drift ledger has no open items.

### Rows for the one-function table

| Task | The one function |
| --- | --- |
| Place boxes and connecting arcs in a diagram | `charts_findings._diagram_layout` |
| Draw one calibration panel and its curves | `charts_findings._calibration_panel` |

### For CHANGES.md

- Draw undirected relationships between number columns with thicker arcs for stronger
  partial correlations. Compare Validation calibration before and after repair in one chart.

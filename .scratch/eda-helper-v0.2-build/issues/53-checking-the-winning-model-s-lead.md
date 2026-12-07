# Checking the winning model's lead

Type: task
Status: resolved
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
- `eda_helper/intervals.py`, `suite_models.py`, `segments.py` and `test_suite_models.py`
  for shared scoring and bounded resample reuse
- `eda_helper/report.py`, `dashboard.py`, generated `dashboard.html` and `test_dashboard.py`
  and `test_dashboard_graph_and_plan.py` for packet figure registration and threshold controls
- `eda_helper/workflows.py`, generated `docs/workflows.md` and `test_workflows.py` to
  keep warning thresholds out of the Step fingerprints
- `reports/53-beginner-reader.md` for the reader's findings and wording fixes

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

- Tests phase. Synthetic scored arrays pin a small Segment's whole lead, a lead shared
  evenly, a reversal between parts, the distinct-prediction limit, weighted row loss,
  binary and multiclass log loss, and whole-Unit ranking frequency from seed 11.
  `winner_checks.PartPredictions` passes current arrays and Split weights into
  `checks_of`. It accepts an iterator of (group, bin, row positions) from Confirmation.
  `WinnerChecks` exposes `lead`, `stability`, `distinct_predictions` and `warnings`.
  The row-scaling test holds settings, models, bins and resamples fixed.
- The Chart contract tests call `charts_winner.charts_of` on the checks and the scored
  Confirmation arrays. The workflow test checks the three per-Target SVG/CSV pairs in the
  packet. The Report test reads a warning from `table:winner-warnings-<target>` in the
  Confirmation result and requires it once in that Target's Models section.
- The Run file tests fix defaults of 0.5, 0.5, 0.2 and 5 for
  `winner_min_first_share`, `winner_max_lead_share`, `winner_small_bin_share` and
  `winner_min_distinct`. Share limits outside zero to one warn. Red evidence was seven
  expected Run file failures and two import errors for the missing new modules.
  Existing fixture-heavy and timed tests were not run in the Tests phase.
- Implementation note. Model scoring uses the canonical Unit draw stream with the same
  seed, level and part, then discards its batches. Reuse the stream with predictions already
  available to Confirmation. Whole-Unit samples are distinct from estimated per-part
  scores and their confidence limits. The existing leaderboard ranks numbers by median
  and 90th-percentile errors, and yes/no or each class by AUC and calibration. The row
  contribution plot uses the specified absolute loss or log loss. The reversal fixtures
  agree under both measures, preserving the existing leaderboard rule.

- Implementation handoff. The scoring pass discards its whole-Unit count batches, and the
  Validation step retains summary scores in its checkpoint. The checks replay the same
  canonical draws, one model at a time, keeping a bounded count batch, one Unit-loss column,
  and one scalar per model and draw. This adds one draw-stream pass per mapped model and part
  plus one per lead bin family, split into bounded batches if bins overlap heavily.
  The existing scoring interfaces and checkpoint fields
  remain unchanged. The chart names the diagnostic loss separately from the leaderboard score.

- The Dashboard reads and edits the new thresholds with the same checks as the Run file.
  Regenerated its HTML, refreshed the six frozen hashes in `test_dashboard.py` from the actual
  Dashboard script in Node 22, and checked its invalid-type and outside-range messages on the
  new thresholds. The Run file key-order expectation now lists the four new fields.
- The whole-Target diagnostic for several classes compares average log loss across classes
  among the mapped models. The existing leaderboards still rank each class against the rest.
  Measure Predictors use fifths, and categorical Predictors use the fitted pooled levels.
  The first five come from the winning model's saved importance order where it exists, or
  its Predictor list. Clusters are omitted from the lead bins because the existing Segment
  code has no repeatable Confirmation rule for them. The plain fit's prediction count stays
  visible and follows the same numeric warning rule.
- The Workflow now gives Confirmation the four suite thresholds it reads and the Models
  step only the previous suite keys it reads. A threshold change therefore keeps the
  Models checkpoint. Updated the generated Workflow overview to match. The missing
  multiclass winner Model card falls back to the offered full Predictor list.
  Updated the Workflow reads expectation to keep the model settings and the winner
  thresholds separate.

- Fix. The Models step saves the mapped models' Validation ranking vectors in its existing
  profile. The Confirmation score pass supplies its vectors directly. An older profile
  with no vectors takes the compatible scoring fallback. A threshold edit is covered by a
  fingerprint regression that keeps the Models and Segments fingerprints and changes
  Confirmation's.
- The shared scoring and intervals code passes through the ranking keys during the existing
  Unit resample pass. It keeps two scalars per model per draw rather than a matrix of Unit
  memberships. Numeric and yes/no stability uses the metrics from the existing leaderboard.
  The lead still measures absolute or log loss. The fallback replays draws only for missing
  saved ranking keys.
- The existing Confirmation table again re-forms only its selected Segments. The winner
  checks retain the rules, rather than Validation or Confirmation membership arrays, for
  their repeatable Segments. Ordinary Grouping columns are visited one at a time. An
  overlapping tree or scan membership is computed only when its bin is needed, and
  Clusters are omitted because Confirmation cannot re-form them. Growth checks double
  overlapping Segment rules at fixed rows and bound the corresponding peak.
- The whole-Target winner for a Target with several classes is chosen from the existing
  whole-Target log loss before its Model card is read. Importances are sorted by finite
  value with stable ties, and a missing card falls back to offered Predictors. Added tests
  for these paths and for the saved ranking state.
- The shared `report.add_packet_figure` registration validates the Source and Chart
  identity without rendering unused embedded Report HTML. The standalone SVGs display
  their method and actual class labels. A guide link is added once the built guide contains
  the entry. Seven focused chart and registration tests passed in the packet-figure fix.
  The Explore step test keeps its Report stub for unrelated figures and uses this real
  registration on every Target when testing the packet SVG and CSV files.
- Fix. Warning threshold edits leave every Step fingerprint unchanged, including
  Confirmation. The Confirmation checkpoint stores observed shares, winner names and
  distinct counts, alongside the unchanged lead and graph tables. Report rendering applies
  the current suite limits to those facts without reopening the held-out part. A focused
  test compares two Reports made from the same facts and checks that the same packet
  graphs are registered. The Workflow overview and reads expectation now reflect this
  Report-only setting.
- Checked the guide against D50 and the shared ranking and Unit interval sources. A bin
  with no represented Units in some resamples keeps its point estimate without an
  interval, verified with a one-Unit bin. Applied the navigation and wording fixes from
  [the beginner-reader report](../reports/53-beginner-reader.md). Guide regeneration stays
  with the release ticket.

- The shared scoring pass uses the baseline prediction array for its own row and counts
  distinct Units once per part. The count is common to every model on that part, which
  removes a row-level Unit sort from each model's score. This keeps the existing output
  counts and score columns.
- Fix. The Validation score table has its own builder, the shared score pass uses direct
  defaults for Unit keys, weights and empty bins, and the runner-up lookup checks for an
  alternative before taking it. The tree rules, winner checks and saved-draw tests passed
  together (22 tests), and Ruff passed on the three edited Python files.

- The serial scaling checks passed at 250,000 and 500,000 rows (2.05 times the work time),
  four and eight overlapping bins (1.34 times), four and eight mapped models (1.79 times),
  and four and eight re-formed Segment rules (2.15 times). Each was within the 2.5-fold
  bound, and the three peak checks passed. The rate depends on rows, resamples, mapped models
  and overlapping memberships. The measurements vary one dimension at a time.
- The full Windows sweep found one Dashboard snapshot whose saved Run file lacked the new
  threshold defaults. The snapshot now includes the four defaults the Dashboard writes. The
  same sweep exposed an older README tutorial error from the runtime preview command.
  The sweep passed 5,462 tests outside those two issues. The README fix landed separately
  in `e06bd76`, and the integrated retest of the README tutorial and Dashboard passed all
  64 tests. The final CI sweep remains the release check.

### For CHANGES.md

- Explore puts three Winner checks in the Data packet for each Target and warns in the
  Report when the checks find a fragile lead. Warning thresholds can change without
  fitting the models again or reopening Confirmation.

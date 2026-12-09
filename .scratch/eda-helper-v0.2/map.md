# EDA Helper 0.2: one way to write it, fast at size, models and graphs on request, notes and a Run summary

Label: wayfinder:map

Charted 2026-12-04 from the user's request: "This is the .2 version change." Its five themes:
coding and module standards with "one way to do it" and strong seams, and HTML that reuses
its styles and palette ("do not invent colors every single time"); "a focus on optimization
for runtime performance", with the libraries "tight to the cluster a data analyst/data
scientist would be expected to use, especially on main"; "a model library that data can be
fitted to", so a run can "rerun on the best types of models" with "visibility in the
configurations on what types of models I actually have available"; "places for human typed
explanations" in the Reports; and "the performance metrics of the suite while running", with
"start times, end times, and some sort of estimation of computational work done", saving
nothing "that can be used to identify the computer or runtime environment". Added in the
grilling: graphs drawn on request "without necessarily generating all 1k plus viable graphs",
each one able to say where it came from.

## Destination

A 0.2 spec for EDA Helper, ready to build ticket by ticket in its own build map, as v1's was:
the Python and HTML standards and the tests that hold them, the performance rule and the work
list from profiling at size, the Model library and how a Run file chooses from it, the Graph
menu and Graph requests with a Source line on every graph, Analyst notes, the Run summary,
using a run's models afterwards, a `describe` Workflow that explores without a Target, graphical models, augmentation, selection and dimensionality reduction kept where
they make models better, a catalog of rote features per column type, interactions found by
screening, a guided, budgeted search through all of it, and the rest of a data scientist's
workflow: missing data, leakage, quality rules, outliers and drift, model understanding,
conformal intervals, cost-based decisions, the Six Sigma views, power, designed experiments,
forecasting, time-to-event, and text and location columns.
It ships in three releases from this one map (Q36), each ticket tagged with a `Release:` line:
0.2, 0.3 and 0.4, each with its own build map; the user raises the version at each export.

## Notes

**The aim, in the user's words.** "I want the EDA project to be a baseline data cleaning, data
augmenting, feature engineered, model sweep on generalized columns of different types of data
... I want basic, rudimentary ideas that are too tedious to code by hand over and over again
covered." The person confirms each column's type; the Toolbox does the rote work for each type.

**Plan, then build.** Every ticket here decides; none builds beyond a throwaway prototype. Each
release's build gets its own map (`.scratch/eda-helper-v0.2-build/map.md` first), as v1's did.

**Three releases** (Q36). 0.2: standards, the Run summary, performance, the Model library, Model
cards and prediction, graphs, notes, missing data, leakage and quality rules. 0.3: graphical
models, augmentation, selection and reduction, interactions, rote features, the guided search,
outliers and drift, model understanding, conformal intervals and decisions from costs. 0.4: the
Six Sigma views, power, designed experiments, forecasting, time-to-event, text and location
columns. A release's tickets are worked before the next's, unless a later one blocks it.

**When it starts.** v1's build is still running when this map is charted. The frontier opens
once v1 is built and pushed (ticket 19 takes in the user's whiteboard review first), except
research ticket 06, which reads no code in flux. Code facts are read from v1 as committed.

**Everything v1 set still holds:** offline, about 1 GB working and 2 GB at peak, Python 3.12 to
3.13, honest cited Reports, the eleven public names until a ticket adds one, the glossary's
words. Read v1's map Notes, `AGENTS.md`, `CONTEXT.md` and `docs/agents/standards.md` before any
ticket.

**What ships names no planning record** (the user, 2026-12-05): nothing on `main` says "work computer" or cites a ticket, question or build map; v1 build ticket 63 adds the test.

**Graduated from the fog** (2026-12-05, rounds 5 and 6): [A claim's test and
p-value](issues/47-a-claim-s-test-and-p-value.md) (0.3, built beside 32 and 34, read by 36) and
[A category exposure's effect per level](issues/48-a-category-exposure-s-effect-per-level.md)
(0.4, beside 37 and shared with effects).

**Libraries stay fixed.** The Toolbox imports numpy, pandas, scipy, statsmodels and
scikit-learn, with pyarrow and matplotlib optional. Nothing in 0.2 adds one to `main`.
Dev-only tools (pytest, ruff) stay off `main`.

**Size.** Performance is judged at 1,000,000 rows by 40 columns. Scaling tests time the hot
paths at 250,000 and 500,000 rows to keep CI short.

**Order of the build.** Standards and their tests first, since they constrain the rest; then
the Run summary, the measuring stick; then performance; then the Model library; then the Graph
menu, Graph requests and Source lines; then Analyst notes. Each ticket that changes what a user
sees also updates the Copilot files and the Statistics guide.

**Skills.** Grilling tickets call `grilling` and `domain-modeling`; prototypes call
`prototype`; research calls `research`, with sources per the user's rule (Wikipedia or another
large trusted site where it makes sense). Module shapes use `codebase-design`'s words.

## Decisions so far

- [The 0.2 themes](issues/01-the-0.2-themes.md): the six themes' shape, settled in one
  grilling: test-held standards in a Python part and an HTML part, a row-loop rule, the Model
  library chosen by `suite.only`, Graph requests drawn from a `graphs` section, Analyst notes
  in `notes.md`, and a Run summary in UTC that names no computer; later, a Model card, an exact
  refit and a hash-checked pickle per fitted model, to predict on new data after the run;
  probabilistic graphical models (Markov blankets, a Bayesian network, a Gaussian graphical
  model); data augmentation, selection and dimensionality reduction explored, to become standard
  where they help; and a guided, budgeted search with interactions screened and a catalog of
  rote features per column type.
- [Each method's stated cost](issues/06-each-method-s-stated-cost.md): big O for every model and heavy method in the Toolbox's sizes; the uncapped 2,000-resample intervals, not the models, look like the cost at size.
- [Tabular data augmentation](issues/22-tabular-data-augmentation.md): class weights with a prior shift and rare-class-keeping samples by default, SMOTE only when named, synthetic rows out; balancing rarely helps a strong learner and breaks calibration.
- [Dimensionality reduction for tabular models](issues/24-dimensionality-reduction-for-tabular-models.md): cluster means where collinear, PCA or FAMD for the weak learners, PLS or LDA projections, and Unit-grouped target encoding by default; rotation costs the trees their lead.
- [The code as it stands](issues/02-the-code-as-it-stands.md): one import cycle closed by four `study` imports, 8 imports up a layer, no stray colours or `style=`, half the Dashboard's script restating Python rules, one per-row Python call on a Workflow's path, and many choices made 2 to 6 ways (findings on `research/02-the-code-as-it-stands`).
- [The v1 whiteboard review](issues/19-the-v1-whiteboard-review.md): thirty decisions, every recommendation taken; nineteen become a v1 fix wave on dev, the rest are confirmed as built, glossary and rule edits, or 0.2 fog.

- [The one way table](issues/03-the-one-way-table.md): frozen dataclasses for records, `refuse` for the person and `ValueError` for a bug, numbers through `page.number_text`, one `paths.py`, one table and element builder, the Dashboard's rule data in one shared JSON file.
- [The Run summary's record](issues/05-the-run-summary-s-record.md): per piece, UTC start and end, seconds, memory peak, rows by columns and the filled-in big O; library versions; never host, user, paths, hardware, OS or time zone; resumed pieces marked by sitting.
- [Choosing models in the Run file](issues/10-choosing-models-in-the-run-file.md): `suite.only` takes names or `"best"`, the top 3 per Target from the latest run of the same Objective, refusing if its Targets or Predictors differ; reruns from the models step. Amended by round 9 (2026-12-05): the leaderboard rule applies to every model choice, so `"best"` re-runs the best of each family in the top 10, not only the single winner.
- [The Graph menu](issues/13-the-graph-menu.md): histogram, box, bar, weekly line, binned scatter or hexbin, a two-category heatmap, Q-Q, calibration and the effects dot plot; 8 levels at most; a misfit refused, naming the kinds that fit.
- [The Source line and a graph's own text](issues/14-the-source-line-and-a-graph-s-own-text.md): an automatic "Y by X" title, axis units, a legend at two series, and a Source line also kept in the SVG's `<desc>`.
- [Analyst notes](issues/17-analyst-notes.md): `notes.md` with a heading per Report section id, empty slots in the editing view only, styled as the person's and never cited, carried in the Data packet.
- [A leakage audit](issues/29-a-leakage-audit.md): a too-good column or a predicting identifier is proposed out; a column recorded after the outcome or a child of the Target is refused; duplicates across parts are warned and kept in one part.
- [Data quality rules and duplicates](issues/30-data-quality-rules-and-duplicates.md): duplicate rows and keys proposed out with counts; Run file rules read by a fixed grammar, failing rows left out with a count or refused per rule; a Data quality section in prepare's Report.
- [The rote feature catalog](issues/27-the-rote-feature-catalog.md) (0.3): cheap safe features on, costly or leak-prone ones proposed or named, per type; the person may fill missing values by mean, median or mode, or missing as a level; a "will get" column on the Types form.

- [The tests that hold the standards](issues/04-the-tests-that-hold-the-standards.md): source-read colour and `style=` test, a `LAYERS` table with no upward imports or cycles, a row-loop test, and `Chart` fields every graph must fill.
- [Units of work and the time estimate](issues/07-units-of-work-and-the-time-estimate.md): a unit is the stated big O with the run's sizes filled in; seconds per unit per step from the last 3 runs; a range, or shares and "can't estimate yet".
- [Model settings](issues/11-model-settings.md): a vetted list per model with defaults and ranges in `suite.settings`, refused outside them, a memory check at 1 GB, each change stated in the Report and the Model card.
- [Graph requests](issues/15-graph-requests.md): a `graphs` list of up to 50 requests with ids from what they ask, drawn by `go()` with no step rerun, links past 5 MB.
- [Using a run's models afterwards](issues/20-using-a-run-s-models-afterwards.md): `run.model(...)` loads a hash-checked pickle or refits exactly, `predict(path)` writes a prediction table with `uncertain_because`, a Model card per model; the user OK'd the pickle policy entry.
- [Augmentation and selection as standard practice](issues/23-augmentation-and-selection-as-standard-practice.md) (0.3): default variants kept only where they beat the plain fit, target encoding at 50 levels, `suite.search` default/off/overnight with a cap of 12, calibration after reweighting.
- [The Dashboard to take away](issues/42-the-dashboard-to-take-away.md): one self-contained `dashboard-<run>.html` written at each stop, carrying no data row, saving one `run.edit.json` that `apply_edit` checks by hash.

- [Public names in 0.2](issues/18-public-names-in-0.2.md): three new names, fourteen in all: `run.model(...)`, its `predict(path)` (a path only) and its `card`; notes shown by a CSS-only `report.html#notes` view, `notes.md` seeded by `go()`; the packet written by `new_run`, `apply_edit` and `go()`.
- [Missing data and imputation](issues/28-missing-data-and-imputation.md): missing as a level for categories by default, number fills named in `columns.fills` or proposed past 10% of Training lost, models only, counted as filled; a missingness profile and a missing-versus-Target finding; iterative imputation only in 0.3's overnight sweep.
- [Comparing runs](issues/44-comparing-runs.md): `compare_with` adds a descriptive "Compared with" section to the newer Report in 0.2; the paired difference waits for 0.3 (ticket 45).

- [Exploring without a Target](issues/46-exploring-without-a-target.md): a `describe` Workflow from explore's functions: distributions, missingness, every pair's association ranked by effect size, collinear clusters, row groups and control charts; the top pairs checked on Confirmation; "Questions worth asking" to copy into explore.

- [The Model library on screen](issues/12-the-model-library-on-screen.md): prototype found usable: a three-way switch for `suite.add`, `suite.only` and `"best"`, per-Target fit, settings and cost beside each row, warnings never refusals; two SVM rows added (`linear_svr`, `approximate_kernel_svm`), and the regression rows renamed apart from the distributions.
- [Asking for a graph on screen](issues/16-asking-for-a-graph-on-screen.md): prototype found usable: columns or a run table, only fitting kinds offered with fixed sketches, duplicates and the 50 cap warned, run-table ids `graph:<kind>-<table>-<y>-by-<x>`.

- [Profiling at size](issues/08-profiling-at-size.md): at 1,000,000 rows by 40 columns every run finishes, but explore passes 2 GB (every Pair held at once, the Unit key copied per Pair) and periods' Report passes 5 MB, both v1 fixes; hot spots are quantile regression, Games-Howell's per-pair ppf, the exact odds-ratio interval and prepare's string row loops.

- [The Copilot files for 0.2](issues/43-the-copilot-files-for-0.2.md): four new files (`08` to `11`) with pointers in the old, 00 rewritten for 0.2.0 with P8 to P11 and R10 to R13, 24 new tasks (83 in all), and 07 gaining a warnings step.
- [Probabilistic graphical models](issues/21-probabilistic-graphical-models.md): (0.3) IAMB Markov blankets on the partial-correlation table compared with the drawn graph's, a Bayesian network row fitted node by node, one kind of "what if", and a `GraphicalLassoCV` model with undirected edges only.
- [Outliers and drift](issues/31-outliers-and-drift.md): (0.3) isolation forest by default and the top 1% shown, never deleted; PSI for drift between parts and years; adversarial validation that reads no Target and opens nothing.
- [Understanding a model](issues/32-understanding-a-model.md): (0.3) permutation importance for every model, a "model curve" kind with ICE lines, and learning curves at five Training sizes.
- [Conformal prediction intervals](issues/33-conformal-prediction-intervals.md): (0.3) Validation-error intervals at 90% (CQR when skewed, prediction sets for classes, Mondrian by Grouping column), coverage checked on Confirmation.
- [Decisions from costs](issues/34-decisions-from-costs.md): (0.3) `objective.costs` as a matrix, the yes/no threshold minimizing Validation cost with its interval, a cost-weighted rule for several classes, and a cost curve.
- [Comparing runs: the paired difference](issues/45-comparing-runs-paired.md): (0.3) a paired difference on the same Validation rows and Unit resamples when both runs share the Clean version and Split, else 44's side-by-side and a sentence why not.
- [Capability and Pareto](issues/35-capability-and-pareto.md): (0.4) `capability:<column>:<LSL>:<USL>` in `suite.add`, the share outside spec leading, Pp/Ppk and Cp/Cpk with week-resampled intervals, the percentile method for non-normal data, and a `pareto` Graph kind.
- [Power and detectable effect](issues/36-power-and-detectable-effect.md): (0.4) the detectable difference is the claim's interval half-width times 1.43, an optional `smallest_difference` per Target with a TOST "alike" sentence, and small Segments marked; no fixed minimum for "its 95% interval leaves out 0" in 0.2 (round 7's Q9).
- [Designed experiments](issues/37-designed-experiments.md): (0.4) a fifth Workflow, `experiment`, with no Split, reading A/B, factorial, fractional factorial and block designs, warn-only checks, and a causal clause only for a Factor.
- [Forecasting](issues/38-forecasting.md): (0.4) a `forecast` Workflow with seasonal naive, ETS, ARIMA and STL-ETS, judged forward in time by rolling origin against seasonal naive, with empirical 80% and 95% intervals.
- [Time-to-event](issues/39-time-to-event.md): (0.4) a `time_to_event` Target kind in explore, Kaplan-Meier with log-rank and a `cox` model scored by Harrell's C, with restricted mean time and the hazard ratio.
- [Text columns](issues/40-text-columns.md): (0.4) free text read only through features: counts on, a capped bag of words proposed, TF-IDF reduction when named, top terms by log-odds, small terms never shown.
- [Location columns](issues/41-location-columns.md): (0.4) latitude and longitude types paired in `columns.locations`, haversine and nearest-site features, an offline hexbin, sparse hexagons blanked.
- [The performance work list](issues/09-the-performance-work-list.md): explore under 30 minutes and every other Workflow under 10 at 1,000,000 rows by 40 columns; quantile fits reused, Games-Howell vectorized, exact odds ratio only for small tables, prepare's checks per level, an `.npz` Checkpoint, scaling tests along rows and counts on all four CI jobs; no fixed minimum for "its 95% interval leaves out 0" in 0.2 (round 7's Q9, with 36 in 0.4).
- [Finding interactions](issues/26-finding-interactions.md): (0.3) FAST on a 200,000-row sample in at most 16 bins, weak heredity, tree pairs and 10 RuleFit rules joining, the top 10 made (25 overnight) as products, slopes by level, deviations or combined categories, each tested once on Validation under one Benjamini-Hochberg family and kept into the Run file's `combinations`; a Segment's table shows its misses with and without them.
- [A claim's test and p-value](issues/47-a-claim-s-test-and-p-value.md): (0.3) `Claim` gains one field, `ledger_id`, naming its Test ledger row; every tested claim carries it, interval-only measures and effects' graph check none; the Report writes the p-value last, "p < 0.001" below that, the Holm and Benjamini-Hochberg guide entries are fixed now (v1 build 66) and regain the sentence at build; Source lines name the test, no p-value on a graph.
- [A guided search](issues/25-a-guided-search.md): (0.3) one engine behind `suite.search`; six stages in order (missing values, rote features, interactions, Predictors, class balance, models) each chosen on Validation with a stand-in (the explanatory model, or histogram gradient boosting for trees) and frozen; the Toolbox's own successive halving at 25,000, 75,000 and 200,000 rows; `suite.budget` guides and never blocks (past it, warn and go on, every stage and rung a Checkpoint); "The search's path" in the Report; a top 10 leaderboard (`suite.leaderboard`, 5 to 50) with each family's best, ties and a lone-winner sentence; Confirmation scores the winner, each other family's best in the top 10 and the plain fit, and the rule applies to every model choice (10 amended).
- [The confidence level and one-sided tests](issues/49-the-confidence-level-and-one-sided-tests.md): (0.2) `objective.confidence` from 0.80 to 0.999 (default 0.95) read by `intervals.confidence_of(run_file)`, following every interval, the p-value threshold (1 minus the level), Holm's and Benjamini-Hochberg's levels, the detectable difference and Confirmation's checks, with resamples rising to 5,000 at 99% and 25,000 at 99.9%; a declared hypothesis gains an optional `direction` ("two-sided", "greater", "less"), exploratory tests stay two-sided, and a one-sided result shows a one-sided bound and says plainly if the estimate went the other way; conformal coverage is left alone.
- [A category exposure's effect per level](issues/48-a-category-exposure-s-effect-per-level.md): (0.4) each level compared with the best level by Hsu's MCB, through a new `better` ("higher" or "lower") per Target; each level's spread, raw and adjusted, across rows for a number Target or across a period column the person names (no time default); a shift and spread reading per level, with a best-but-not-steadiest mismatch flagged for investigation; in effects, experiment and explore's Segments.
- [Checking the winning model's lead](issues/50-checking-the-winning-model-s-lead.md): (0.2) for the models the Confirmation part scores, three Data packet graphs per Target (where the winner's lead over the runner-up comes from, by bin with intervals; how often each ranks first across Unit resamples on each part; predicted against actual), and one Report warning when the lead is fragile, the ranking overturned or the predictions flat; build ticket 53.
- [The 0.2 build map](../eda-helper-v0.2-build/map.md): 0.2's build cut into 48 tickets in 17 stages, from the layers and one-way sweeps through the Run summary, performance, the confidence level, the Model library and leaderboard, graphs and notes to the Copilot files and the release check; gaps G1 to G13 wait on the user.
- [The 0.4 build map](../eda-helper-v0.4-build/map.md): 0.4's build cut into 35 tickets in 11 stages, starting after 0.3's release check with explore split by step; gaps G1 to G8 answered 2026-12-08.

## Not yet specified

- **0.3's build map**: every 0.3 decision is now made (25 resolved by round 9, 2026-12-05), so
  its build map can be cut, as 0.2's was.
- **The 0.2 build map's slicing**: which build tickets, and which run in parallel. Graduates
  once the decision tickets resolve.
- **Explore's Segments by Period** (from the whiteboard review, Q5; kept in 0.2 by the user,
  2026-12-05): Segments by each Period column and by Grouping column x Period, in the Segments
  step and the Confirmation's re-forming; the Run plan offers Period sections to explore again
  once they exist. Periods stay optional, so a run with none is unchanged.
- **Joining a dataset on several keys** (the fix wave's decisions, 2026-12-05; 0.3's fog, the user, 2026-12-05, gap G15 of the 0.2 build map): a dataset such
  as staffing, one row per site per day, joined to orders on day and site, where today effects
  joins only on a Unit key.
- **Cox in effects with the drawn graph's adjustment set** (round 6, Q18): after 0.4.
- **Making a design rather than analysing one** (round 6, Q10): after 0.4; the person designs in
  their usual tool and the Toolbox analyses.

## Out of scope


- **Energy-based models, HMMs and general Markov random fields on mixed data**: ruled out in [The
  0.2 themes](issues/01-the-0.2-themes.md) (Q25): no honest likelihood, scores or intervals, or a
  library beyond the five. They join the Model library's "out" rows with those reasons.

- **A person's own models**, a file in the Study with a `fit` and a `predict`: a later version
  (the user, 2026-12-04: "not yet, that'll be a newer version"). The honesty checks and stated
  costs can't vouch for an unknown model.
- **Drawing every viable graph by default**, and **emitting matplotlib code per graph**: ruled
  out in [The 0.2 themes](issues/01-the-0.2-themes.md) (Q10), for size and for one way to draw.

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
using a run's models afterwards, graphical models, augmentation, selection and dimensionality reduction kept where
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
words. Read v1's map Notes, `CLAUDE.md`, `CONTEXT.md` and `docs/agents/standards.md` before any
ticket.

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

## Not yet specified

- **The 0.2 build map's slicing**: which build tickets, and which run in parallel. Graduates
  once the decision tickets resolve.
- **The Copilot files for 0.2**: what Copilot needs to know to write Graph requests, choose
  models and write notes; and whether the Copilot evaluation's tasks grow.
- **Comparing runs**: a graph or table across two runs of one Study (before and after a change),
  if the Run summary and Graph requests make it cheap.

- **Explore's Segments by Period** (from the whiteboard review, Q5; kept in 0.2 by the user,
  2026-12-05): Segments by each Period column and by Grouping column x Period, in the Segments
  step and the Confirmation's re-forming; the Run plan offers Period sections to explore again
  once they exist. Periods stay optional, so a run with none is unchanged.
- **Joining a dataset on several keys** (the fix wave's decisions, 2026-12-05): a dataset such
  as staffing, one row per site per day, joined to orders on day and site, where today effects
  joins only on a Unit key.
- **A category exposure's effect per level** (Q13): one estimate per level in place of a refusal.
- **A claim's test and p-value** (Q29): `Claim` records the test that ran and its p-value, as
  the Holm and Benjamini-Hochberg entries say a claim shows; likely with the Source line work.

## Out of scope


- **Energy-based models, HMMs and general Markov random fields on mixed data**: ruled out in [The
  0.2 themes](issues/01-the-0.2-themes.md) (Q25): no honest likelihood, scores or intervals, or a
  library beyond the five. They join the Model library's "out" rows with those reasons.

- **A person's own models**, a file in the Study with a `fit` and a `predict`: a later version
  (the user, 2026-12-04: "not yet, that'll be a newer version"). The honesty checks and stated
  costs can't vouch for an unknown model.
- **Drawing every viable graph by default**, and **emitting matplotlib code per graph**: ruled
  out in [The 0.2 themes](issues/01-the-0.2-themes.md) (Q10), for size and for one way to draw.

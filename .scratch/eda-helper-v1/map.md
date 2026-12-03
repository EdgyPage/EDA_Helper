# EDA Helper v1: data in, an honest cited Report out, on 2 GB and no network

Label: wayfinder:map

Charted 2026-12-03 from the user's request: "copy the guidelines and structure from the
SQL-Composer project so we don't have to worry about relearning those lessons", then "a module
and workflow environment where I can put data in, and all the rote exploratory data
exploration done and exported to an interactive html file", where "Reusability, reliability,
and, most of all, HONESTY in reports and data visualization is most important."

## Destination

A v1 spec for EDA Helper, ready to build ticket by ticket: its Workflows (prepare, explore,
effects, periods) and the Study that holds them, each Run file with its Workflow notebook and
the Dashboard, the Report and Data packet, the model and test suite and its expansion point,
Segments and the Leads they raise, and the Causal graph. It is written in a repo that already
runs SQL-Composer's rules, adapted to this one.

## Notes

**Execution override.** Tickets 02 to 05 (the rule port) are `task` tickets that *do* the work
in this repo, so the rules guard every prototype written later. Every other ticket decides,
and builds nothing beyond a throwaway prototype.

**Domain.** Tabular business data, pulled from a database as strings: ordinal, categorical,
any numeric type, dates and timestamps. Hundreds of thousands to millions of rows, read from
CSV files or zips of CSVs that the user's own script writes in chunks. The business is
seasonal, with staffing assumptions the data doesn't show. The words are in `CONTEXT.md`: use
them, and add a new one there in the same change.

**The work computer.** Segregated: code arrives by copy and paste only, with no network at all.
It is a managed Linux workspace with about 2 GB of RAM at a time, Python 3.12 to 3.13, and
Jupyter, and the standard data science libraries at versions not known (ticket 01): the
Toolbox may import numpy, pandas, scipy, statsmodels and scikit-learn, supports a stated
minimum of each and the newest, and treats pyarrow and matplotlib as optional.

**Standing preferences (the user, charting).**
- Memory efficiency is the first design principle, and the user never configures it: the
  Toolbox picks chunk sizes, dtypes and samples itself, and the Report says what it did. Weigh
  each new import against the memory it costs.
- Honesty, then control. The Toolbox makes Proposals with their evidence, and nothing changes
  the data until the user's Decision accepts it. Preparation loops on Raw data until the user
  exports a Clean dataset, and Analysis loops the same way. A "take every Proposal" shortcut
  covers a first pass.
- **Workflows, each with an end goal, and Objectives** (the user, 2026-12-03: "I don't just
  want a mess of code that does something, I will usually have objectives"). SQL-Composer's
  Workflow model: an ordered list of steps from start materials to one end goal, defined in
  one place, drawn on a generated overview. Four Workflows: **prepare** (Raw data → Clean
  dataset), **explore** (a Clean dataset and its Targets → what relates to each Target),
  **effects** (a Causal graph → each Node's effect on the final Target), **periods** (a dated
  Clean dataset → tested Periods, usable as a Predictor). Each run answers an Objective. A
  **Study** is the folder for one business problem: its Clean datasets, Causal graph,
  Objectives, and every run's Report and Data packet (ticket 23).
- **One Run file per run, two ways to edit it** (the user, Q27). A notebook per Workflow
  edits and runs it directly; an offline HTML control dashboard reads it and exports an edit
  the notebook reads and runs. Both are kept for now: the dashboard exists so a run isn't a
  seventy-parameter notebook to keep alive. Never editing hundreds of lines of code.
- **Generalize: every input is a list**, even of one (the user, Q28). One Target, one Node,
  one dataset is the list-of-one case of the general shape, so explore's Report may show a
  one-Node graph; the design docs are written for the general case.
- **Every final Predictor's lineage is kept and cited** (the user, 2026-12-03: "track the
  transforms of a predictor and cite why it was used"). Each step that made a Predictor from
  its Raw data columns (cast, cleaning, transform, combination, pruning) is recorded with its
  reason, the Artifact that is its evidence, and the Decision that accepted it. "Left as it
  was" is recorded too, so when one subset of the Predictors is transformed and another
  isn't, the Report says which, and why each (tickets 13, 14, 16).
- **Found, not imposed** (the user, Q33–Q36). Periods and splits come out of the data: by
  default a dataset is one Period, and where a method needs a split, prepare says so and the
  user picks the partitions from a column. Calendar effects the data can't explain are named
  in the Report, not engineered. Missing values arrive mostly as NULL or empty quotes, and
  the unpredictable first cleaning is done by one-off per-Study cleaning scripts, recorded in
  the Lineage. A Study's data splits are subfolders that later Workflows process as batches.
  The work computer runs Chrome; Reports stay a modest size. License: MIT No Attribution.
- Lean code with an expandable suite. Not every model under the sun, but adding a model, test
  or transform is one small, obvious change. Strong seams: inputs, processing, outputs.
- At least one Target per run, often a loop of Targets over Predictor lists. Another Target is
  a Predictor only when named.
- Explanation and prediction are both wanted and kept apart: inference that is honest about
  selection, and held-out scores. A model is never praised on the data it was chosen on.
- The Report computes nothing it doesn't need to for interactivity (no refitting in the
  browser). The Data packet travels with it, holding every Artifact and the data behind every
  graph. The Report names the Raw data or Clean dataset it read and the Decisions behind it.
- Citations are links to Artifacts. The Statistics guide, shipped on main, explains each
  method for a Six Sigma Green Belt reader, explaining more the further an idea lies past that.
  Each Report section links to its guide entry.
- Every model buildable without business context is welcome. No designed experiments, no spec
  limits. Periods (for example, a three-week span against a five-week one) are wanted for a
  data-driven story about operations and staffing.
- **The Causal graph** (the user, 2026-12-03, after charting) is drawn in the offline HTML
  dashboard and saved in the Run file; effects' Report opens on it with each Node's
  findings. The HTML reads findings the Toolbox exported and calculates as little as it can.
  Preparation (cleaning) stays in code. The base case is one Node, one Target, one dataset;
  the hard case is a Target tracked across datasets and Nodes, to measure each Node's impact
  on a final outcome (tickets 21 and 22).
- **Distributions shown whole** (the user, Q25): explore shows variances, box plots and
  distribution fits before and after each transform. **No washing out by the mean**: skewed
  data is summarized by medians and quantiles, and model performance by the spread of its
  errors, never one averaged score alone.
- **Where the models fail is a finding, not a bug** (the user, Q25): "a model that doesn't
  perform doesn't mean the model is necessarily broken, it almost certainly means I'm not
  measuring the right things". Explore groups Units into segments (naive category × time
  groupings with each one's size; supervised splits; unsupervised clusters fitted to the
  Predictors' distributions), fits the best model per segment, and reports the gaps between
  segments honestly. A segment where every model does worse, such as a problem location hit
  by market conditions the data doesn't hold, is highlighted as a lead for qualitative
  research. Periods and effects take segments as input too (tickets 24 and 25). Over time
  the user grows the Predictors to shrink those gaps.

**Rules ported from SQL-Composer (decided while charting).** Port: the drift review and push
gate, the code review (Standards and Spec axes on Sonnet), the copilot-proxy simulation, the
instruction rules for docs, the coding standards, an offline main branch, `dev` → `main` by an
export script only (with a hook that refuses edits on `main`), no committed personal paths, the
glossary and ADRs, the local markdown tracker, `CHANGES.md` with one version file, CI, the
code audit and the beginner reader (its persona becomes a Green Belt reader who knows Python).
Deferred: the usability loop, the token and cost record, Upgrade steps. SQL-Composer's files
are written around `sqlglot_composer`, so each is adapted, not copied. Call main "main": "clean"
belongs to the Clean dataset. main ships the Toolbox (`eda_helper/`), the Statistics guide, the
Copilot files, a README, `CHANGES.md`, a license and `requirements.txt`. SQL-Composer lives at
`../SQL-Composer`, beside this repo.

**Skills.** Grilling tickets call `grilling` and `domain-modeling`. Ticket 16 also calls
`codebase-design`. Report-look tickets call `dataviz`. Code is written with `tdd`.

**No real data in git.** Examples and tests use synthetic data the repo generates.

## Decisions so far

<!-- the index: one line per closed ticket, enough to judge relevance, then zoom the link for the detail the ticket holds -->

- [Transforms, collinearity, and pruning Predictors honestly](issues/10-transforms-collinearity-pruning.md): Target-blind pruning (VIF) keeps inference honest, any Target-aware selection needs a held-out split, no stepwise; Box–Cox λ rounded to a standard value inside its CI; skew and Q–Q, not normality p-values, at scale.
- [Finding Periods in seasonal business data](issues/12-finding-periods.md): Exact DP segmentation of a week-by-week distance matrix (~30 lines numpy, minimum Period length); number of Periods by elbow plus held-out-season replication, not BIC; tested on a held-out year and by block permutation that re-runs the search.
- [The catalogue of classic models buildable without business context](issues/09-the-model-catalogue.md): statsmodels explains (CIs, p-values), scikit-learn predicts (held-out scores); per Target type a baseline, one explanatory GLM-family model, and HistGradientBoosting; kernel SVM, raw-row hierarchical clustering and uncapped forests don't fit 2 GB at a million rows.
- [Standards for honest statistical reporting and graphs](issues/08-honest-reporting.md): 47 sourced mechanical rules: a test ledger of every test and data decision, estimate + effect size + CI + exact p + df + n for each test, Holm/BH not Bonferroni, inference only on data not used to select, TRIPOD+AI held-out performance, zero baselines and disclosed binning, Okabe–Ito palettes.
- [Interactive HTML that works offline and stays small](issues/11-offline-interactive-html.md): Own SVG plus a few KB of plain JS, as SQL-Composer's html_page.py does: no dependency, ~1.2–3.4 MB for 200 graphs; plotly inlined is 4.8 MB of library and weak on accessibility; millions of rows become fixed-edge histograms, hexbins as one path per colour, quantile bands and ~2,000 sampled points labelled n of N; a file:// page can't fetch the Data packet, so each graph's data is embedded.
- [Which Six Sigma statistical tests, and when each applies](issues/06-six-sigma-tests.md): A Target-type by Predictor-type grid, with variances, pairing, outliers and normality choosing within a cell; nearly every test is in SciPy or statsmodels, but control charts, multi-vari, Ryan–Joiner and most effect sizes must be written; ASQ's BoK names no nonparametric or normality test, those come from NIST and Minitab practice.
- [Reading and fitting millions of rows in 2 GB](issues/07-memory-bounded-reading-and-fitting.md): Stream each zip member as strings in chunks (25–83 MiB peak), infer types in the Toolbox's own string pass, convert into one .npy memmap per column with merged one-pass statistics; exact work column by column, streamed OLS/GLM with a k×k state, seeded disclosed samples only where nothing streams; float64 for money; BLAS threads set to 1 before numpy imports.
- [Estimating each Node's effect on a final Target](issues/22-node-effects-on-a-final-target.md): One total-effect model per Node with its adjustment set read from the graph (backdoor, O-set, ~70 lines of pure Python), never one regression read as every effect; no direct/indirect split in v1; Units that never reach the end handled by cohort, an end-reached outcome, weighting or bounds; keyless upstream Nodes joined by time with SEs clustered on the bucket; every effect worded "if the drawn graph is right" with an E-value or robustness value.
- [What the work computer has installed](issues/01-what-the-work-computer-has.md): assumed the standard stack (numpy, pandas, scipy, statsmodels, scikit-learn; pyarrow and matplotlib optional); versions unknown, so a stated floor plus the newest, both in CI.
- [Finding segments where models fail, honestly](issues/24-finding-segments-where-models-fail.md): Time-ordered three-way split (fit, find segments, confirm); per-segment median and 90th-percentile errors and bias, never mean-ranked; naive and tree-on-errors segments, clusters only as description; BH across segments with Unit-resampled intervals; a Lead only when every model shares the gap, no column predicts the residual, it persists, and data checks are clean.
- [Port the standing docs and the reviewers](issues/02-port-standing-docs-and-reviewers.md): CLAUDE.md, standards, instruction rules, four agents, protect_main and the drift gate ported and running; tools, ruff, tests and CI wait for tickets 03 to 05.

## Not yet specified

- **The Copilot files and their simulation.** What Copilot needs to drive a Run file, and the
  copilot-proxy eval ported to measure it. This waits on the Run file's shape (tickets 14, 16).
- **The Statistics guide.** Its format, how entries link with the Report both ways, and the
  test that every method the code can run has an entry.
- **Many Targets at once.** Multiple-comparison control across Targets × Predictors × tests,
  and how a looped run's Reports relate (one Report, or one per Target with an index).
- **Dates as Predictors.** Calendar parts, elapsed time, and the link to Periods.
- **Forecasting models.** Whether seasonal forecasting earns a place once Periods are designed.
- **Run time on millions of rows.** A budget, and what the Report says when a step samples.
- **The README on main**, as a tutorial over a synthetic example from Raw data to Report.
- **Closing the gaps over time.** How a Study tracks, run after run, which leads for
  qualitative research turned into new Predictors and whether the gaps between segments
  shrank.

## Out of scope

- Deep learning: more compute than the work computer has (charting, Q18).
- Designed experiments, and capability analysis or anything else needing spec limits: the
  user has neither (Q18, Q21).
- Survival analysis: needs an event and a censoring definition (Q21).
- Recomputing in the browser: the Report shows numbers Python computed (Q16).

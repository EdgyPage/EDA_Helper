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
It is a managed Linux workspace that works in about 1 GB of RAM, 2 GB at peak (Q80), Python 3.12 to 3.13, and
Jupyter, and the standard data science libraries at versions not known (ticket 01): the
Toolbox may import numpy, pandas, scipy, statsmodels and scikit-learn, supports a stated
minimum of each and the newest, and treats pyarrow and matplotlib as optional.

**Standing preferences (the user, charting).**
- Memory efficiency is the first design principle, and the user never configures it: the
  Toolbox picks chunk sizes, dtypes and samples itself, and the Report says what it did. Weigh
  each new import against the memory it costs. Plan for about 1 GB in use, 2 GB at peak (Q80).
- **Checkpoints** (the user, round 3): a long run, or a Workflow left half done, never loses
  its work: each step saves what it made, and a run interrupted or picked up later resumes at
  the first step without a saved checkpoint (ticket 14).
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
- [The Workflows, their Objectives, and the Study](issues/23-workflows-objectives-and-the-study.md): four Workflows' step lists with their Decisions; prepare proposes Target-blind transforms; an Objective lives in its Run file; every Study item carries its version in its name and is never rewritten; results a later run reads become their own versioned set.
- [The honesty standard every Report keeps](issues/13-the-honesty-standard.md): a three-part split before any analysis, never plain random (by time, grouped by Unit, stratified by Segment); what each claim carries and every Report shows; a test ledger; a banned-wording list a test reads; failed assumptions shown, never hidden.
- [Types inferred from strings](issues/15-types-from-strings.md): nine types plus a constant flag; a type proposed at 99% parsing with every failure listed; per-column missing markers; ordinal order from the values or the user, never alphabetical; identifiers become Unit keys.
- [The HTML control dashboard and the Causal graph editor](issues/19-the-causal-graph-helper.md): the Run file is JSON; the Dashboard downloads an edit the notebook applies with a hash check; it edits everything but code, answers to Proposals included; one page for every Workflow.
- [Periods for the staffing story](issues/20-periods.md): weekly grain; found Target-blind from the Predictors; recurring Periods only with two years that repeat and hold out; a Period becomes a Derived set column; Report opens on a timeline strip.
- [A Target tracked across Nodes](issues/21-a-target-tracked-across-nodes.md): an effects run takes a list of explicitly versioned graphs, compared side by side, never composed; events become count, happened, last value and duration Proposals; only what precedes the outcome counts; keyless Nodes join by day; "reached the end" becomes a second Target.
- [Segments, and the leads they raise for qualitative research](issues/25-segments-and-leads.md): naive, tree-on-errors and descriptive clusters; models ranked on the Validation part, by median and 90th-percentile error; gaps drawn as dots with Unit-resampled intervals; a fixed Lead wording; only named Segments reach periods and effects.
- [Port the guards](issues/03-port-the-guards.md): local-paths and offline readers in `tools/`, their commit and edit hooks, the test-run network trap, the code audit, pytest and ruff in `pyproject.toml`, `.venv` on 3.13; the Toolbox reaches nothing; nine local `ALLOWED` sites approved by the user.
- [Pin requirements to the work computer, the import registry, and CI](issues/04-requirements-registry-and-ci.md): floors are the oldest minor of each library with 3.12 and 3.13 wheels (numpy 2.1, pandas 2.2, scipy 1.14, statsmodels 0.14, scikit-learn 1.5), so scipy's Welch ANOVA, Games–Howell and Anderson–Darling p-values are the Toolbox's to write; `requirements-newest.txt` pins the newest; CI runs both on 3.12 and 3.13; the registry lists files and imports, optional libraries only inside a `try`.
- [Informative, Segment-aware splits](issues/26-informative-segment-aware-splits.md): How the parts are cut sets what the held-out score means; default auto: forward by whole years with 3+ years, whole weeks held out within each month otherwise, Units shuffled within Segments with no date; never reads the Target; floors of 100 rows and 5 Units per Segment plus weights; representative-subset methods too slow and no more honest.
- [The v1 suite of tests, transforms and models](issues/17-the-v1-suite.md): four model tiers (always, proposed, named, out) within 1 GB; the test grid on every pair ranked by effect size; distribution fits judged by Q–Q, AIC and Anderson–Darling size; models compared on the Validation part, confirmed once; VIF pruning; user-named combinations; control charts with no defect wording; the suite only adds.
- [Inferring graph structure from the data](issues/27-inferring-graph-structure-from-data.md): A tiered PC-stable skeleton search over one cross-product table fits 1 GB (30 columns: 14 s, peak under 750 MiB); effect-size thresholds with binned adjustment, not p-values; found edges mean 'may affect, or a shared hidden cause'; search on Training, re-check on Validation; every drawn graph checked against its implied independences; ~380 lines, no new import.
- [The loop: Proposals, Decisions and the Run file](issues/14-the-preparation-loop.md): with two years at most, the Split holds out whole weeks within each month (forward by years only with three); weeks never cut; floors, weights and a pre-written redraw rule; Proposals with stable ids and Decisions that go stale; every step checkpointed by an input fingerprint so runs resume; the Clean dataset exported as one .npy per column with its Lineage.
- [The seams: inputs, steps, outputs, and adding to the suite](issues/16-the-seams.md): nine public names a notebook calls; steps are plain functions that return Proposals, Artifacts and Lineage while one runner writes everything; the suite is plain tables (ADR 0001); a new column without a change record is refused; one Report per run, a section per Target.
- [What the Report and Data packet look like](issues/18-report-and-data-packet.md): the Article: one long page by topic with a contents rail, claims first with badges, n and Citation chips that preview their Artifact on hover and open its packet file on click; Lineage and method details collapsed.
- [The Copilot files and their simulation](issues/28-the-copilot-files.md): eight files from a start-here index; Copilot gets columns and the Types form, not data; it writes only Run file edits, Cleaning scripts and public-name cells, and never a number of its own; a lean copilot-proxy eval (arms C, R, A0) required before an export that changes what it teaches.
- [The Statistics guide](issues/29-the-statistics-guide.md): each Report carries the entries it uses in a Methods appendix; one offline HTML guide from Markdown sources; a seven-part entry with a level badge; Methods and Ideas, held by a test; no entry ships with an unchecked source.
- [Clearing the last fog](issues/30-clearing-the-last-fog.md): dates give day of week and days since the first date; no run-time budget, each step's time and memory reported; the README is a tutorial over `eh.example_study()`; forecasting and tracking gaps over runs ruled out of v1.
- [A Run plan before the suite](issues/31-a-run-plan-before-the-suite.md): the Dashboard reads a CSV snippet's header and 20 rows, infers no types; the Run plan is the Report's contents by Target, Grouping column and Period, shape only before prepare and with counts after; the Toolbox checks each column's role (refuse an identifier, the Target, a non-date Period column; warn on numbers as categories, over 50 levels, groups below the floors); the suite waits on its Decision and `accept_all` never takes a Refuse.
- [The export to main](issues/05-the-export-to-main.md): `tools/export_main.py` builds main's tree from the commit `dev` points at, never checking `main` out; ships only the allowlist with version.txt stamped (first version 0.1.0, the user's); refuses on the registry, local paths, the offline policy, the code audit, a fresh-Python import or an open drift item; commits locally, never pushes; `--preview` builds the checkout; the first real export waits for CI.

## Not yet specified

Nothing: every patch was decided or ruled out of scope (ticket 30).

## Out of scope

- Graph search beyond the tiered PC-stable search: FCI, which allows for hidden causes, GES,
  LiNGAM and the rest, past v1 (research 27, Q110).
- Deep learning: more compute than the work computer has (charting, Q18).
- Designed experiments, and capability analysis or anything else needing spec limits: the
  user has neither (Q18, Q21).
- Survival analysis: needs an event and a censoring definition (Q21).
- Recomputing in the browser: the Report shows numbers Python computed (Q16).
- Forecasting models: two years of history give too few cycles for an honest seasonal
  forecast (ticket 30, Q122).
- Tracking, run after run, whether Leads became Predictors and the gaps between Segments
  shrank: a v2 question (ticket 30, Q125).

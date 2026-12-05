# Round 3: tests for the standards, units of work, model settings, Graph requests, using a run's models, the default search, the Dashboard to take away

Questions for tickets 04, 07, 11, 15, 20, 23 and 42. Each has a recommendation. Answer
"all else as you said" to take every recommendation you don't name.

## 04 - The tests that hold the standards

Facts: `tests/repo/test_standard.py` holds the tree rules and ruff. `page.problems_in_page`
(`page.py:487`) already checks every built page for `style=`, stray colours and unknown tokens.
No colour is written outside `page.COLOURS` and no `style=` is written anywhere (research 02).
`tools/toolbox_registry.py` only lists libraries: it has no layer rule and no cycle test. 8
imports point up a layer, and one cycle is closed by four `from . import study` lines. The row
forms in the code today: `iterrows` 4 times (`charts_findings.py:249`, `302`;
`steps_effects.py:1266`; `steps_periods.py:693`), `itertuples` 5, and one
`Series.map(str.isspace)` on every Raw value (`read.py:299`). `charts_distributions.Chart`
(`:142`) has no field for units, a legend or a Source line, and `svg_start` (`:1093`) writes
only a `<title>`.

❓ **Q1 - Colours and `style=`: what the test reads:**
- (a) keep checking built pages only;
- (b) also read the Python and JavaScript source, refusing any hex value, `rgb()`/`hsl()` or
  colour name outside `page.COLOURS`.

➡️ (b), and keep (a). A source test reads `eda_helper/*.py` and `tools/build_guide.py` and
refuses a colour or `style=` anywhere but the `COLOURS` table. The one allowed `element.style`
write stays a position in px (`page.py:191-192`); the test allows `.style.left` and `.style.top`
only. `tools/claude_usage.py` is dev-only and never ships, so the test leaves it out by name.

❓ **Q2 - Layers and the cycle:** should research 02's seven role layers become the registry's
rule, and how are the 8 upward imports and the cycle fixed?

➡️ Yes. Add a `LAYERS` table to `tools/toolbox_registry.py`: L0 foundation, L1 storage and
reading, L2 statistics, L3 pages and graphs, L4 steps, L5 Workflow Reports, L6 running and the
Study. A module may import its own layer or any lower one, never a higher one. A second test
refuses any import cycle. Fixes:
- move `number_text`, `MINUS` and `tokens_css` from `page` down into a new L0 `text` module,
  which `page` re-exports;
- move `artifact_of` and `CHECK_METHOD` out of `run_plan` into `artifacts`;
- move the Study's folder names and `next_version_name` into ticket 03's `paths.py` (L1), which
  closes the cycle.

No list of known breaks.

❓ **Q3 - The row-loop test:** which forms does the test refuse, and which stay with the
reviewer?

➡️ The test refuses these everywhere in the Toolbox: `.iterrows()`, `apply(axis=1)`,
`applymap`/`DataFrame.map`, `np.vectorize`, `np.frompyfunc`, `Series.map(callable)`, and a
comprehension directly over a Series or a column. `.itertuples()` is allowed only in `page.py`
and the two chart modules, which step over summary tables. Fix the four `iterrows` and
`read.py:299`. These stay with the reviewer, written in `standards.md` as the reviewer's:
`.str` on every value (`column_types.py`), a loop over distinct values that could be rows, and
`.tolist()` feeding a loop.

❓ **Q4 - Graph completeness: how the test tells:**
- (a) parse each SVG for its title, axis titles, legend and `<desc>`;
- (b) give `Chart` fields for each of them (`title`, `x_title`, `y_title`, `units`, `series`,
  `source_line`), and have the test check the fields and that the SVG carries them.

➡️ (b). `Chart` becomes `@dataclass(frozen=True)`, with fields a chart can't be built without.
`report.add_figure` refuses a Chart whose `source_line` is empty, or which has two or more
series and no legend. The test then builds every chart kind of the Graph menu and every fixed
graph of the four Workflows' Reports, and checks that each SVG has a `<title>`, both axis
titles, a `<desc>` equal to the Source line, and a legend at two or more series.

## 07 - Units of work and the time estimate

Facts: the runner times each piece (one per Target, or one per Batch folder) with
`perf_counter` and `tracemalloc` (`run.py:312-354`). It keeps seconds and peak MiB in
`run-record.json`. It keeps no clock times, no units and no estimate. Research 06 gives every
method's big O in the run's own sizes (n_tr, q, m, B, M, S and so on).

❓ **Q5 - What one unit is:**
- (a) the stated big O's terms with the run's sizes filled in, summed over the methods a piece
  runs (OLS: 600,000 × 41² ≈ 1.0 × 10⁹ units);
- (b) a fixed "row pass" count;
- (c) seconds alone, with no units.

➡️ (a). One unit is one counted operation of the stated cost's leading terms, with the
constants dropped. The Run summary shows each piece's units in millions or billions, next to
its seconds. The units come from a cost function written beside each method in the Model
library and in the tests' tables, so the cost a page states and the cost the estimate uses
can't drift apart.

❓ **Q6 - Seconds per unit: kept per what, and where:**
- (a) per method;
- (b) per step;
- (c) one figure for the whole Study.

➡️ (b), per step name (`models`, `predictors_against_targets`, and so on). A step runs the same
mix of methods from run to run, and timing each method inside a step would add a timer to every
call. Nothing new is stored: the Run plan reads `table:run-summary` from the Study's last 3
finished runs of the same Workflow and takes the median seconds per unit for each step. A step
with no earlier run uses the median over all its Workflow's steps.

❓ **Q7 - A first run, and when to say "can't estimate":**

➡️ With no finished run of the Workflow in the Study, the Run plan shows each step's share of
the units ("models: 61% of the work") and no minutes. Otherwise it shows a range, "about 25
minutes (15 to 40)", from the lowest and highest seconds per unit in those runs. If the high
end is more than 3 times the low end, it says "can't estimate yet" and shows the shares. After
each run, the Run summary shows the estimate beside the measured time, so you can see how good
the estimate was.

## 11 - Model settings

Facts: today every setting is a constant in `suite_models.py`: `TREE_DEPTH = 3`,
`FOREST_TREES = 100`, `FOREST_LEAVES = 1000`, `FOREST_ROWS_PER_TREE = 20_000`,
`KNN_NEIGHBOURS = 25`, `KNN_ROWS = 20_000`, `ELASTIC_NET_ROWS = 50_000`,
`ELASTIC_NET_FOLDS = 5`, `SVM_FOLDS = 3` and `MOST_ITERATIONS = 500`. Gradient boosting uses the
library's defaults (100 iterations, 31 leaves). The sample cap is 200,000
(`streamed_fits.SAMPLE_ROWS`). The Run file's `suite` holds only `add` and `notes`
(`run_file.py:190`). explore's distributions and tests steps also read the whole `suite`
section (`workflows.py:128`, `131`), so any new key under `suite` today would rerun them.

❓ **Q8 - The vetted settings:** which ones each model offers, with its default and allowed
range.

➡️ These, and no others; models not listed have none:
- **gradient boosting:** `iterations` 100 (20 to 1,000), `leaves` 31 (8 to 127),
  `learning_rate` 0.1 (0.01 to 0.3), `min_leaf_rows` 20 (5 to 1,000). The cost is linear in
  iterations × leaves.
- **random forest:** `trees` 100 (10 to 500), `leaves` 1,000 (100 to 5,000), `rows_per_tree`
  20,000 (5,000 to 100,000). Memory grows as trees × leaves.
- **shallow tree:** `depth` 3 (2 to 5); past 5 it can't be read as rules.
- **kNN:** `neighbours` 25 (5 to 200), `rows` 20,000 (5,000 to 100,000). Prediction costs rows
  predicted × rows kept.
- **elastic net:** `l1_ratio` 0.5 (0.05 to 1), `rows` 50,000 (10,000 to 200,000), at 112 MB at
  200,000.
- **linear SVM:** `C` 1.0 (0.01 to 100).
- **every sampled model:** `sample_rows` 200,000 (50,000 to 500,000).

OLS, the GLMs, quantile regression and the baseline have no settings: their iteration caps are
guards, not choices. Each setting's guide entry says what it trades.

❓ **Q9 - The Run file form and its refusals:**

➡️ `suite.settings: {"gradient_boosting": {"iterations": 300}}`. The settings go under `suite`
next to `only`. The checker refuses each of these, naming the allowed values or range: an
unknown model, an unknown setting, a value of the wrong type, or a value outside its range. A
setting for a model this run doesn't fit gets a warning, not a refusal. The fingerprint reads
`suite.only` and `suite.settings` only for the models step, so a change reruns from the models
step on (as ticket 10 decided for `only`). The distributions and tests steps read only
`suite.add`.

❓ **Q10 - The memory limit:** what happens when settings would pass about 1 GB working?

➡️ The Run plan works out each fit's memory from research 06's formulas with the settings
filled in (forest nodes = trees × leaves; kNN = rows kept × terms plus the 64 MB of distances;
the sampled design = `sample_rows` × terms × 8 bytes). Over 1 GB, the Run plan refuses and names
the setting to lower. Over 600 MB, it warns. The run never lowers a setting quietly.

❓ **Q11 - How the Report states a changed setting:**

➡️ The models section opens with one line per changed setting: "Gradient boosting: 300
iterations (default 100), set in the Run file." The model's name in each table carries a mark
that links to that line. The Model card lists every setting, changed or not, with its default
beside it.

## 15 - Graph requests

Facts: the Report reads only `objective`, `inputs` and `decisions` (`workflows.py:152`).
Every `go()` writes the Report again, even when every step is kept from its Checkpoint
(`run.py`, "At the end"). So a new section that no step reads rebuilds only the Report. The
Graph menu, the 8-level group and the Source line are settled (13, 14).

❓ **Q12 - The `graphs` section's shape:**

➡️ A list of objects, one per graph:
`{"kind": "box", "y": "delivery_days", "x": "site", "group": null, "parts": ["training", "validation"]}`.
- A graph drawn from a Data packet table names it with `"table": "table:model-scores"` in place
  of the columns.
- `parts` may be Training and Validation (the default), or either one alone. Confirmation is
  refused.
- Columns come from the Clean dataset and Derived sets at the versions the run read.
- At most 50 requests a run. Past 50, the run refuses, so the Report stays readable.

❓ **Q13 - A request's Artifact id:**

➡️ Made from what the request asks for, never its place in the list:
`graph:<kind>-<y>-by-<x>[-by-<group>]` through `artifacts.artifact_id_of`, with `-training` or
`-validation` added when only one part is drawn. Moving a request in the list keeps its id and
its Analyst note. Two requests with the same id are refused as a duplicate.

❓ **Q14 - Rebuilding the Report:**
- (a) `go()` draws the requests, with no new call;
- (b) a new call, such as `run.rebuild_report()`.

➡️ (a). `go()` already skips every step whose Checkpoint matches, then writes the Report. The
Report function draws each request from the Clean dataset's columns, reading only the columns
the requests name, through `clean_dataset.open_clean_dataset`, and Data packet tables. It
prints "Report rebuilt; no step ran." Ticket 18 then needs no new name for this.

❓ **Q15 - The 5 MB fallback:**

➡️ The fixed graphs are always drawn into the Report. Requested graphs are drawn into it in the
order you wrote them until the page would pass 5 MB. Each graph after that shows its title, its
Source line and a link to its SVG in the Data packet, plus one line at the section's top: "8 of
20 graphs are shown as links, to keep this page under 5 MB."

## 20 - Using a run's models afterwards

Facts: `FittedModel.estimator` (`suite_models.py:251`) holds each fitted model only in memory.
Checkpoints are JSON (`checkpoints.py:206`), so nothing saves a model today. `pickle` is on
the offline policy's list of modules that load code (`tools/offline_policy.py:111`), so the
policy refuses it until an entry is added with your OK. There are eleven public names today
(`__init__.py`).

❓ **Q16 - Load or refit: one call:**

➡️ One Run method, `run.model(target, model, predictors="full")` (ticket 18 confirms the name).
It loads the run's pickle when its hash matches and the library versions load it. If the
versions don't load it, it refits exactly from the run's Run file, Clean dataset version and
seed, and prints which it did. Either way it returns one object with `.predict(path)` and
`.card`. There is no second call to refit.

❓ **Q17 - Where the pickle lives, its hash, and the policy entry:**

➡️
- **Where:** `<run>/models/<target>/<model>-<predictors>.pkl`, outside the Data packet. A kNN
  or baseline model holds Training values, so no pickle travels with a Report.
- **Its hash:** each file's SHA-256 is kept in `<run>/models/models.json` and on its Model card.
- **Loading:** one function loads only a file inside the Study's own runs whose hash matches.
- **The two refusals:** a changed file (wrong hash) is refused, saying the file changed since
  the run, and is never refit silently. A file the installed library can't read falls back to
  the refit.
- **The policy entry:** add the `offline_policy` entry for that one function, with this reason.
  Do you give your OK?

❓ **Q18 - Reading new rows and the prediction table:**

➡️ `predict(path)` reads a Raw data file or folder through `read.raw_chunks` and the Study's
Cleaning scripts. It replays the types, transforms (with their fitted λ) and pooled levels,
chunk by chunk, and writes `<run>/predictions/<model>-<date>.csv` as it goes, never holding the
whole file. Its columns:
- the row number, and the Unit key where there is one;
- the prediction, or each class's chance;
- `interval_low` and `interval_high` where the model gives an interval;
- `uncertain_because`: "level 'X' of site not seen in Training", "price 9,400 above the
  Training range", "order_date missing". The column is empty when nothing applies.

It returns the file's path and prints a count of rows by reason.

❓ **Q19 - The Model card's form:**

➡️ Each model gets a Model card Artifact, `model-card:<target>-<model>-<predictors>`, in two
forms:
- **in the Report:** a section showing the card's contents in plain words;
- **in the Data packet:** a JSON copy.

The card holds:
- the Predictors in order, each linked to its Lineage, with every transform's λ and every
  pooled level;
- for the closed-form models (OLS, Logit, Poisson, quantile regression, Gamma, negative
  binomial, log-OLS): the formula written out ("delivery_days = 2.31 + 0.42 × distance_km +
  ..."), the link function, and every coefficient with its interval, so it can be rebuilt by
  hand;
- for the shallow tree: its rules;
- for every other model: its settings (with defaults), seed, sample, library versions and
  permutation importances on a stated Validation sample of 20,000 rows.

A narrowed run's card says "chosen by `suite.only`". The JSON copy holds no data rows.

## 23 - Augmentation and selection as standard practice (0.3; blocks 28)

Facts: research 22 recommends class weights with a prior shift, and a sample that keeps every
rare-class row; SMOTE only when named; synthetic rows out. Research 24 recommends cluster means
at a VIF over 10, PCA or FAMD at 90% of variance for the weak learners, PLS or LDA projections,
and target encoding above about 10 levels. Ticket 27 set target encoding above 50 levels in the
rote catalog, so the two thresholds disagree. Ticket 28 waits on how a variant is kept.

❓ **Q20 - The default variants, and the one target-encoding threshold:**

➡️ By default, each kept only if it beats the plain fit on Validation:
- **class Targets whose smallest class is under 20%:** balanced class weights, then a prior
  shift. Where the 200,000-row cap binds, a sample that keeps every rare-class row.
- **Predictor lists:** full, pruned and elastic net's (the Markov blanket joins with ticket 21).
- **reduction:**
  - cluster means at a VIF over 10, for every model;
  - PCA or FAMD at 90% of variance for kNN, naive Bayes, the linear SVM, LDA and QDA;
  - the same for the GLMs only at a VIF over 10 or past 100 terms;
  - PLS for a number Target, or LDA's projection for three classes or more.
- **target encoding:** one threshold, 50 levels as ticket 27 set it, for every model. In the
  search, kNN, naive Bayes and the linear SVM also try it from 10 levels.
- **missing values (ticket 28):** each fill choice is a variant under the same rules and cap.
- **rows:** no row selection by default. Leaving out outliers or years runs only when named.

❓ **Q21 - The cap and the Run file form:**

➡️ `suite.search` is `"default"` (at most 12 variants per model per Target), `"off"` (the plain
fit only), or `"overnight"` (every technique, the named and out-by-default ones included, with
no cap). `suite.pin: {"logit": {"weights": "balanced", "predictors": "pruned", "reduction":
"none"}}` fixes a model's variant and skips its search. The Run plan shows the number of
variants and the extra time (from 07) before anything runs. The Report names how many variants
were tried, with v1's winner's curse sentence.

❓ **Q22 - Calibration, confirmation, and fitting with weights:**

➡️
- **calibration:**
  - after class weights, the closed-form prior shift on the logit scale;
  - after any other resampling, a sigmoid (Platt) fitted on the Training part's out-of-fold
    predictions, never on Validation;
  - checked on Validation, with the calibration chart showing both curves.
- **confirmation:** the chosen variant is confirmed once on the Confirmation part, beside the
  plain fit. Coefficients the Report reads come from the plain fit.
- **real rows only:** every n, test and interval counts real rows only.
- **fitting with weights (from the fog):** fitting with the Split's stratum weights runs only
  when named, as `suite.fit_weights: "stratum"`. The scores are already weighted (01, Q22).
- **the Model card:** records the weights, the Predictor list, the components' loadings and any
  rows left out.

## 42 - The Dashboard to take away

Facts: the work computer's browser can't run scripts in place (the user, 2026-12-05), but
Reports read with scripts off, so only the Dashboard needs a packet. v1's Dashboard opens
`run.json`, `columns.json`, a CSV snippet, Data packet tables and Causal graphs, each with its
own file picker. It saves `run.edit.json` and `causal-graph-<n>.json` as downloads.
`run.apply_edit(path)` already refuses an edit made from a Run file whose hash has since changed.

❓ **Q23 - The packet's form, and when it is written:**

➡️ One self-contained HTML file, `dashboard-<run>.html`, with the run's inputs embedded as JSON.
There is nothing to unpack and nothing to pick, and the pickers stay for anything not embedded.
`go()` writes it into the run folder each time it stops at a Decision or finishes, replacing
the last one, so no new public name is needed. You carry it to a computer whose browser runs
scripts, edit there, and bring back the one file it saves.

❓ **Q24 - What the packet may carry:** it may leave the work computer.

➡️ It carries:
- the Run file;
- column names and confirmed types;
- the Run plan's counts;
- each Proposal's sentence and numbers (counts, shares, λ, VIF);
- the Causal graphs;
- the Data packet tables the Dashboard reads, with any table that holds row values left out.

It never carries a data row, the Types form's example values, or a level name that isn't
already written in the Run file. A test builds a packet from the example Study and refuses one
that holds any Raw value not in its Run file.

❓ **Q25 - Coming back:**

➡️ The page saves one `run.edit.json` holding every edit, the Causal graphs included (no
separate `causal-graph-<n>.json`). `run.apply_edit(path)` applies it as today:
- it prints what will change, section by section;
- it refuses an edit made from a Run file whose hash has since changed, naming the run and
  saying to make a new packet;
- it writes each Causal graph as the Study's next version.

## Graduating from the fog

- **The Copilot files for 0.2:** Q9, Q12, Q16 and Q21 fix the Run file forms and the call that
  Copilot must know.
- **Comparing runs:** Q6 keeps each run's units and seconds per step, and Q13 makes a graph's
  id stable across runs, so a before-and-after table or graph of one Study's runs becomes
  cheap.

# Round 4: the Model library on screen, asking for a graph on screen, public names, missing data, comparing runs

Questions for tickets 12, 16, 18, 28 and 44. Each has a recommendation. Answer "all else as you
said" to take every recommendation you don't name.

Settled before this round:
- the work computer's browser can't run scripts in place, so the Dashboard is used as the
  take-away packet `dashboard-<run>.html` (42). It carries the Run file, column names and
  types, the Run plan's counts and Proposals' numbers, and never a data row.
- the Dashboard's rule data (field lists, limits, sentences) moves into one JSON file that both
  Python and JavaScript read (03).

## 12 - The Model library on screen

Facts: the suite panel today is one "Methods to add" box of names (`dashboard.py:235`). The
26 `MODELS` rows (`suite_models.py:2045`) are 10 always run, 6 proposed, 5 run when named and 4
out. Each row has a name, a title, its Target types, its tier and its guide entry. Round 3 added
each model's settings with defaults and ranges (11), and a cost function giving units at the
run's sizes (07). The Statistics guide (`eda_helper/guide.html`, 557 KB, no scripts) is built
from 131 entries by `tools/build_guide.py`, which a test holds to its sources.

❓ **Q1 - What the packet embeds for the table:**

➡️ The shared JSON file holds the Model library's rows: name, title, what it's for (one line),
Target types, tier, its settings with default and range, the reason it is out (out rows only),
and its guide entry's anchor. When `go()` writes the packet, Python adds each model's units and
memory at default settings for each Target at this run's sizes. Where the Study has earlier
runs, it also adds the seconds per unit for the models step. The page shows "about 4 minutes"
or a share of the work, as the Run plan does, and never computes a cost itself.

❓ **Q2 - Ticking: how the panel writes `suite.add`, `suite.only` and `"best"`:**
- (a) keep both `add` and `only`, chosen by one switch;
- (b) drop `suite.add`, so `only` is the one way.

➡️ (a). They mean different things:
- **"The defaults"**: the always-run models, plus any you tick, which writes `suite.add`.
- **"Only the ticked models"**: writes `suite.only` as a list.
- **"The best 3 per Target from the latest run"**: writes `suite.only: "best"`.

The page refuses ticking a model under "only" that `add` already names, so one model can't be
chosen twice. Ticking a proposed model fits it without waiting for its check, and the panel
says so beside the tick.

❓ **Q3 - A ticked model the data can't fit, and settings beside it:**

➡️ Each row shows, for each Target, "fits" or "doesn't fit: Target is a count". The packet
knows each Target's type.
- A model that fits no Target can't be ticked; the line says why.
- A model that fits some Targets says "fits 2 of 3 Targets" and runs on those it fits.
- Out rows sit in a closed "Not offered" list, each with its reason and what to run instead.
- A ticked model opens its settings beside it, each with its default, range and stated effect
  ("cost × 3"). A value outside the range is refused as it is typed. The memory refusal over
  1 GB stays with the Run plan in Python (11), and the page warns over 600 MB.

❓ **Q4 - The guide page:**

➡️ It is a generated "Model library" page at the top of the Statistics guide, built by
`tools/build_guide.py` from `MODELS`:
- one table of all 26 rows (name, what it's for, Target types, tier, stated cost in big O,
  settings, link to the model's entry);
- the out rows with their reasons.

The existing sources test holds it to `MODELS`, so the guide and the Dashboard can't drift
apart. It has no script, so it reads in place on the work computer.

## 16 - Asking for a graph on screen

Facts: the Dashboard draws a panel for each Run file section its Workflow's steps read
(`dashboard.py:1965`). No step reads `graphs` (15), so it needs a rule of its own to get a
panel. The packet holds column names and types and the Data packet tables' columns, with any
table that holds row values left out. It holds no rows, so it can't draw a preview.

❓ **Q5 - The picker's shape:**

➡️ A "Graphs you asked for" panel in explore, effects and periods. Workflows list the Report's
sections they read beside their steps', so `graphs` shows like any other panel.
- **Picking:** choose "From columns" or "From a run table"; then Y, X and a group (categories
  only).
- **Kinds:** as each choice is made, only the Graph menu kinds that fit stay offered, each with
  a small fixed sketch of its look, not drawn from data. Groups over 8 levels show "top 7 plus
  Other" (13).
- **Parts:** Training and Validation by default, or one of them. Confirmation isn't offered.
- **Saving:** "Add" writes the request into `graphs` and lists it with its Artifact id. At
  50 requests, "Add" turns off with the reason.

❓ **Q6 - The Artifact id and duplicates on the page:**

➡️ The page computes each request's id with 15's rule, from rule data in the shared JSON file.
The existing Python-to-JavaScript parity test holds the rule. A duplicate is refused as it is
added, naming the request already there. Removing a request leaves a line saying that any
Analyst note under its id in `notes.md` stays, but no longer shows.

❓ **Q7 - Run tables offered:**

➡️ Only the Data packet tables the Graph menu draws from (model scores, calibration bins, effect
estimates, Segment gaps, the Run summary), listed by title. Only tables the run has already
written are offered, and the page names a table only once the packet holds it. A first packet,
made before `go()`, offers columns only.

## 18 - Public names in 0.2

Facts: there are eleven names today (`__init__.py:6-19`), held by
`tests/toolbox/test_public_names.py`. Round 3 put model choice, settings, the search, Graph
requests and fills in the Run file. It put Report rebuilding and the packet in `go()`, and
added `run.model(target, model, predictors="full")`, returning an object with `.predict(path)`
and `.card`. Notes are a text file, `notes.md` (17).

❓ **Q8 - What counts as new:**

➡️ Three new public names, fourteen in all:
- `run.model(...)`;
- the object's `predict(path)`;
- its `card`, the Model card as a dict, the same as its JSON copy.

Printing the object shows the card in plain words. Nothing else gets a name:
- choosing models, settings, the search, graphs, fills and data quality rules are Run file
  edits;
- rebuilding the Report and writing the packet are part of `go()`;
- notes are `notes.md`.

The test's list grows to fourteen.

❓ **Q9 - `predict`'s input: a path only, or a DataFrame too:**

➡️ A path only: a Raw data file or Batch folder, read as strings through the Study's Cleaning
scripts (20). A DataFrame skips the Cleaning scripts and the type reading, so it would be a
second way in that can't replay what made the Predictors. The docstring says to write a
DataFrame out to CSV first.

❓ **Q10 - Listing the Model library and the Graph menu from a notebook:**

➡️ No new name. `eh.guide()` already prints where the Statistics guide is, and the guide gains
two generated pages, "Model library" (Q4) and "Graph menu". A refusal of `suite.only`,
`suite.settings` or a Graph request names the kinds or models that fit, so an error in the
notebook still teaches.

❓ **Q11 - The notes editing view without scripts (17 assumed a view to open):**

➡️ Two parts, both without scripts:
- the Report's editing view is plain CSS: opening `report.html#notes` shows each section's id
  and an empty "Your note" slot, using the CSS `:target` rule, and plain `report.html` hides
  them.
- `go()` writes `notes.md` the first time, with one `## <section id>` heading per Report section
  and an empty line under each. Later it adds headings for new sections and never changes your
  text.

No call is needed.

❓ **Q12 - When the packet is written:**

➡️ `new_run` and `apply_edit` also write `dashboard-<run>.html`, beside `go()` (42 named only
`go()`). So a fresh run has a packet to carry away before its first `go()`, and the packet
always matches the Run file. No call is needed.

## 28 - Missing data and imputation

Facts: models fit complete rows only (`suite_models.py` docstring; `streamed_fits.py:117`), and
so do the effects models (`effects_models.py:174`). prepare proposes a `<column>_was_missing`
column at 1% missing or more (`steps_prepare.py:101`, `716`), and its column table counts each
column's missing values. Leads already compare a Segment's missing share with the rest
(`leads.py:316`). The fills a person may choose are settled: mean, median or mode for a number,
missing as its own level for a category, each with a missing indicator and fitted on Training
rows. 23's variant search, which keeps a fill only where it beats dropping rows, ships in 0.3.

❓ **Q13 - 0.2's default, before 23's search exists:**
- (a) complete rows unless the Run file names a fill;
- (b) a fill by default;
- (c) a Proposal when dropping rows costs too much.

➡️ (a) and (c), and missing as its own level for every category Predictor by default, since it
is cheap and hides nothing.
- A number Predictor is filled only when named.
- When complete rows would drop more than 10% of the Training part, explore proposes the median
  fill with its indicator for the columns that cause the loss, ranked by rows each one costs.
- In 0.3, 23's search adds keeping a fill only where it beats dropping rows on Validation.

❓ **Q14 - Where fills are set, and in which steps they apply:**

➡️ `columns.fills: {"price": "median", "region": "missing_level"}` in an Analysis Run file,
never in prepare. A fill is fitted after the Split on Training rows only, so the Clean dataset
stays as measured. Fills apply only to model fitting and prediction:
- the test grid, effect sizes, distributions and collinearity read observed values only;
- the effects models stay on complete rows in 0.2, with their dropped count stated, since
  filling a confounder can bias an effect.

A fill change reruns from the models step.

❓ **Q15 - How the Report counts filled values, and what records them:**

➡️
- **The Report:** every n a model's score states reads "n = 196,400 rows (8,210 with a filled
  value)". A filled value is never counted as observed.
- **Lineage:** each filled Predictor gets an entry: "filled with the Training median 12.4 where
  missing (34,100 rows); price_was_missing marks them".
- **The Model card:** it holds the fill value and the indicator, and `predict` replays them.
  New rows missing a value get "price missing, filled with 12.4" in `uncertain_because`.

❓ **Q16 - The missingness profile, and whether missing relates to the Target:**

➡️
- **In prepare:** the column table already counts each column's missing values. Add the 10 most
  common patterns of columns missing together, with row counts.
- **In explore, for each Predictor with 1% missing or more:** the Target's difference between
  rows where it is missing and rows where it isn't, with a Unit-resampled interval. That's a
  mean difference for a number Target and a difference in rate for a yes/no Target. It goes in
  the Test ledger and counts in the run's multiple-testing family.
- **The Report's sentence:** "Rows missing price are late 4.1 points more often (2.8 to 5.3)",
  worded as a finding about the data, never as cause.
- Little's MCAR test is out: none of the five libraries has it, and at a million rows it
  rejects every time.

❓ **Q17 - Iterative imputation:**
- (a) in 0.2, named;
- (b) 0.3's overnight sweep only;
- (c) out.

➡️ (b). scikit-learn marks `IterativeImputer` experimental at the floor version (it needs an
`enable_iterative_imputer` import), and it costs one regression per column per round: about
10 rounds × 40 columns on the sample. So it isn't in 0.2. In 0.3 it is a variant the
overnight sweep may try on the 200,000-row sample, under 23's guardrails. `KNNImputer` is out,
since its cost grows with rows × rows kept.

## 44 - Comparing runs

Facts: each run keeps its units and seconds per step (07) and its model scores with intervals in
Data packet tables. Graph ids are stable across runs (15). Two runs of one Objective may use
different Clean dataset versions, Split seeds or Predictors, so their Validation rows may
differ, and both runs chose models on Validation.

❓ **Q18 - In 0.2 at all, and in what form:**
- (a) 0.2, a small section with no new statistics;
- (b) 0.3, with paired differences and intervals;
- (c) later.

➡️ (a) now, (b) in 0.3.
- **In 0.2:** `compare_with: "<run name>"` in the newer run's Run file. It is refused unless the
  earlier run is a finished run of the same Workflow in this Study. The newer Report then gains
  a "Compared with <run>" section showing:
  - what differs in the two Run files, section by section;
  - each shared Target's model scores side by side, each with its own interval;
  - the two Run summaries' times per step.

  It is worded as description ("scored 0.81 here, 0.78 there"), never as one run beating the
  other, since the Validation rows may differ and both runs chose on them. It is read from the
  two runs' Data packets only, so it costs seconds.
- **In 0.3:** a paired difference with a Unit-resampled interval, only when both runs share the
  Clean dataset version and the Split, using each run's saved models (20) on the same Validation
  rows.

## Graduating from the fog

- **The 0.2 build map's slicing:** after this round, only 08 (profiling), 09 (performance work
  list), 43 (Copilot files) and the two prototypes, 12 and 16, are left in 0.2. Slicing can be
  ticketed to run once 09 resolves.
- **Comparing runs' paired difference (0.3):** if Q18 is taken, the 0.3 half becomes its own
  ticket.

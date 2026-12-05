# EDA Helper v1 build: the Toolbox, ticket by ticket, in parallel

Label: wayfinder:map

Charted 2026-12-03 from the v1 map (`.scratch/eda-helper-v1/map.md`) once every decision
ticket was resolved (v1 tickets 06 to 31). The user wants the build run in fresh sessions, in
parallel where possible, "so long as it won't be wasted effort": every ticket here traces to a
decision already written in a v1 Answer, and where the Answers leave a gap, the gap is asked
below rather than answered here.

## Destination

The v1 Toolbox on `dev`, exported to `main`, as the v1 map specifies: the four Workflows
(prepare, explore, effects, periods) and the Study that holds them; each Run file with its
Workflow notebook and the Dashboard; the Report and Data packet; the suite and its tables; the
Split; Segments and Leads; Periods; the Causal graph, its check and its search; the Statistics
guide; the Copilot files and their evaluation; the README tutorial over `eh.example_study()`.

## Notes

**Notation.** `v1-NN` names ticket NN of the v1 effort (`.scratch/eda-helper-v1/issues/`);
a bare number names a ticket of this effort. `Blocked by:` may list both. "Q" numbers are the
user's answers recorded in the v1 tickets. A v1 ticket's research findings sit on its
`research/NN-...` branch (read with `git show <branch>:<path>`; never merge it); ticket v1-18's
prototype is on `prototype/18-report-anonymized`.

**Read first, every ticket.** `CLAUDE.md`, `CONTEXT.md`, `docs/agents/standards.md`, the v1
map's Notes, and the `## Answer` of each v1 ticket the ticket cites. Use the glossary's words in
code, docstrings, refusals and Report sentences.

**Who owns which file.** Each ticket's `## Files` lists every file it creates or changes. Two
tickets that can run at the same time (the stages below) never list the same file. A later
ticket may change a file an earlier ticket made only when it is blocked by that ticket, as
`35` follows `27` in `eda_helper/suite_models.py`. Tests live in `tests/toolbox/`, one file
per Toolbox file, owned with it. Statistics guide entries are one Markdown file per entry in
`docs/guide/`, each owned by the ticket that adds its method.

**Files every ticket shares, and the rule for each.**
- `tools/toolbox_registry.py`: every row is written by ticket 01. No later ticket adds a row
  (gaps G1, G2 and G4 below fix the last rows before 01 starts).
- `eda_helper/__init__.py`, `eda_helper/records.py`, `eda_helper/refusals.py`,
  `tests/toolbox/synthetic.py`: written by 01 and read-only after. `records.py` holds the
  shapes every step and writer shares (Proposal, Decision, change record, Lineage entry,
  Artifact as data, a step's result), fixed from v1-14 Q96, v1-16 Q102-Q105 and v1-13 Q49, so
  parallel tickets code against one contract.
- `docs/agents/standards.md`: 01 seeds the "One function per recurring task" table with every
  recurring task this plan knows of; 38 adds the "Reports are honest" section (v1-13). A
  ticket that meets a recurring task the table lacks writes it in its own ticket's Comments,
  and the next ticket blocked by it adds the row (R5).
- `CONTEXT.md`: no build ticket needs a new word; every word is settled. A ticket that finds
  it needs one stops and asks the user.
- `CHANGES.md`: written only by 55. The Toolbox version is never raised by an agent: 55 asks
  the user.
- `docs/adr/`: no ticket plans machinery that needs an ADR beyond ADR 0001. A ticket that does
  asks the user first and names its ADR `NNNN-<slug>.md` with the next number free at commit.
- `eda_helper/guide.html` and `eda_helper/dashboard.html` are generated and committed (R1,
  R2); only the tickets named there regenerate them.

**Library floors.** v1-04 pins a floor and the newest of each library, and CI runs both. Each
ticket uses only calls present at the floor (v1-06's and v1-09's version traps: Welch ANOVA
and Games–Howell in SciPy 1.16, Fisher beyond 2×2 in 1.15, Anderson–Darling p-values in
1.17, HGB's `categorical_features="from_dtype"`, `LogisticRegression(penalty=)` going in 1.10),
and checks `requirements.txt` before relying on one. No ticket adds an import beyond what
`tools/toolbox_registry.py` allows; pyarrow and matplotlib are never needed.

**Memory.** Plan for about 1 GB in use, 2 GB at peak (v1-17 Q80). numpy's thread variables are
set before numpy is imported (v1-07, v1-14), which ticket 01 does once in `__init__.py`.

**Done, for every ticket.** Tests written first with the `tdd` skill, on synthetic data the
test makes (never real data); then the Definition of done in `CLAUDE.md`: pytest passes (CI's
jobs before any export), the `code-review` skill run with the ticket as its spec, no open item
in `.scratch/drift.md`, and the beginner reader's report linked from the ticket wherever
something a user sees changed. Each ticket says which of its parts a user sees.

### Stages: which tickets can run at the same time

A ticket starts when everything it is blocked by is resolved. Within a stage no two tickets
share a file.

- **Stage 0** (after v1-04, and gaps G1, G2, G4 answered): **01**.
- **Stage 1** (after 01), 21 at once: 02 reading Raw data, 03 types from strings, 04 column
  cache and Clean dataset, 05 Run file, 06 Lineage and Artifacts, 07 checkpoints, 08 page
  module, 09 Workflows, 10 streamed fits, 11 effect sizes and intervals, 12 the Split,
  13 associations and collinearity, 14 graph rules, 15 graph check and search, 16 Period
  search, 17 Units across Nodes, 18 distributions, 19 control charts, 20 transforms,
  21 wording, 22 example data.
- **Stage 2**, 12 at once, each as soon as its blockers land: 23 distribution graphs (08),
  24 findings graphs (08), 25 the Statistics guide (08, v1-05, G5), 26 the test grid (11, 13),
  27 always-run models (10, 11), 28 Segments (10, 11), 29 testing Periods (11, 16),
  30 Node effects (10, 11, 14), 31 Run plan (04, 05), 32 Study (04, 05, 07, 08, 22),
  33 Cleaning scripts (02, 06, G2), 34 Dashboard core (05, 08).
- **Stage 3**: 35 proposed and named models (27), 36 Leads (28, 11), 37 the runner and the
  Run's public names (05, 06, 07, 09, 32), 38 the Report's shell (06, 08, 11, 21, 23, 25),
  39 Dashboard graph editor and Run plan panel (14, 31, 34).
- **Stage 4**, the Workflows' steps, 4 at once: 40 prepare (02, 03, 04, 12, 20, 33, 37),
  41 explore (13, 18, 19, 26, 27, 28, 31, 36, 37), 42 periods (04, 16, 28, 29, 31, 36, 37),
  43 effects (14, 15, 17, 30, 31, 37).
- **Stage 5**, the Workflows' Reports, 4 at once: 44 prepare (40, 38, 23), 45 explore (41,
  38, 23, 24), 46 periods (42, 38, 23, 24), 47 effects (43, 38, 24).
- **Stage 6**: 49 the Copilot evaluation (05, 21, 33) can start as early as stage 3; 48
  Workflow notebooks (09, 37, 40, 41, G1); 53 checking the guide's sources (every ticket that
  adds guide entries: 11, 13, 15, 16, 18-20, 25-30, 35); 54 end to end and memory (22, 44 to 47); 50 Copilot files 00-03 (05, 33, 37, 39, 48,
  49); 51 Copilot files 04-07 (39, 44 to 47, 49); 52 README tutorial (22, 44, 45, 48); then 55
  the v1 release (50 to 54).

Running the graph at its widest needs 21 sessions; fewer simply take stage 1's tickets in
number order. The critical path is 01 → 05 → 32 → 37 → 41 → 45 → 54 → 55.

### Dependency graph

```mermaid
flowchart LR
  v104[v1-04] --> 01
  01 --> 02 & 03 & 04 & 05 & 06 & 07 & 08 & 09 & 10 & 11 & 12 & 13 & 14 & 15 & 16 & 17 & 18 & 19 & 20 & 21 & 22
  08 --> 23 & 24 & 25 & 32 & 34 & 38
  v105[v1-05] --> 25
  11 --> 26 & 27 & 28 & 29 & 30 & 36 & 38
  13 --> 26 & 41
  10 --> 27 & 28 & 30
  16 --> 29 & 42
  14 --> 30 & 39 & 43
  04 --> 31 & 32 & 40 & 42
  05 --> 31 & 32 & 34 & 37 & 49 & 50
  07 --> 32 & 37
  22 --> 32 & 52 & 54
  02 --> 33 & 40
  06 --> 33 & 37 & 38
  27 --> 35 & 41
  28 --> 36 & 41 & 42
  09 --> 37 & 48
  32 --> 37
  21 --> 38 & 49
  23 --> 38 & 44 & 45 & 46
  25 --> 38 & 53
  31 --> 39 & 41 & 42 & 43
  34 --> 39
  03 & 12 & 20 & 33 & 37 --> 40
  18 & 19 & 26 & 36 & 37 --> 41
  29 & 36 & 37 --> 42
  15 & 17 & 30 & 37 --> 43
  40 --> 44
  41 --> 45
  42 --> 46
  43 --> 47
  24 --> 45 & 46 & 47
  38 --> 44 & 45 & 46 & 47
  37 & 40 & 41 --> 48
  37 --> 50
  49 --> 50 & 51
  11 & 13 & 15 & 16 & 18 & 19 & 20 & 26 & 27 & 28 & 29 & 30 & 35 --> 53
  33 --> 49 & 50
  39 & 48 --> 50
  39 & 44 & 45 & 46 & 47 --> 51
  44 & 45 & 48 --> 52
  44 & 45 & 46 & 47 --> 54
  50 & 51 & 52 & 53 & 54 --> 55
```

### Readings the build takes (confirm or correct)

Each reconciles two decided things; none adds a behaviour. Confirmed by the user,
2026-12-03 ("All as you said").

- **R1. The Dashboard is generated.** v1-16 lists `dashboard.html` as a Toolbox file and v1-23
  copies it into each Study, while the standards' "One page module" says every page is built
  by the page module. So `eda_helper/dashboard.py` builds the page from `page.py` and its own
  script and CSS pieces, `dashboard.html` is committed, and a test holds it equal to what
  `dashboard.py` builds. Only 34 and 39 regenerate it.
- **R2. The Statistics guide page is generated, and only some tickets rebuild it.** v1-29
  keeps one Markdown file per entry on dev and one HTML page in `eda_helper/`. Each method
  ticket adds its Markdown entry only. `tools/build_guide.py` (ticket 25) builds
  `eda_helper/guide.html` through `page.py`; 25 and 54 rebuild it, and the export refuses a
  `guide.html` older than its sources, so no two parallel tickets regenerate one file.
- **R3. One ticket per suite table**, as ADR 0001's tables are one file each; the models table
  is written by 27 then 35, one after the other. Associations, collinearity, effect sizes and
  intervals are plain modules, not tables (but see G5).
- **R4. explore proposes no transform** (v1-23 Q43); v1-17's "Target transform proposed from
  the model's residuals" is the proposed log-OLS or Gamma model (v1-17 Q80), chosen from the
  residuals, so prepare's transforms stay Target-blind.
- **R5. A recurring-task row the plan didn't foresee** lands in the next ticket blocked by the
  one that met it, not "in the same change" as the standards ask, because the table is one
  file parallel tickets would share.
- **R6. File names.** v1-16 Q107 fixed the folder's shape and left "the exact list" to the
  registry. The names in ticket 01 beyond v1-16's (`records.py`, `column_types.py`,
  `split.py`, `suite_*.py`, `report_*.py`, `steps_*.py` and the rest) are this plan's.
- **R7. Who checks the guide's second-hand sources.** v1-29 Q120 has the export refuse a
  `main` whose guide holds "source checked: no", and lists entries that start at "no", so
  ticket 53 checks them before the first export; a source behind a paywall goes to the user.

### Gaps: questions for the user

The Answers left these open, and a build ticket needs each filled. Each is answered in
"Gaps answered" below; where a ticket says "as G<n> decides", read that answer.

- **G1. Where the Workflow notebooks come from** (blocks 01's rows, and 48). v1-16 says each
  Workflow notebook's cells are exactly the public calls, and v1-19 that its first cell runs
  `apply_edit`, but no Answer says whether four `.ipynb` files ship in `eda_helper/` (copied
  into each run folder by `new_run`), or `new_run` writes the run's notebook from code, as
  SQL-Composer's `notebooks.py` does. Which?
- **G2. The Cleaning script's contract** (blocks 01's row for its template, and 33, 49, 50).
  v1-15 Q35 and v1-16 say a Cleaning script runs on Raw data before type inference and is
  recorded in the Lineage with its hash; v1-28 Q115 scores one by running it on synthetic Raw
  data and reading "its Lineage record". Not decided: the function a script defines, what it
  takes (one Raw data source's chunks of strings?) and returns, how it names the Raw data it
  applies to and in what order scripts run, what its Lineage record says, and where its
  template lives (a Toolbox file `new_study` copies into `<study>/cleaning/`?).
- **G3. How a notebook reaches a Clean dataset to call `to_csv()`** (blocks 04's public
  surface, and 40). `to_csv()` is a public name "on a Clean dataset" (v1-16 Q101), but no
  public name hands one over. Returned by `run.go()` when prepare ends, an attribute of the
  Study such as `study.clean_datasets["orders-3"]`, or something else? Each adds a public name
  or attribute, which needs a ticket's decision.
- **G4. `eh.example_study()`'s signature and contents** (blocks 01's stub, and 22). v1-30
  Q124: a synthetic Study the Toolbox generates, walked by the README through Raw data,
  prepare, explore and the Report. Does it take a folder, as `new_study(folder)` does, and
  return the Study? Does its Raw data also feed periods (two years, dated) and effects (several
  Nodes' datasets, a keyless upstream Node), or only prepare and explore?
- **G5. Methods entries with no suite-table row** (blocks 25's coverage test). v1-29 Q119:
  "every suite row has an entry, every entry names its row or sits in Ideas". The association
  measures, effect sizes, VIF and GVIF, Holm and Benjamini–Hochberg, the E-value and
  robustness value, the graph check and search, and the Period search are methods with no row
  in ADR 0001's five tables. Does a Methods entry name its function instead, or do they get a
  sixth table (which changes ADR 0001)?
- **G6. Where "was missing" indicators are proposed** (blocks 40 or 41). v1-17 lists them with
  the models (explore); v1-23 Q43 makes new columns in prepare, and a Clean dataset is never
  changed. In prepare, as a column Proposal, or in explore (and written where)?
- **G7. The effect size for the rank tests** (blocks 11 and 26). v1-06 says Kruskal–Wallis
  (and Mood's median) have no library effect size and asks which formula, from what source;
  v1-13 settles "business units first, standardized second" but names none. Which: ε² for
  Kruskal–Wallis and the rank-biserial correlation for Mann–Whitney, or another?
- **G8. When the test grid uses a rank test** (blocks 26). v1-17 accepted "rank-based tests
  chosen by sample size and a visual check, not a normality p-value", with Welch always. The
  Toolbox can't make a visual check. Which rule: always run both and show the rank test
  beside Welch's, or switch below a sample size (which?) and say why?
- **G9. A Report size budget** (optional; 54 reports the size either way). v1-18: "modest, not
  excessive". Is there a number a test should hold (research v1-11 measured 1.2-3.4 MB for a
  200-graph Report)?

### Gaps answered

Settled with the user, 2026-12-03 (Q132-Q140, "All as you said").

- **G1** (Q132): `new_run` writes the run's notebook from the Workflow's own definition, as
  SQL-Composer's `notebooks.py` does; no `.ipynb` ships in `eda_helper/`. One source, nothing
  to drift.
- **G2** (Q133): a Cleaning script defines `clean(chunk: pandas.DataFrame) ->
  pandas.DataFrame`: one chunk of one Raw data source, strings in and strings out, one chunk at
  a time. It may drop rows, replace values, and add or remove columns. It is named
  `cleaning/<raw source>-<n>.py` and applies to that source only, one script per source per
  run, so order never matters. Its Lineage record holds its file name and hash, rows in and
  out, and the columns it added, removed or changed. The template is a Toolbox file that
  `new_study` copies into `<study>/cleaning/`.
- **G3** (Q134): `eh.to_csv(clean_folder, csv_path)`, a top-level function like the other
  public names, taking a Clean dataset's folder. No new public name or attribute.
- **G4** (Q135): `eh.example_study(folder) -> Study`. It writes synthetic Raw data of about
  50,000 rows over two dated years, several sites and Segments, and a keyless upstream dataset,
  so all four Workflows can run on it; the README walks prepare and explore only.
- **G5** (Q136): a Methods entry with no suite-table row names its function (for example
  `associations.vif`); no sixth table, ADR 0001 unchanged. The coverage test reads every row
  and every named function.
- **G6** (Q137): prepare proposes "was missing" indicators as column Proposals; explore reads
  them like any column.
- **G7** (Q138): ε² for Kruskal–Wallis, the rank-biserial correlation for Mann–Whitney,
  Cramér's V of the 2×k table for Mood's median, each citing its source in its guide entry.
- **G8** (Q139): always run both. Welch's test is the primary result and the rank test sits
  beside it as a robustness check, not a separate discovery, so multiplicity counts the pair
  once; where the two disagree, the Report flags it.
- **G9** (Q140): a test holds the example Study's Report under 5 MB; any Report over 10 MB
  warns in its own header.

## Tickets

- [01 The package skeleton, every registry row, and the shared records](issues/01-the-package-skeleton.md)
- [02 Reading Raw data in chunks](issues/02-reading-raw-data.md)
- [03 Types inferred from strings](issues/03-types-from-strings.md)
- [04 The column cache, the Clean dataset and Derived sets](issues/04-column-cache-and-clean-dataset.md)
- [05 The Run file](issues/05-the-run-file.md)
- [06 Lineage and Artifacts](issues/06-lineage-and-artifacts.md)
- [07 Checkpoints](issues/07-checkpoints.md)
- [08 The page module](issues/08-the-page-module.md)
- [09 The Workflows and their overview](issues/09-the-workflows.md)
- [10 Streamed fits](issues/10-streamed-fits.md)
- [11 Effect sizes, intervals and multiplicity](issues/11-effect-sizes-and-intervals.md)
- [12 The Split](issues/12-the-split.md)
- [13 Associations and collinearity](issues/13-associations-and-collinearity.md)
- [14 Causal graph rules](issues/14-causal-graph-rules.md)
- [15 Checking and searching a graph against the data](issues/15-graph-check-and-search.md)
- [16 Finding Periods](issues/16-finding-periods.md)
- [17 Units across Nodes](issues/17-units-across-nodes.md)
- [18 The distributions table](issues/18-distributions-table.md)
- [19 The control charts table](issues/19-control-charts-table.md)
- [20 The transforms table](issues/20-transforms-table.md)
- [21 Wording](issues/21-wording.md)
- [22 The example Study's data](issues/22-example-study-data.md)
- [23 Graphs of distributions](issues/23-distribution-graphs.md)
- [24 Graphs of findings](issues/24-findings-graphs.md)
- [25 The Statistics guide's build](issues/25-statistics-guide-build.md)
- [26 The test grid](issues/26-the-test-grid.md)
- [27 The always-run models](issues/27-always-run-models.md)
- [28 Segments](issues/28-segments.md)
- [29 Testing Periods](issues/29-testing-periods.md)
- [30 Each Node's effect](issues/30-node-effects.md)
- [31 The Run plan](issues/31-the-run-plan.md)
- [32 The Study](issues/32-the-study.md)
- [33 Cleaning scripts](issues/33-cleaning-scripts.md)
- [34 The Dashboard: Run file editing](issues/34-dashboard-core.md)
- [35 Proposed and named models](issues/35-proposed-and-named-models.md)
- [36 Leads](issues/36-leads.md)
- [37 The runner and the Run's public names](issues/37-the-runner.md)
- [38 The Report's shell and its honesty checks](issues/38-report-shell.md)
- [39 The Dashboard: Causal graph editor and Run plan](issues/39-dashboard-graph-and-run-plan.md)
- [40 prepare's steps](issues/40-prepare-steps.md)
- [41 explore's steps](issues/41-explore-steps.md)
- [42 periods' steps](issues/42-periods-steps.md)
- [43 effects' steps](issues/43-effects-steps.md)
- [44 prepare's Report](issues/44-prepare-report.md)
- [45 explore's Report](issues/45-explore-report.md)
- [46 periods' Report](issues/46-periods-report.md)
- [47 effects' Report](issues/47-effects-report.md)
- [48 The Workflow notebooks](issues/48-workflow-notebooks.md)
- [49 The Copilot evaluation](issues/49-copilot-evaluation.md)
- [50 Copilot files 00 to 03](issues/50-copilot-files-00-03.md)
- [51 Copilot files 04 to 07](issues/51-copilot-files-04-07.md)
- [52 The README tutorial](issues/52-readme-tutorial.md)
- [53 Checking the guide's second-hand sources](issues/53-checking-guide-sources.md)
- [54 End to end, and the memory budget](issues/54-end-to-end-and-memory.md)
- [55 The v1 release](issues/55-the-v1-release.md)

## Decisions so far

<!-- one line per resolved ticket, as the v1 map keeps -->

- [The package skeleton, every registry row, and the shared records](issues/01-the-package-skeleton.md): 56 registered files, three in full (`__init__` sets thread variables before numpy and warns if it came first; `records.py`; `refusals.refuse`), the rest stubs with their signatures; eleven public names held with their signatures; each Workflow's steps named in order; `synthetic.py`, the guide template, 22 recurring-task rows; open: G1's notebook writer (48) comes after `new_run` (32).
- [Reading Raw data in chunks](issues/02-reading-raw-data.md): `raw_chunks` reads a CSV, a folder or a zip as strings, one file or member at a time; NULL, empty and blank are missing; chunk size from free memory (`/proc/meminfo`, cgroup, or 1 GiB assumed); 33 MiB peak on 700,000 rows; one `read_csv` site, `ALLOWED` with the user's OK.
- [Types inferred from strings](issues/03-types-from-strings.md): `column_profiles` keeps capped counts in one pass (200,000 rows within 5% of 20,000's size); `type:`, `missing:`, `unit_key:`, `grouping:` and `top_levels:` Proposals; ambiguous dates and missing markers handed to 40.
- [The column cache, the Clean dataset and Derived sets](issues/04-column-cache-and-clean-dataset.md): one `.npy` per column with merged statistics; Python's `float` parses each number (pandas 2.2.3 can misread long ones); no `.str`/`.dt` accessors, which pinned chunks in memory; `eh.to_csv` wired.
- [The Run file](issues/05-the-run-file.md): fixed section order, every input a list; text identical to `JSON.stringify(x, null, 2)` so the Dashboard hashes the same; plain-word check; edits refused on a changed hash; old files to `history/`; a Decision goes stale when its Proposal's change differs.
- [Lineage and Artifacts](issues/06-lineage-and-artifacts.md): the Data packet's one writer; `prefix:name` ids stored as `prefix/name.<ext>`; standalone SVGs carry the SVG namespace (an `ALLOWED` entry the user approved, `0a83d71`).
- [Checkpoints](issues/07-checkpoints.md): one JSON file per step; a run resumes at the first step whose fingerprint no longer matches, a long step after its last saved Target or model; fingerprints chain through `earlier_fingerprint`.
- [The page module](issues/08-the-page-module.md): colour tokens, base CSS, the Citation chip with hover and keyboard preview, refusals of CSS or script that would end its block and of packet paths with a scheme; `problems_in_page` checks for 23, 24, 25 and 34.
- [The Workflows and their overview](issues/09-the-workflows.md): four Workflows' steps in order with what each reads; the Report is `Workflow.report`; every ◆ step stops the run until its Proposals have Decisions; `docs/workflows.md`.
- [Streamed fits](issues/10-streamed-fits.md): OLS, Logit, Poisson, negative binomial and Gamma match statsmodels to 1e-8 at any chunk size with flat memory; HC3, HC0 and clustered errors; `sample_for_fit` names N, n, method and seed.
- [Effect sizes, intervals and multiplicity](issues/11-effect-sizes-and-intervals.md): 12 effect sizes tested against their sources' worked values; percentile, block and Unit-resampled bootstraps; Holm and BH; 17 guide entries awaiting 53's source check.
- [The example Study's data](issues/22-example-study-data.md): 50,183 seeded orders over 2024-2025 at six sites, a Lead at `harbour`, keyless staffing files; about 1 MB, under a second.
- [Causal graph rules](issues/14-causal-graph-rules.md): graph files, cycles and duplicate edges refused, no edge from the last Node, backdoor and O-set adjustment sets checked on textbook graphs and 1,500 random ones; Node `exposures` live in the graph file.
- [The Split](issues/12-the-split.md): random, stratified, by Unit and forward Splits with balance checks (SMD, KS, energy distance), buffers and held-out Units marked in `Split.left_out`; how the Clean dataset keeps them is left to ticket 40.
- [Associations and collinearity](issues/13-associations-and-collinearity.md): Pearson, Spearman, point-biserial, eta and bias-corrected Cramér's V; VIF, GVIF and condition indices, each checked against a library or a worked value; VIF pruning proposes over Predictors only, never the Target.
- [Units across Nodes](issues/17-units-across-nodes.md): Units followed from Node to Node, a keyless Node joined by day with a warning, leakage refused, drop-out and "hadn't reached by the data's last time" counted; memory about 380 bytes per Unit; returns change records, one events table per Node.
- [Finding Periods](issues/16-finding-periods.md): exact search over Monday weeks on summed Wasserstein distance from Predictors only, at least 3 weeks and at most 8 Periods, elbow with a runner-up and an mBIC marker, Ward cross-check, recurring Periods and weekday groups; no STL.
- [Testing Periods](issues/29-testing-periods.md): the block-permutation gate that falls back to one Period, held-out-year tests for recurring Periods (two years: seen in both, never primary), day-group tests and optimistic in-sample effects.
- [Graph check and search](issues/15-graph-check-and-search.md): one cross-product table, binned partial correlations reported as strength, interval, noise floor and threshold with no p-value, a drawn graph's check, and a tiered PC-stable search that stops at its time limit and says so.
- [The distributions table](issues/18-distributions-table.md): eight distributions, one fit shape, `fits_of` on a stated seeded sample of at most 200,000 rows, judged by Q–Q, AIC rank and A² as a size, with skew; no normality p-value; before and after a transform is two calls with one seed.
- [The control charts table](issues/19-control-charts-table.md): I-MR, X̄-R, X̄-S, p, np, c and u charts with constants computed and checked against NIST, rule 1 always and rules 2–4 only when named; no "defect" or "out of spec" wording.
- [Wording](issues/21-wording.md): one banned list a test reads ("average" and every form of the causal words banned outside effects' conditional) and the fixed sentences every Report reuses.
- [The transforms table](issues/20-transforms-table.md): Box–Cox, Yeo–Johnson, day of week, days since the first date, combinations, currency and percentages, one function shape each returning a new column and its change record; Proposals read Predictors only, judged by skew and Q–Q correlation; residual Box–Cox and smearing for 35.
- [The Study](issues/32-the-study.md): `new_study`, `open_study`, `new_run`, `open_run`, `next_version_name` and a generated `overview.html`; `new_run` writes no notebook (48 adds it); the example Study opens and takes a run.
- [The Run plan](issues/31-the-run-plan.md): `run_plan_result` checks each section's rows and Units from the Clean dataset, warns past 50 levels or one level over 95%, counts held-out floors on Validation, and `check_run_plan_decision` never lets `accept_all` accept a Refuse.
- [Distribution graphs](issues/23-distribution-graphs.md): eight SVG charts drawn in Python, each a `Chart` with its Artifact, data, accessible table and CSS; rendered and looked at in headless Chrome.
- [Findings graphs](issues/24-findings-graphs.md): nine SVG charts as 23's `Chart`: Segment gaps, model error spread, effects per graph on one axis in business units, effect sizes (dots, never bars), calibration, control charts, the Periods' timeline and distance heatmap, and the Causal graph left to right with each Node's findings.
- [The Statistics guide build](issues/25-statistics-guide-build.md): `tools/build_guide.py` builds the offline `guide.html` (71 entries), `eh.guide()`, a coverage test that holds the banned list in every entry, and the export's refusals of a stale guide or an unchecked source.
- [Segments](issues/28-segments.md): naive Segments, the error tree, the scan and clusters (description only), `segment_table_of` ranking only at 100 rows and 5 Units with Benjamini–Hochberg, and `best_models_of`.
- [Cleaning scripts](issues/33-cleaning-scripts.md): the template `new_study` copies, `cleaning.cleaned_raw_chunks` streaming Raw data through each script, and a script loaded with importlib (the user's choice, two approved `ALLOWED` entries), refused with its line when it fails.
- [Dashboard core](issues/34-dashboard-core.md): the generated `dashboard.html` edits a Run file by its Workflow's sections with `run_file`'s rules ported sentence for sentence, answers Proposals, and saves `run.edit.json` with the base hash.
- [The runner](issues/37-the-runner.md): `go`, `decide`, `accept_all` and resuming at the first stale step; steps get their declared sections and return a `StepResult`; how Study items get written was decided as a `StepResult` field (ticket 40).
- [The Report shell](issues/38-report-shell.md): `report_page` writes the article, Citation chips, closed Lineage and Methods sections and the open-Proposal notice; `tests/toolbox/report_checks.py` holds every Report to its checks, banned words included; `wording.count_of`.
- [Prepare's Report](issues/44-prepare-report.md): the prepare Report from 40's Artifacts in 38's shell; the example Study's is 228 KB and passes every Report check.
- [Prepare steps](issues/40-prepare-steps.md): prepare's real steps on the runner, with `StepResult.study_items` for the column cache, Clean dataset and Derived set the runner writes; left-out rows and stratum weights as their own columns.
- [Effects steps](issues/43-effects-steps.md): effects' real steps on the runner: the Run plan, Units across Nodes, the graph check or search, each Node's effect per Causal graph side by side, and one Confirmation opening; refusals left to the Report's wording.
- [Copilot evaluation](issues/49-copilot-evaluation.md): `tools/copilot_eval.py` plans, batches, collects and scores Copilot-proxy rounds per kind of task, in a git-ignored `.eval-local/`; one task file per Copilot file.
- [Dashboard graph and Run plan](issues/39-dashboard-graph-and-run-plan.md): the Dashboard draws and saves Causal graphs and shows the Run plan from a CSV's headers, both checked against `graph.py` and `run_plan.py` through Node-printed values.
- [The test grid](issues/26-the-test-grid.md): `grid_of` runs Welch's and the rank test always both (G8), with ε², rank-biserial and Cramér's V (G7), business-unit differences beside Hedges' g, Games–Howell and Welch's ANOVA written for the floor, and two-way ANOVA only where named.
- [Always-run models](issues/27-always-run-models.md): ten models in one table, each a fit and a predict; OLS, Logit and Poisson stream every Training row, the rest fit the stated 200,000-row sample; each matches a direct library fit.
- [Proposed and named models](issues/35-proposed-and-named-models.md): Gamma, log-OLS, negative binomial and the rest as `MODELS` rows, each proposed by a failed check and never switched silently; named models run only when named; out rows can't run.
- [Leads](issues/36-leads.md): `leads_of` makes a Lead only where every model shows the gap, then names any of three checks not passed (a column explains it, persistence, data checks); `lead_sentence_of` fills the fixed Lead wording.
- [Node effects](issues/30-node-effects.md): `node_effects_of` estimates each Node's total effect through its adjustment set with clustered errors, E-values and robustness values, all inside "if the drawn graph is right"; a category exposure is refused.
- [Explore steps](issues/41-explore-steps.md): explore's eight steps on the runner, per Target: profile, distributions and weekly charts, the test grid (BH, declared Predictors under Holm), pruning, the model suite, Segments and Leads on the best model's large misses, and one Confirmation opening.
- [Periods steps](issues/42-periods-steps.md): periods' steps on the runner, from the dated Clean dataset through the Periods search and gate to the Period column's Derived set, written after its Decisions; no Leads at three years, since periods never opens Confirmation.
- [Checking guide sources](issues/53-checking-guide-sources.md): every Statistics guide entry's sources read first-hand and replaced where paywalled or dead (Wikipedia or a large trusted site); no Toolbox formula was wrong.
- [Effects Report](issues/47-effects-report.md): effects' Report opens on each Causal graph with its Nodes' estimates side by side, the graph check's verdict per edge, and the Confirmation part's estimates under one heading per graph.
- [Workflow notebooks](issues/48-workflow-notebooks.md): `new_run` writes each run's notebook from its Workflow's definition, calling only the public names after one `sys.path` line (a reading for the user).
- [Periods Report](issues/46-periods-report.md): periods' Report opens on each search's timeline strip, then the Periods kept, their effects and recurring Periods, every claim cited.
- [Copilot files 00 to 03](issues/50-copilot-files-00-03.md): start here, Studies and runs, writing a Run file and a Cleaning script, each scored by the Copilot proxy on held-out tasks (16 of 16 with the files, 3 of 11 without).
- [Explore Report](issues/45-explore-report.md): explore's Report per Target, from distributions and the test grid to the model suite, Segments, Leads and the Confirmation part; one number format, `page.number_text`, for every page.
- [Copilot files 04 to 07](issues/51-copilot-files-04-07.md): answering Proposals, reading a Report, the Causal graph and fixing a refusal, each scored by the proxy on held-out tasks (15 of 15 with the files, 4 of 15 without).
- [README tutorial](issues/52-readme-tutorial.md): `main`'s README walks a new person from pasting the folder through prepare and explore on the example Study to its Report, every block tested in order.
- [End to end and memory](issues/54-end-to-end-and-memory.md): all five runs on one example Study pass the Report checks under 5 MB and resume to the same Report; on a million orders every step peaks under 1 GiB (explore's 497 MiB the most), measured in-process.
- [The v1 release](issues/55-the-v1-release.md): everything but the export (change notes, the export's Copilot check, the first Copilot baseline of 31 of 31 and 30 of 31); the export waits on the user's decision to release.
- [Run file and runner fixes](issues/56-run-file-and-runner-fixes.md) (fix wave 3): transformed columns listed as such, `accept_all` leaves warned Proposals open, Target `units`, `batch_folders`, a Run file copy per Derived set, caches cleaned on export.
- [Example Study and README fixes](issues/57-example-and-readme-fixes.md) (fix wave 3): every printed hint works, the example's wording and walk match the code.
- [Effects fixes](issues/58-effects-fixes.md) (fix wave 3): a strong chain held fixed by normal scores, and effects' other two decisions from the whiteboard review.
- [Charts and models fixes](issues/59-charts-and-models-fixes.md) (fix wave 3): explore stops for its model Decisions, weekly means on periods' I-MR charts, no log model near λ 1.
- [Guards and guide fixes](issues/60-guards-and-guide-fixes.md) (fix wave 3): the memory test in fresh Pythons, and the guards' and guide's fixes.
- [Fix wave 3's follow-ups](issues/61-fix-wave-3-follow-ups.md): the README walk decides the Split and the models, "consistent with the earlier estimate", "its 95% interval leaves out 0", units in effects.
- [The models' full scorecard](issues/62-the-models-full-scorecard.md): a chosen model's Confirmation score is a "Checked on Confirmation" claim and not primary; confusion matrices and the class measures, MAE, RMSE, R² and error percentiles, every measure with its Unit-resampled 95% interval; seven guide entries.
- [No internal references in what ships](issues/63-no-internal-references-in-what-ships.md): nothing the export puts on `main` names a planning record or "the work computer", and the export and a test refuse a tree that does; 310 lines swept in 53 files.
- [Explore's memory at forty columns](issues/64-explore-memory-at-forty-columns.md): at 1,000,899 rows by 40 columns every step peaks under 1 GB and each whole run under 2 GB, one Pair held at a time, and periods' Report weighs 3.93 MB with a Segment's bands cited from their Data packet file.

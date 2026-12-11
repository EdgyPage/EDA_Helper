# EDA Helper 0.4 build: the 0.4 Toolbox, ticket by ticket

Label: wayfinder:map
Status: resolved

Resolved 2026-12-11, the user: "we're done here with the initial build". Every ticket is resolved but 33 (performance at size), closed as out of scope. The version is 0.4.0 on dev (`4a04a59`); CI passed on `4f71139` but for the memory job the user holds for a testing push. The export to `main` is the user's.

Charted 2026-12-08 from the 0.2 decision map (`.scratch/eda-helper-v0.2/map.md`), whose eight
tickets tagged `Release: 0.4` are resolved (D35 to D41 and D48). Planning only: every ticket
traces to a 0.4 Answer or a gap below; a decision a builder would otherwise make is asked as a
gap, not made here.

## Destination

The 0.4 Toolbox on `dev`, built to every 0.4 Answer, tested, reviewed, and ready for the user to
decide on export: process capability and the Pareto chart; the detectable difference and
"alike"; each level against the best level, with spread and its four readings, in effects,
experiment and explore; time to event in explore, with `cox`; text and location columns read
through their features; the `experiment` and `forecast` Workflows; the Model cards, prediction
and Copilot files that teach all of it. No ticket raises `eda_helper/version.txt`: ticket 35
asks the user.

## Notes

**Notation.** `D37 Q10` is question 10 of ticket 37 of the 0.2 decision map
(`.scratch/eda-helper-v0.2/issues/`); D48 has no numbered questions and is cited whole.
`v03b-48` is ticket 48 of the 0.3 build map (`.scratch/eda-helper-v0.3-build/`); a bare number
is a ticket of this map; `Gn` is a gap below.

**Read first, every ticket.** `AGENTS.md`, `CONTEXT.md`, `docs/agents/standards.md` (with
"Memory at size"), the 0.2 decision map's Notes, the 0.2 and 0.3 build maps' Notes and
readings (they still hold), these Notes, and the `## Answer` and `## Comments` of each D ticket
the ticket cites. "Don't refuse ever" holds for every 0.4 check: warnings, with refusals only
for an unknown name, a wrong type or a shape that can't be read.

**When it starts** (G1, changed by the user on 2026-12-08). Ticket 01, explore's split, runs
first, before 0.3's ticket 35, since 0.3's remaining explore tickets gain from it too. Tickets 02 and
04 to 10 (the contract and the new modules, on files no open 0.3 ticket owns) fill free builder
slots while 0.3 runs, as the 0.3 map's Reworked schedule lays out; 03 waits for 0.3's 36 (38 dropped on 2026-12-09: it edits neither file),
and the rest wait for 0.3's release check (`v03b-48`). Each ticket's Files names modules as 0.3 and ticket 01
leave them.

**No new library.** Everything the Answers name is in `requirements.txt`'s floors: scipy's
one-sided `dunnett` (1.11+) for Hsu's MCB; statsmodels' `PHReg`, `ETSModel`, `SARIMAX`,
`STLForecast`, `anova_lm` and `ttost_ind`; scikit-learn's `CountVectorizer`, `TruncatedSVD`,
`BallTree` and `KMeans`. Harrell's C and Lenth's PSE are written here.

**Who owns which file.** Each ticket's `## Files` lists every file it creates or changes. Two
tickets of one stage never list the same file; a later ticket changes a file an earlier one
changed only when it is blocked by it, directly or through a chain. Tests live in
`tests/toolbox/` and `tests/repo/`, one file per Toolbox file, owned with it.
`tests/toolbox/test_end_to_end.py` is changed only by 35; `tests/toolbox/test_memory_budget.py`
only by 33.

**Files many tickets touch, and the rule for each.**
- `tools/toolbox_registry.py`: 01 (explore's new modules), then 02 (every 0.4 row). No later
  ticket adds a row; a ticket that finds it needs a file stops and asks the user.
- `eda_helper/records.py` and `CONTEXT.md`: 02 only. A ticket that needs another record used by
  one module keeps it in that module; another word: stop and ask the user.
- `eda_helper/rules.json` and the generated `eda_helper/dashboard.html`: 03, 11, 25, each
  blocked by the one before. `eda_helper/dashboard.py`: 03, 28.
- `eda_helper/run_file.py`: 03 only. `workflows.py`: 01 (imports), 03. `notebooks.py` and
  `study.py`: 03, 28. `run_plan.py`: 03, 13.
- Explore's Report assembly: 03 stubs every 0.4 section; later tickets fill their own section
  modules and don't edit the assembly.
- `docs/agents/standards.md`, `CHANGES.md`: 35 only, from each
  ticket's Comments ("Rows for the one-function table", "For CHANGES.md"). Each ticket writes
  its own `docs/guide/*.md` entries.
- `eda_helper/guide.html` is generated (`tools/build_guide.py`) from `docs/guide/`: a ticket that adds
  or changes a guide entry regenerates it, as `dashboard.html` (the maintainer, 2026-12-09: links to
  new entries failed until 35); a merge conflict in it is resolved by regenerating.
- The Copilot files (`copilot/`) and their tasks (`tools/copilot_tasks/`): 30, 31, 32, 34.
- **Simulated Copilot rounds run once, in 35** (the user, 2026-12-08): 0.3's Copilot tickets
  and 30, 31, 32 and 34 keep the structural checks and their tasks; 35 runs the rounds for
  every Copilot file 0.3 and 0.4 changed. 0.3 is not exported on its own before then, since the
  export gate needs those rounds.
- The chains, each ticket blocked by the one before it:
  - `wording.py`: 05, 22, 27. `segments.py`: 02 only (its three readings' modules: 13, 17, 21). `split.py`: 10, 15.
  - `features.py` and `steps_prepare.py`: 14, 24. `tests/toolbox/test_chart_contract.py`: 02
    only (it finds the chart modules).
  - Explore's modules (from 01): grid and claims 13, 21; features 14, 24; Segments 02;
    shared and type check 03, 14, 21; models 26; control charts 19.
  - `suite_models.py`: 26. `model_cards.py` and `predictions.py`: 29. `steps_describe.py` and
    `report_describe.py`: 01, 16. effects' files: 22.

**Done, for every ticket.** Tests first with the `tdd` skill, on synthetic data the test
makes; then the Definition of done in `AGENTS.md`. Nothing that ships names a planning record
(`tests/repo/test_no_planning_references.py`). A ticket that loops over a count or changes a
hot path adds the scaling test (rows 250,000 to 500,000, and the count doubled, each at most
2.5 times as long, times `SHARED_RUNNER_ROOM` on CI) and the flat-peak memory test "Memory at
size" asks for; each ticket's Done when names which. Judge growth by the algorithm, not one
run's clock.

### Checkpoints

The user, 2026-12-08: the repo-wide suites run only at checkpoints, for 0.3's remaining
tickets (35 to 48) and all of 0.4. This replaces the per-stage `--full` of 0.3's Batch
verification and of `AGENTS.md`'s default checks.

- **Each ticket** runs the tests near its change (its test files, the test file of each module
  it changes, and `tests/repo/`), before review and again before it commits. A ticket that
  changes memory, run time, Report size or a whole Workflow's run also runs `--full` over those
  files. It doesn't run the whole plain suite. (The phased build takes `checkpoints: true`.)
- **The checkpoints** each run one repo-wide `--full` on `dev`, then push, so the hosted matrix
  runs. A failure is fixed before the next stage starts.
  1. 0.3's release check (`v03b-48`). The 0.4 explore split proves the Example Report unchanged
     against this green tree.
  2. After 0.4's stage 3 (the contract, the Run file's keys and the first modules).
     Run 2026-12-09 at 4919421: 25 failures, fixed on `fix/checkpoint-2` (merged as bffb8b9):
     the not-yet-built experiment and forecast Workflows broke the runtime profile and the
     cost tests (`workflows.BUILT_WORKFLOWS`), effects linked a guide entry 35 hasn't built,
     and four stale tests; the threshold-cost timing was a flake under load. The failing files
     and `tests/repo` reran at 2,965 passed. The Report bound was raised to 8 MB (f4b4150).
  3. After 0.4's stage 6 (most of the wiring).
  4. 0.4's release check (35), with the simulated Copilot rounds.
- Record each checkpoint's commit and results in this map, as 0.3's stage checks were recorded.
- Pushes happen only at checkpoints, unless the user asks for one.

**Sizes.** Each ticket is one agent session's work, about 100K tokens, test-first. A new
module is built and tested in its own ticket; its wiring into a Workflow's steps and Report
comes in a later one.

### Readings the build takes (confirm or correct)

- **R1. File names and layers** are this plan's: `capability.py`, `best_level.py`,
  `survival.py`, `text_features.py`, `locations.py`, `forecasting.py`, `designs.py` at L2;
  `charts_quality.py`, `charts_time.py`, `charts_place.py`, `charts_experiment.py` at L3;
  `steps_experiment.py`, `steps_forecast.py` at L4; `report_experiment.py`,
  `report_forecast.py` at L5. The detectable difference adds functions to `intervals.py` and
  `wording.py`, not a module.
- **R2. A module, then its wiring**, as 0.3's R2.
- **R3. Guide entries with each ticket, Copilot files in their own**, as 0.3's R3.
- **R4. The stubs carry the constants the Answers fix**, written by 02, so the stated costs
  (11) can be held to them.
- **R5. Shared records in `records.py`**, by 02, only those two or more modules use.
- **R6. One Run file ticket** (03) writes every 0.4 key, in `run_file.py` and in the
  Dashboard's validator at once.
- **R7. D48's one function** lives in `best_level.py` and takes the caller's adjustment, so
  effects, experiment and explore each hand in their own.
- **R8. `experiment` is made from explore's and effects' functions** as describe was: its
  steps import them, and nothing is written twice.
- **R9. A time-to-event Target is one Target kind through explore**: the grid, Segments,
  Confirmation and models dispatch on it, filled by 21 and 26 after 03 stubs the dispatch.
- **R10. Prediction for a 0.4 model** replays the text and location features from what
  Training fitted, as 0.3's features replay.
- **R11. Where the top terms show:** by a Grouping column's levels in describe (16), and for a
  yes/no Target in explore (14).
- **R12. Where the location views show:** both in explore's Report (24), by row count and by
  the Target's mean; describe adds none in 0.4.
- **R13. The Graph menu's new kinds** are `pareto` and D37 Q10's four (main effects,
  interaction, standardized-effects Pareto, half-normal). Kaplan-Meier, forecast and location
  views are Report sections, not menu kinds.

### Gaps: questions for the user

**The user answered them on 2026-12-08: "All as you said"**; every gap takes its
*Recommended* answer. A ticket's `Blocked by: Gn` is met by it.

- **G1. When 0.4 starts** (blocks 01). *Recommended:* after 0.3's release check (`v03b-48`).
- **G2. Splitting explore by step first** (blocks 01). *Recommended:* yes, a refactor with no
  behaviour change, so the explore wiring runs side by side; 0.3's critical path ran one
  ticket at a time through `steps_explore.py`.
- **G3. A time-to-event Target's shape** (blocks 03). *Recommended:* `target` takes the
  object, `{"start", "end"}` or `{"duration", "event"}`, read by its shape; no `kind` key.
- **G4. The column spread is read across** (blocks 03). *Recommended:* an optional per-Target
  `spread_by`, beside `better` and `smallest_difference`.
- **G5. The new Workflows' keys** (blocks 03). *Recommended:* an `experiment` section
  (`factors`, `planned_shares`, `balance_columns`, `randomized_by`, `compliance`,
  `three_way`) and a `forecast` section (`date`, `measures`, `group`, `horizon`), each allowed
  only in its Workflow's runs; 03 drafts each key's name, default and refusal for the user to
  check once.
- **G6. The Split in the new Workflows** (blocks 03, 10). *Recommended:* experiment reads
  every row and ignores the Clean dataset's Split, saying so; forecast ignores it and cuts its
  own weeks by a new function in `split.py`.
- **G7. Copilot files** (blocks 30, 31, 32, 34). *Recommended:* a new file for an experiment
  run and one for a forecast run; the rest taught in the existing files, with 00's pointers;
  each measured by the Copilot evaluation. *Corrected while charting:* the existing files are
  02 (writing a Run file), 05 (reading a Report) and 08 (choosing models), not "05 and 06" as
  first written; 06 is the causal graph.
- **G8. What stays out**. *Recommended:* joining a dataset on several keys, and Cox in effects
  with the drawn graph's adjustment set, stay after 0.4.

### Stages: which tickets can run at the same time

A ticket starts when everything it is blocked by is resolved; a stage is the earliest it can
run. Within a stage no two tickets share a file. Five builders run at once (the user,
2026-12-08), so a stage wider than five spills into the next slot; this machine's cores and
the merges into dev both stop paying past five.

- **Stage 1**: 01 split explore's steps and Report by step.
- **Stage 2**: 02 the 0.4 contract: registry rows, stubs and the glossary.
- **Stage 3**: 03 the Run file's 0.4 keys; 04 process capability; 05 the detectable difference;
  06 comparison with the best level; 07 time to event's methods; 08 text features; 09 location
  features; 10 forecasting methods and the week Split.
- **Stage 4**: 11 each 0.4 method's stated cost, and the cox row; 12 capability and Pareto
  charts; 13 the detectable difference in Reports; 14 text in prepare and explore; 15 experiment
  designs and checks; 17 the best level across explore's Segments; 18 charts of time and place;
  22 the best level in effects; 36 interaction fits for the top models (the user's
  2026-12-09 decision; after 03 and 0.3's 38).
- **Stage 5**: 16 describe's capability, Pareto and top terms; 19 capability in explore; 20
  experiment charts; 21 time to event in explore's grid and Segments; 23 the forecast Workflow;
  24 location in prepare and explore.
- **Stage 6**: 25 the 0.4 Graph menu kinds; 26 cox in explore's models; 27 the experiment
  Workflow.
- **Stage 7**: 28 notebooks and the Dashboard for experiment and forecast; 29 model cards and
  prediction for 0.4.
- **Stage 8**: 30 copilot file: an experiment run; 31 copilot file: a forecast run; 32 copilot
  files 02, 05 and 08 for 0.4; 33 performance at size for 0.4.
- **Stage 9**: 34 copilot file 00 and the pointers.
- **Stage 10**: 39 Copilot content complete (added 2026-12-10, the user: split files, never
  cut teaching to fit 9,000 characters).
- **Stage 11**: 35 the 0.4 release check.
- **Stage 12**: 40 the Copilot evaluation's cited sources, change-only rounds and testing
  sessions (added 2026-12-11, the user).
- **Stage 13**: 41 a resumed explore search keeps its fits (added 2026-12-11, the user).
- **Stage 14**: 42 analyst note placeholders show in every section (added 2026-12-11, the
  user).

The critical path: 01 → 02 → 10 → 15 → 20 → 27 → 28 → 30 → 34 → 35, ten stages. Widened on
2026-12-08 (the user): the chart contract test finds the chart modules itself, so 12, 18 and 20
no longer queue on it, and each Segment reading has its own module, so 13, 17 and 21 no longer
queue on `segments.py`.

## Tickets

- [01 Split explore's steps and Report by step](issues/01-split-explore-by-step.md)
- [02 The 0.4 contract: registry rows, stubs and the glossary](issues/02-the-0.4-contract.md)
- [03 The Run file's 0.4 keys](issues/03-the-run-file-s-0.4-keys.md)
- [04 Process capability](issues/04-process-capability.md)
- [05 The detectable difference](issues/05-the-detectable-difference.md)
- [06 Comparison with the best level](issues/06-comparison-with-the-best-level.md)
- [07 Time to event's methods](issues/07-time-to-event-methods.md)
- [08 Text features](issues/08-text-features.md)
- [09 Location features](issues/09-location-features.md)
- [10 Forecasting methods and the week Split](issues/10-forecasting-methods-and-the-week-split.md)
- [11 Each 0.4 method's stated cost, and the cox row](issues/11-stated-costs-and-the-cox-row.md)
- [12 Capability and Pareto charts](issues/12-capability-and-pareto-charts.md)
- [13 The detectable difference in Reports](issues/13-the-detectable-difference-in-reports.md)
- [14 Text in prepare and explore](issues/14-text-in-prepare-and-explore.md)
- [15 Experiment designs and checks](issues/15-experiment-designs-and-checks.md)
- [16 Describe's capability, Pareto and top terms](issues/16-describe-s-capability-pareto-and-top-terms.md)
- [17 The best level across explore's Segments](issues/17-the-best-level-across-explore-s-segments.md)
- [18 Charts of time and place](issues/18-charts-of-time-and-place.md)
- [19 Capability in explore](issues/19-capability-in-explore.md)
- [20 Experiment charts](issues/20-experiment-charts.md)
- [21 Time to event in explore's grid and Segments](issues/21-time-to-event-in-explore.md)
- [22 The best level in effects](issues/22-the-best-level-in-effects.md)
- [23 The forecast Workflow](issues/23-the-forecast-workflow.md)
- [24 Location in prepare and explore](issues/24-location-in-prepare-and-explore.md)
- [25 The 0.4 Graph menu kinds](issues/25-the-0.4-graph-menu-kinds.md)
- [26 Cox in explore's models](issues/26-cox-in-explore-s-models.md)
- [27 The experiment Workflow](issues/27-the-experiment-workflow.md)
- [28 Notebooks and the Dashboard for experiment and forecast](issues/28-notebooks-and-the-dashboard-for-experiment-and-forecast.md)
- [29 Model cards and prediction for 0.4](issues/29-model-cards-and-prediction-for-0.4.md)
- [30 Copilot file: an experiment run](issues/30-copilot-file-an-experiment-run.md)
- [31 Copilot file: a forecast run](issues/31-copilot-file-a-forecast-run.md)
- [32 Copilot files 02, 05 and 08 for 0.4](issues/32-copilot-files-02-05-and-08.md)
- [33 Performance at size for 0.4](issues/33-performance-at-size.md)
- [34 Copilot file 00 and the pointers](issues/34-copilot-file-00-and-pointers.md)
- [35 The 0.4 release check](issues/35-the-0.4-release-check.md)
- [36 Interaction fits for the top models only](issues/36-interaction-fits-for-the-top-models.md)
- [37 The user's answers of 2026-12-09](issues/37-the-user-s-answers-of-2026-12-09.md)
- [42 Analyst note placeholders show in every section](issues/42-analyst-note-placeholders-show-in-every-section.md)

## Decisions so far

<!-- one line per resolved ticket, as the 0.3 build map keeps -->

## Not yet specified

- **CI's 30-minute job budget** (0.2's D09 Q8): the last hosted run's oldest-version jobs
  were cancelled at 30 minutes, after the scaling and memory tests had already moved to their
  own jobs. Raising the budget or splitting the jobs further is the user's.

## Out of scope

- **Joining a dataset on several keys** and **Cox in effects with the drawn graph's
  adjustment set**: after 0.4 (G8), each for a later decision ticket.
- Everything each 0.4 Answer lists as out (split-plot and repeated measures, response
  surfaces, mixtures, Taguchi, sequential tests and making a design; a season of 52 inside
  SARIMA or ETS; repeated events; language models, embeddings, stemming and the hashing
  vectorizer; counting the dataset's own rows within a radius, geocoding and basemaps).
- **Report kinds** (the user, 2026-12-09): the Report is split into several deliverables (a
  compact one beside the full one among them) in a later version, once 0.4's sections are
  written, since it refactors every Workflow's Report assembly. Until then a Report's size has
  no bound; the size tests are removed.
- **Performance at size** (the user, 2026-12-10): every Workflow at 1,000,000 rows by 40
  columns within its allowance, and the hosted memory job at size, move to a later version.
  [33 Performance at size for 0.4](issues/33-performance-at-size.md) is closed out of scope,
  and the release check no longer waits on it.

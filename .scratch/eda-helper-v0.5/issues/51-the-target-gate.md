# 51: The Target gate: a Target with no relation to its Predictors is said so, not modelled

Type: task
Status: resolved
Blocked by: 27, 50, 70

## What to build

[D25](../decisions.md#d25---a-funnel-that-only-removes-and-a-shuffle-test-for-noise), round
0, as [27](27-verifying-the-noise-funnel.md) verified it
([findings](../research/27-noise-funnel.md), part 1). A **result change**
([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): a Target the gate refuses
gets no searched models, so its leaderboard, pick and Report pages change. It is stated where
the result is read and in `CHANGES.md`, and it opens the version item for 0.5.0 (D01).

Before explore's search, on each Target, one call of 50's shuffle test:

- **The statistic:** the baseline's Validation loss less the smaller of two stand-ins'
  Validation losses: a linear least-squares fit (one-hot, standardized, fitted on Training)
  and kNN at 25 neighbours on the same design. The loss is the median absolute error for a
  number Target and the Brier score for a class Target, as the leaderboard reads them.
- **The copies:** B = 99 shuffles of the Training Target, from the run's seed. Each copy
  re-reads the linear fit's pseudo-inverse and kNN's neighbour table: 2 fits a Target, then
  B matrix products and B re-averagings, never a refit.
- **The decision:** p <= 0.05 keeps the Target. Otherwise the Target is refused: no searched
  model is fitted for it. Keep the Target in the record with its p. For example, "The search
  stopped for X. The two models did not show clear predictive evidence on Validation.
  In 99 shuffles from seed S, N did at least as well (p = ...)." Follow D34 below.
- Both stand-ins are needed: on the interaction-only scenario `e_clear` the linear fit alone
  keeps 1 of 60 samples, kNN alone 60 of 60.
- The Run file's `rounds` rule (53) turns it off with `off`.

What 27 measured (1,820 gate decisions, 20 seeds at 2k, 5k and 20k rows):

- False keeps on five pure-noise Targets (number and class, mixed and wide designs, the
  orders data with a shuffled Target): 68/1,100 = 0.062 (0.049 to 0.078). Each source's
  interval holds 0.05; the test is exact, so this is chance.
- Power: every planted scenario with a clear relation, and both orders Targets, kept 20 of
  20 at every size. The weak planted signals are missed at 2k rows (strength 0.10: 0 of 20;
  0.20: 2; 0.35: 4) and found with rows (0.35: 20 of 20 at 20k).
- **The gate never refused a Target where any of today's default models beat the baseline
  by its paired Validation interval:** of 240 samples of the weak planted signals and
  `p_num` (20 seeds at 2k, 5k and 20k rows), a default model beat the baseline in 54, and
  the gate kept all 54 (refusals 0/54, 0.00 to 0.07). The gate also kept 41 weak Targets
  where no default model beat the baseline: it is the more sensitive of the two.
- Cost: 2 fits and 99 re-scorings a Target. B = 19 or 49 would change 3.2% and 1.8% of
  decisions, almost all on noise near the line.

**D34:** Give the baseline and both stand-ins' Validation scores with the measure, the
shuffle result and a pointer to `rounds: off`. Explain that these checks can miss a
relationship. Do not claim to have ruled out every possible model.

## Files

- `eda_helper/steps_explore.py` (or the search's entry in `steps_explore_models.py`): the
  gate before the search, its record and its Report sentence.
- Call `target_gate.target_gate_of` in `eda_helper/target_gate.py` (70), which holds the
  statistic, the copies, the decision and the sentences (`TargetGate.sentences`). Give it the
  design with every missing cell filled and the Training rows' Units. It scales the design itself.
- The Explore Run file rule, its checks and settings, the Run plan, Dashboard
  and generated files and their tests. Share the one setting with 53.
- The Run summary and Report writers for the refusal sentence.
- `tests/toolbox/test_steps_explore_search.py`: a seeded noise Target is refused, a planted
  relation is kept, a run repeats exactly.
- `CHANGES.md` (the line below), and this ticket. 70 wrote the Statistics guide entry `target-gate`:
  link to it, and change it only if the behaviour here differs.

## Done when

- The tests pass. The byte check runs against this ticket's base: each Workflow whose
  Targets all pass the gate is byte-equal but for the gate's sentence; each difference is a
  refused Target, and the ticket lists them.
- `CHANGES.md` carries the line below; the version item for 0.5.0 is opened for the user.
- The beginner reader has read the refusal's wording, and its report is linked here.

`CHANGES.md` line:

- **Explore checks for a predictive signal before searching.** It compares two simple models
  with a baseline and repeats the comparison on shuffled data. When the evidence is weak,
  Explore shows the scores and skips the search for that Target. A weak relationship can
  go undetected. Set `rounds` to `off` to search without this check.

## Comments

- The gate uses the scores in 27's `gate.py`. The class check uses the Brier
  score summed across classes then averaged over Validation rows. The actual
  yes/no Leaderboard ranks by AUC. Do not conflate the two. The baseline is
  the Training median or Training class shares. Use the same Training design
  with an intercept for least squares and without it for kNN. Check that
  numeric, integer, boolean, ordered and unordered cases agree with simple
  direct calculations, including clipping class estimates as in 27.
- Shuffle Training only, keeping whole Units with 50. Count ties. Bound the
  copies of the Validation predictions and neighbour gathers as well as the
  shuffled Targets. Reuse the pseudo-inverse and neighbour indices. Make a
  missing comparison explicit where the check cannot run. Leave the usual
  search available then. No Confirmation scores enter the check. Honour
  explicit selections and keep plain fits separate from search results.
- Use `rounds` once in Explore's suite settings. For this intermediate
  ticket provide `off` and `gate`. Add `one` and `shrink` in 53, which
  sets the final default (`one`, D33). Keep old Run files readable. D30
  has already set 0.5.0. D34 governs the Report. Include tests for disabled,
  unavailable, passing and stopped searches, their saved records and links.

- 2026-12-22, maintainer: [70](70-the-target-gate-module.md) builds `target_gate.py`, its tests and its guide entry. This ticket keeps the rest.
- 2026-12-22, from 70's review: the guide entry `target-gate` already says the search stops and that `rounds: off` skips the check, which is true only once this ticket lands. Export no `main` that holds 70 without this ticket.
- 2026-12-22, from 70's review: past 15 design columns scikit-learn's neighbour search compares every Validation row with every Training row, so its time grows with the square of the rows. 70's Comments hold the timings. 27 measured the gate on every row up to 20,000 and no cap is set; weigh one here if large runs need it, since a cap changes the statistic.
- 2026-12-22, from 70's beginner reader: when the gate is wired in, say in the stopped sentence and the guide entry what else `rounds: off` changes; open the entry's "When the Toolbox runs or proposes it" with the Workflow and the step; link the entry where the sentences are shown; and give a number Target's unit beside its median absolute error.

- 2026-12-22, maintainer, from 70 ([its reader](../reports/70-beginner-reader.md)). The passed
  sentence says that about 1 Target in 20 with no relation also passes. The guide entry says the
  two tries earn no advantage only where the rows, or their Units, can be swapped, which rows
  that follow their neighbours in time can't be. No `main` is exported with 70 and without 51.
- The byte check now includes an explore run with the guided search on, so it shows what the gate
  changes there.

- 2026-12-22, maintainer. Built beside 60. In `steps_explore_models.py` change only the entry to
  each Target's search and what saves the gate. Leave `search.py`, the stages' scoring and the
  search stages table alone. The `rounds` rule has two values here, `off` and `gate`, with
  `gate` the default. 53 adds `one` and `shrink` and moves the default.
- 2026-12-22, tests phase. The gate's tests are in `test_steps_explore_search.py` (section "The
  Target gate"), through the models step: `suite.rounds` "gate" or "off", and the record
  `profile:target-gate-<target>`, whose data holds `TargetGate`'s fields (none where `rounds` or
  `search` is "off"). A refused Target has no search path, and a model in `suite.pin` is still
  fitted for it. The Run summary's caption names each stopped Target. `test_report_explore.py`
  reads the sentences, the Target's unit and the guide link in Model selection;
  `test_run_file.py`, `test_workflows.py`, `test_run_plan.py`, `test_dashboard.py` and
  `test_dashboard_graph_and_plan.py` read the rule (after `search` in the suite), and
  `test_target_gate.py` the passed sentence's "1 Target in 20", which 70's code doesn't say yet
  though the note above says it does, and the guide entry's opening.
- 2026-12-22, implement phase. Built the gate at the entry to each Target's search
  (`steps_explore_models._target_gate_of`), its record, its sentences in Model selection and, for a
  stopped Target, in the Run summary's caption, and `suite.rounds` in the Run file, Run plan and
  Dashboard. Choices left open: it reads kNN's own design (a category's first level left out) of
  every Predictor offered; it has no row cap; it doesn't look where every model is pinned; and a
  stopped Target's pinned model that can't be scored is named among the model warnings.
- 2026-12-22, open, a test: `test_a_planted_relation_passes_the_gate_and_is_searched` fails on its
  helper `was_searched`, and fails the same way with `rounds` "off". The gate passes the Target
  (p = 0.01) and the search runs, but its only candidate is the plain `ols` fit, which adds no
  row to the leaderboard, so "searched fits and their path come together" isn't true of a search.
- 2026-12-22, open, for the maintainer: the gate can stop a strong relation where every Unit holds
  the same rows as the others, as a balanced repeated design does, since swapping whole Units then
  changes almost nothing. `interaction_study` shows it: baseline 10.08, nearest-neighbour 0.28,
  p = 0.41. 27's samples didn't include this design as far as this ticket says.
- 2026-12-22, routine edits outside Files: `docs/workflows.md`, `dashboard.html` and `guide.html`
  regenerated; `docs/guide/guided-search.md`, `notebooks.py` and `run.py` say or pass on the rule;
  `test_dashboard.py`'s Run file hashes, which the page's script gave again in Node 22; and
  `test_steps_explore_search.py`'s older search tests, which use `ungated_interaction_study`.
- 2026-12-22, fix phase. Closes the open test note above:
  `test_a_planted_relation_passes_the_gate_and_is_searched` was wrong to need a searched row on
  the leaderboard, since a best candidate that is the plain fit adds none (`_searched_fits_of`,
  unchanged here). It now reads the search's path: candidates tried and stages scored.
- 2026-12-22, review fixes. Renamed `said`, `recorded` and `unshown`; `_drop_refused_candidates`
  now only drops and returns its sentences, and its caller chooses the path or the warnings;
  `run_file.py` no longer says there is no signal. The stopped sentence and the guide entry now
  name the relation every Unit repeats (`interaction_study`, above), and the Run summary's caption
  names the guide entry in words, since captions are shown as plain text; Model selection keeps
  the link. `guide.html` rebuilt.
- 2026-12-22, review findings declined. `period_tests.one_in_text`: it writes "1 in 20", and the
  sentence counts Targets, "1 Target in 20", which its test holds. `_design_of` stays private:
  this file already imports its siblings' private names, and `suite_models.py` isn't in Files. One
  `_with_search` keeps the pinned path: a second function would repeat its fitting and saving.
  The gate skipped where every model is pinned stays: there is no search to stop.
- 2026-12-22, for the finish phase, not done here: the byte check with its list of refused
  Targets, and the beginner reader's report. The version item is moot: `version.txt` already says
  0.5.0 (D30).
- 2026-12-22, the step's cost, for `_target_gate_of` with its design (5 measures and a 40-level
  category, 44 columns; a third as many Validation rows; numeric Target; 24 logical cores). At
  20,000, 40,000, 80,000 and 160,000 Training rows: the faster of two runs took 1.45, 4.72, 16.2
  and 67.6 s, and the traced peak was 73, 127, 231 and 351 million bytes. Work: one solve, one
  neighbour search over every Validation and Training row pair, and 99 re-scorings. So past 15
  columns time grows about 4 times as the rows double. 24 to 48 levels at 20,000 rows took 1.17
  times as long; a category has at most 50 levels, the rest pooled. Two scaling tests in
  `test_target_gate.py` hold the levels' time and the rows' peak: run them with
  `pytest tests/toolbox/test_target_gate.py --full -m scaling -n 0 -rP -k step_s`.
- 2026-12-22, open, for the maintainer: projected, not measured, from those timings, 600,000
  Training and 200,000 Validation rows would take about 16 minutes a Target on this machine and
  peak near 1 GB. The kNN model itself reads at most 20,000 Training rows. The gate has no cap,
  as 27 measured it only up to 20,000; a cap at that size would change the statistic above it.
- 2026-12-23, wording phase. [The beginner reader's report](../reports/51-beginner-reader.md), saved
  as given but for its worktree path, written with `<user folder>`. Fixed: stops 4, 5, 7, 9, 11 and
  13; of stop 1, the repeated relation and "Unit"; of 2, what a stopped Target keeps; of 6, what the
  Brier score is; of 12, "can't be". Left for the user: the name `rounds` (3), the heading "The
  search's path" over a stopped Target (8), the evidence in the Run summary's caption (10), the sign
  of a wrongly stopped strong relation in the Report (1), what to do with time-ordered rows (12) and
  the three claims the report lists. Left undone, outside Files: the Copilot files (14).
  `guide.html` rebuilt.
- 2026-12-23, fix phase, a routine edit outside Files: `test_steps_explore.py`'s test of each
  sitting's fit and search lines sets `rounds` to "off". The example draws `priority` at random, so
  the gate rightly stops its search.
- 2026-12-23, finish phase. The build is `87a0238`. The byte check of `12b7e4a` against `87a0238`
  ([result](../../byte-check/12b7e4a-87a0238.md)) differs in 194 of 3044 files, as a result change
  should. One Target was refused: `priority`, in the searched explore run, which the example draws
  at random. Every file of one Target's results that differs is `priority`'s. `late` and
  `order_value` pass, and gain only their `target-gate` record. The run's shared files (the Report
  pages, overview, Run summary, notebook and records) also differ; the check shows only each file's
  first difference. The other Workflows, and explore with the search off, differ only in the new
  `rounds` setting: `run.json`, the Dashboard's copy of it and, for explore, the notebook's line.
- 2026-12-23, open, outside Files: `tools/byte_check.py check` wrote its result, then stopped with
  a `UnicodeEncodeError` printing a minus sign to a cp1252 output, so its exit code was no verdict.

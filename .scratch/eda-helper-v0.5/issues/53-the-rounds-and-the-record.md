# 53: Explore's rounds, their Run file rule, and the record of every Predictor removed

Type: task
Status: resolved
Blocked by: 27, 51, 52, 73, 76

## What to build

[D25](../decisions.md#d25---a-funnel-that-only-removes-and-a-shuffle-test-for-noise) and
[D27](../decisions.md#d27---removals-shorten-prediction-lists-the-record-keeps-every-predictor),
as [27](27-verifying-the-noise-funnel.md) verified them
([findings](../research/27-noise-funnel.md), part 3). A **result change**
([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): models that don't beat the
baseline get no importance intervals, prediction lists can shorten, and picks can move. It
is stated where the result is read and in `CHANGES.md`, and it opens the version item for
0.5.0 (D01).

Explore's search on each Target, after the gate (51), in rounds that only remove:

- **Round 1, the lists:** "full", "pruned", "elastic_net" and 52's screen options,
  deduplicated.
- **Round 2, the fits:** every model on every list, scored on Validation (the search as
  today, with 60's rule at the predictors stage).
- **Round 3, the models:** a model whose paired Validation interval against the baseline
  (baseline loss less the model's, on its best list) doesn't lie wholly above 0 is dropped:
  it is still shown on the leaderboard, with the reason, but gets no importance intervals
  and no Segment tables.
- **Round 4, the prediction lists (D27):** a Predictor whose importance interval holds 0 (low
  end <= 0) in every surviving model's best fit, **and that no screen kept**, leaves the
  prediction lists; back to round 2 on the shorter lists. The rounds stop when one removes
  nothing, or after 3 cycles. Without the "no screen kept" protection, 27 measured round 4
  losing planted Leads (every Lead kept in 0.72 of samples, below D25's 90%).
- **The record (D27):** a removed Predictor never leaves the record. Each Predictor that a
  round leaves out of the pick's list gets one class and its evidence, in the Report:
  - **noise:** no association with the Target on its own (the grid's test and mutual
    information's shuffle test both above their BH line) and no model relies on it;
  - **redundant, with which:** associated on its own, and a Predictor the pick reads
    correlates with it at |r| >= 0.8 (its near-copy is named, with r);
  - **interaction-only, with which:** no association on its own, and 50's shuffle test on
    its largest interaction information I(y; X, Y) - I(y; X) - I(y; Y) over every partner
    Y (quartile bins of the Training rows; at least 99 shuffles of X alone, the Target and every
    partner kept) gives p <= 0.05, BH over the Target's family; its partner is the Y that
    gives the largest value (named, with the value and p). Not the models' importance: that
    rule found the planted pair in 6 of 20. The raw test found it in 240 of 240 before BH.
    Use 50's `copies_for_family` for the Target's family of tests, so even a single
    discovery can reach the smallest BH cutoff. Check this on more than five Predictors;
  - **uncertain:** associated on its own, no near-copy kept, and not needed by the pick.
- **The Run file rule `rounds`:** `off` (today's single pass, no gate), `gate` (round 0
  only), `one` (rounds 0 to 3, one cycle: no round 4), `shrink` (rounds 0 to 4, at most
  `cap` cycles, 3 by default). A run repeats exactly from its seed at every level.
- **The Report section "What explore ruled out":** per Target, the gate's p; the models
  round 3 dropped and their intervals; each round's lists and sizes; every Predictor left
  out of the pick's list with its class and evidence.
- **D36:** One table per Target in Model selection, including kept Predictors. Distinguish
  association, contribution beyond other Predictors and model reliance. Link each to the
  supporting evidence. Never assign a list's gain to all its members. When evidence is
  missing, state what was unavailable. Do not infer noise from a missing measurement.

What 27 measured on a faithful, simplified mirror (planted scenarios, a near-copy pair, an
interaction-only pair, pure-noise Targets, and the orders data; 232 samples at 2k, 5k and
20k rows), against today's single pass:

| Level | Pick no worse on Confirmation (paired) | Every planted Lead kept in the pick's list | Importance intervals saved | Fits |
|---|---|---|---|---|
| `one` | 229/232 = 0.99 (0.96 to 1.00) | 121/126 = 0.96 (0.91 to 0.98) | 81% | 2,892 against 1,768 |
| `shrink` (round 4 protected) | 226/232 = 0.97 (0.94 to 0.99) | 116/126 = 0.92 (0.86 to 0.96) | 70% | 3,812 |
| round 4 unprotected (D25 as written) | 222/232 = 0.96 (0.92 to 0.98) | **91/126 = 0.72 (0.64 to 0.79)** | 71% | 4,202 |

`shrink`'s lists are shorter: the mixed design's pick reads a median 6 Predictors against
today's 21. On the three pure-noise Targets the funnel refuses at the gate or round 3 in 57 of
60 samples (`one`: 60 of 60), where today picks a non-baseline model in 48; spurious Leads (noise Predictors with
importance above 0 in the pick) fell from 14 to 2.

The record, on 160 samples of the protected rounds (findings, "The AutoML measurements"):

- Every planted Predictor was in the record, removed or not, in 160 of 160.
- A planted near-copy (a Celsius and Fahrenheit pair, or a 0.97 duplicate) was left out of
  the prediction list in 43 of 80 pairs, and classed redundant with its partner named in 43
  of 43.
- Noise Predictors left out were classed noise in 947 of 967 (with the interaction test,
  interaction-only in 0.044 of them, its stated rate).
- The interaction-only pair, with the test above, was classed interaction-only with the
  right partner in 19 of the 20 times it was left out.
- Relevant Predictors the pick does without, with no near-copy in it, are *uncertain*: 60 of
  156.

Whether each model keeps its own list is 56's.

**D33:** Default to `one`, including for a Run file without the setting. State the level in
the Run plan. Keep `shrink` available when shorter lists matter more to the analyst.

## Files

- `eda_helper/steps_explore.py` and `eda_helper/steps_explore_models.py`: the rounds, the
  rule, round 3's drop and round 4's shortening.
- `eda_helper/predictor_record.py` is 76's: call `predictor_record_of` with the grid's and mutual
  information's screens (52), the pick's list, the paired list comparisons and each model's
  importance. What is left here is handing it those and showing its record. Hand it only the models
  whose importance this ticket means to judge by: one that read a Predictor with no measured
  importance makes that Predictor uncertain, never noise. Round 3's dropped models get no
  importance intervals, so leave them out.
- The Run file's `rounds` rule and its check, Run plan, Dashboard and generated settings,
  the Model selection section, its table and links, and their tests. Coordinate the rule
  with 51 so a single setting controls the gate.
- `tests/toolbox/test_steps_explore_search.py`: every Predictor of the design is in the record at
  every level; `off` is byte-equal to today. The classes' own tests are 76's, in
  `tests/toolbox/test_predictor_record.py`.
- `CHANGES.md` (the line below) and this ticket. The Statistics guide entries "interaction
  information" and "redundant Predictor" are 76's.

## Done when

- The tests pass. The byte check runs against this ticket's base at `rounds: off` and shows
  every Workflow byte-equal; at the default level each difference is listed here.
- `CHANGES.md` carries the line below; the version item for 0.5.0 is opened for the user.
- The beginner reader has read the Report section, and its report is linked here.

`CHANGES.md` line:

- **Explore rules things out, and says why.** Explore now works in rounds that only remove:
  a Target with no relation, models no better than the median, and (at `rounds: shrink`)
  Predictors no model needs. Nothing leaves the Report: each Predictor left out of the
  chosen model is marked noise, redundant (with its near-copy), interaction-only (with its
  partner) or uncertain, with the evidence. Importance intervals are computed only for
  models that beat the median, which saves most of their time.

## Comments

- 2026-12-23, maintainer. 51's reader took the Run file's `rounds` for successive halving's rounds.
  When this ticket gives the rule its four values, say in the Dashboard, the Run plan and the
  guide that it is the search's rounds, and name halving's "halving rounds" beside it.

- 2026-12-23, maintainer: [76](76-the-predictor-record-module.md) builds `predictor_record.py`, its
  tests and its guide entries. This ticket keeps the rounds, the Run file's rule and the Report's
  section and table.
- 2026-12-23, maintainer: the default byte check's searched run is at `one` once this lands. Also run
  it at `rounds: off` and `gate` against the base, as Done when asks. `gate` keeps kNN's check (54);
  `off` skips it.
- 2026-12-23, from 76: the interaction test's cost is bounded in 76's module, so nothing is left to
  bound here. It reads at most 20,000 Training rows (a stated sample, whole Units kept together),
  and one matrix product counts a block of copies against every partner. With 40 of 50 number
  Predictors left out (799 copies each) it took 118 to 129 s on one core at the sample's size,
  measured once at 20,000 and once at 1,000,000 Training rows. The record's `most_information` is
  the scale to show beside each interaction information.
- 2026-12-23, maintainer. Built beside 78, which owns `run.py`, `workflows.py` and `checkpoints.py`:
  leave them alone unless a round needs its own saved piece, and say so here if it does. A row-loop
  test (`tests/repo/test_row_loops.py`) refuses a Python loop over rows.
- The record goes in the Report as one table a Target, collapsed past the length every long table
  collapses at, with its classes counted in a sentence above it.
- Tests phase. The seams: `steps_explore_models.models` (`test_steps_explore_search.py`, the
  section "The search's rounds"), `report_explore.model_selection` (`test_report_explore.py`, from
  `test_the_report_gives_every_predictor_s_class_...`), the Run file's check, the Search plan's
  caption, the Dashboard's field and the "Guided search" guide entry. Each new test fails for its
  missing behaviour but those that hold what `off`, `gate` or an unsearched run already do. Pinned:
  - Two new Artifacts a searched Target, `profile:ruled-out` and `table:predictor-record`, whose
    fields a comment above `RULED_OUT` lists. The record is there at `gate`, `one` and `shrink`, also
    for a Target the gate stopped. `off`, which stays byte-equal, and `suite.search` "off" have
    neither.
  - Round 3 compares each model's best fit, plain or searched, and drops the model's every fit. A
    dropped fit keeps its score on the leaderboard but has no `slot`, with the reason in `refusal`,
    so the baseline is the pick where none beats it. It also reads the plain fits of a Target the
    gate stopped.
  - Round 4 reads its own cycle's fits. Only 52's four screens protect a Predictor, by `kept` (before
    VIF pruning): elastic net's list isn't a screen. The last cycle removes nothing.
- Tests phase, not settled: whether at `shrink` the plain "full" fit, which stays on the
  leaderboard, can be the pick and so read a Predictor round 4 removed; and how `cap` is given. The
  rule has four values, so the tests hold the default of 3 alone.
- Tests phase, edits to older tests: `screen_giving`'s evidence has its columns, since the record
  reads them; `test_a_noise_target_gets_only_its_plain_fits_...` runs at `gate` and
  `test_a_refused_fit_is_explained_...` at `off`. The Run file hashes in `test_dashboard.py` change
  with the default, and no test holds `notebooks.py`'s and Copilot file 08's words on `rounds`.
- Tests phase, the byte check: `gate` can't be byte-equal to the base, since it gains the record;
  only `off` can. The leaderboard at `gate` is held equal to `off`'s where the gate passes.
- Implement phase. The rounds are the section "The search's rounds" of `steps_explore_models.py`, and
  the Report's one section "What explore ruled out", headed by Target, is in
  `report_explore_pruning.py` (a module of its own needs a line in `tools/toolbox_registry.py`).
  Choices the ticket left open:
  - At `shrink`, a fit that reads a Predictor round 4 removed, the plain "full" fit among them, keeps
    its score but has no rank, so it can't be the pick. 27's mirror judged the shorter lists' fits
    alone. The best plain fit checked on Confirmation is then often the baseline.
  - The cap of 3 is `run_file.SHRINK_CYCLES`, not a Run file setting.
  - Later cycles search only the surviving models. A pinned model's list is shortened too. A
    Predictor the best fit doesn't read isn't needed by it; one an interaction needs is kept; one
    whose interval couldn't be measured is kept.
  - A ruled-out fit isn't saved and the later steps leave it out (`setup["ruled_out"]`).
  - The record judges reliance by each surviving model's best fit. For a Target the gate stopped, the
    grid's and mutual information's screens run for the record alone. Where no model survives, no
    importance is measured, so a Predictor with no relation is uncertain, not noise.
- Implement phase, routine edits: `test_dashboard.py`'s Run file hashes for the new default, each
  checked against the page's own `hashOf` in Node 22; the section count two older search tests
  unpack; `dashboard.html` and `guide.html` regenerated; `docs/guide/guided-search.md` and
  `notebooks.py` say what `rounds` does. The Search plan's caption now names the level at `off` too,
  so the byte check at `off` will show that caption, and the Run file's own `rounds` text.
- Review fixes, made: a replaced cycle's fits are let go before the next cycle fits
  (`_without_replaced_fits`; its test fails without it), and the search's record is passed as itself,
  not in a made-up `setup`. No sentence a user reads numbers a round. The record and its section name
  the class a class Target's model is chosen for, and say that association, contribution and reliance
  cover the whole Target. The section links each kept model's card, and at `shrink` says how the pick
  can move. Each cycle's past-budget warning is shown, and the Run plan says each cycle plans for the
  whole `suite.budget`. `CHANGES.md` says "the baseline" for the ticket's "median", which class
  Targets don't have, and leaves out "saves most of their time", which nothing measured (27 counted
  intervals, not time).
- Review fixes, the work the rounds add: one paired bootstrap for each compared model in each cycle,
  one importance for each surviving best fit not measured yet, and at most 3 cycles. The bootstraps,
  measured on 50,000 Validation rows from 4 models to 8, took 2.04 times as long with a flat peak
  (`test_comparing_the_models_with_the_baseline_scales_with_the_models`, run with `--full`).
- Review fixes, found and left: over rows the same comparison of a number Target grows faster than
  the rows, about 2.0 s at 250,000 Validation rows and 7.0 s at 500,000 (one model, the tests' fewer
  resamples). `intervals.resampled_quantiles_of` sorts the same values again for every batch, and
  batches grow with the rows. Every resampled number score had this before the ticket. The fix, to
  sort once before the batches, is in `intervals.py` and `segments.py`, outside Files, so the test
  above doesn't check rows.
- Review fixes, declined: a Lineage entry for round 4. The rounds change no Predictor, only which
  lists fits read, as elastic net's and the screens' lists do with no entry; the record has the
  reason and evidence.
- Review fixes, declined: one budget shared by the cycles. The first cycle would then search less than
  `one` does, and a `shrink` that removes nothing would no longer be `one`'s search.
- Review fixes, declined: fewer comparisons of the level's name, since each asks a different question
  of it; and a module of its own for the rounds, which needs `tools/toolbox_registry.py`, outside
  Files.
- Review fixes, for the user to confirm: the cap of 3 is fixed, not a setting; at `shrink` a fit that
  reads a removed Predictor has no rank; and where no model survives, an unrelated Predictor is
  uncertain, not noise, since D36 says not to infer noise from a missing measurement.
- Review fixes, left to the finish phase: the byte checks and the reader's report. `version.txt` already
  reads 0.5.0, so no version item is needed in `.scratch/drift.md`.
- Wording phase: the beginner reader's report is
  [reports/53-beginner-reader.md](../reports/53-beginner-reader.md) (its absolute path written with
  `<user folder>`, as git holds none). Fixed: a stopped search says the plain fits are still made, and
  "the search's rounds dropped" a model (2, 11); the guide says "how much it rules out", and the
  Report says what its level does and what halving rounds are (3); the record's caption starts with
  the classes, places `in_pick` and `kind` in the Data packet, gives the shuffles once and says "the
  Target" before its name (5); "noise" has its caveat beside the count (6); the lists table names the
  Predictor screens, and "surviving model" is "model the search kept" (8, the Report); the guide says
  what `full` is when searching again (9) and that `shrink` can make 3 times the fits (16); the Run
  plan's budget sentence and "these rounds" (10); links to "Guided search" and "Target gate" (12);
  "version 0.4's" (13); the baseline in `CHANGES.md` (15). `eda_helper/guide.html` is regenerated
  (routine). Left for the user, as they change what a sentence claims or shows: stops 1, 4, 7 and 14,
  "Predictors no model needs", "rules out", and the interaction-only definition.
- Fix phase, one tests-phase expectation was wrong:
  `test_the_report_gives_every_predictor_s_class_...` asked Model selection for
  `href="#target-value-ranked"`, a section of the EDA page, which publishing refuses ("Missing or
  duplicate section"), since only Evidence library links are resolved across pages. The record now
  cites the ranking's table and the search's stages with Citation chips, which work from any page,
  and the test asks for the ranking's chip and for no link to a Target's section.
- Fix phase: the section's tables of the compared models and the lists tried linked
  `packet/profile/ruled-out-<target>.csv`, but that Artifact is saved as JSON, so publishing refused
  an explore Report. They now link the JSON (`report_explore_pruning._ruled_out_table_html`), and
  `test_the_report_names_each_dropped_model_with_its_interval` checks every packet link.
  `test_a_report_with_what_the_rounds_ruled_out_publishes` publishes the section and fails without
  the fix. The notebook tests that found it use slow fixtures, so only a `--full` run runs them; this
  phase may not use it, so they are not rerun yet.
- Finish phase: every review finding above is fixed, declined with its reason or left for the user.
  The byte checks (`off`, `gate` and the default against this ticket's base) are not run yet. They
  read a commit, so they follow this one, and their results, with each difference at the default
  level, are still to be listed here. The slow notebook tests the fix phase names have no recorded
  rerun either.

Rows for the one-function table:

| Task | Function |
|---|---|
| The Predictors a fit reads, those only through an interaction too | `steps_explore_models._columns_read_by` (0.5's 53) |
| A ranking key on some rows, every Unit counted once | `steps_explore_models._loss_on_every_unit` (0.5's 53) |

- 2026-12-23, maintainer, settled at the merge. The cap of 3 cycles is fixed: the results 27 measured
  were at 3. At `shrink` a fit that reads a removed Predictor keeps its score and has no rank. Where
  no model survives, an unrelated Predictor is uncertain. `CHANGES.md` says what was measured and no
  more. 0.5.0 is set, so there is no version item. 79 takes the interval's repeated sort.

- 2026-12-23, maintainer, the byte checks, `7289b23` against `460c8d0`, the searched run at each level:
  - [`off`](../../byte-check/7289b23-460c8d0-off.md): 21 of 3,032 files differ. They are the Run file's
    new default, the notebook's and Dashboards' text, the Search plan's caption and the guide's text.
    No result differs.
  - [`gate`](../../byte-check/7289b23-460c8d0-gate.md): 38 of 3,014. The same, with the new record and
    ruled-out section of each Target. No model, score or rank differs.
  - [The default](../../byte-check/7289b23-460c8d0-default.md), `gate` before and `one` after: 201 of
    3,026. `priority`, which the example draws at random, loses the ranks, importance, Segment
    tables, Leads and winner's checks of its models, none shown better than the baseline. `late` and
    `order_value` gain only their records.

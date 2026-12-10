# The user's answers of 2026-12-09

Type: task
Status: resolved
Blocked by: 21, 23, 26, 27

## What to build

The user answered the 40 open questions the 0.3 and 0.4 build tickets left
(`.scratch/questions-for-the-user.md`), taking every recommendation. This ticket makes the
changes that fall in modules whose tickets are resolved. The answers that fall in an open
ticket's files went to that ticket's Comments instead (26: the Cox family name and guide
entries; 0.3's 35: its packet columns and coverage wording). Numbers below are the questions'.

- **Wording helpers** (Q13): `level_text` prints "95%", not "95.0%"; `number_text` keeps one
  precision per sentence; the paired median sentence of a run comparison carries the Target's
  unit.
- **Run comparisons** (Q10, Q11, Q14): pair models with the same name and Predictors whatever
  their settings, and say so; leave `large_miss_share` out of the pairing; a "less" sentence
  whose interval holds 0 says "about the same".
- **The search** (Q5, Q6, Q15): a searched winner's tuned settings stay on its model card;
  `suite.budget` stays the only bound; where the gain is not confirmed the Report says "no
  difference was shown", with its own sentence where the plain fit is clearly better.
- **The baseline** (Q7): "a model should beat it by more than its interval's width".
- **Capability** (Q16): one rule-1 point is a flag, not "the process shifted"; "benchmark"
  becomes "reference". The other capability sentences stay.
- **The detectable difference** (Q17): the sentence states that TOST runs at 5%.
- **The best level** (Q18, Q19, Q24): no best is named when every Segment ties; one line says
  why "Other" is never named best; the readings' advice says "may"; effects says "tied for
  best" where levels tie.
- **Survival** (Q2, Q12, Q20): the guide says the RMST horizon is fixed; the RMST difference
  and hazard ratio compare the best and worst levels by `better`, warning when the horizon
  passes a group's last day; the overstated words go ("at any moment", RMST without "on
  average", the median as a counted fact).
- **Forecasting** (Q20, Q21): seasonal naive stays the reference; "if the weekly pattern
  continues" goes when no pattern is shown; "adds nothing" and "beat" from one window are
  reworded to what was measured.
- **Experiments** (Q22, Q23, Q38): Lenth's "pass" gets a multiple-comparison note, and the
  Report says randomisation is taken as stated; the 8-level limit and Pareto scaling stay; a
  percent Target's effect is in "percentage points"; each effect's row names the level
  subtracted.
- **Segment intervals** (Q32): `INTERVAL_Z` follows the run's Confidence level, not a fixed
  95%; 10,000 values stays a cap.
- **Smaller claims** (Q25): text-feature Confirmation gets a pass rule in one line; claims true
  only on average say "usually".
- **Statistics guide** (Q26, Q28, Q29, Q30): "Source checked: no" stays; new entries for
  Ljung-Box, the weighted Pareto interval, the place hexbin, the half-normal plot and the
  Pareto of standardized effects, and a pointer from process capability to its chart;
  haversine is Green Belt; the text-feature entry gives the plain odds before the formula and
  drops sentences about wiring not built.
- **Glossary** (Q31): forecast is a Workflow; "Most consistent" reads the raw spread; the
  Factor entry says the change "goes with" the Target, not "causes" it. (`CONTEXT.md` is 02's
  file; the user's answer is the OK a new word needs.)
- **CI** (Q36): split the oldest-version jobs further, so none nears the 30-minute budget.

Kept as built, nothing to do: Q1, Q3, Q4, Q9, Q33, Q37 (until 27 and 28 land). Q35: the
version is 0.4.0 at 0.4's release check, raised by the user's OK there.

## Files

The modules and guide entries the items above name; `CONTEXT.md`; `.github/workflows/dev.yml`;
tests for each.

## Done when

- Each item above holds, each with a test where a test can hold it (a sentence's wording, a
  column's name, a warning's condition).
- The beginner reader has read the changed sentences.
- **The maintainer, before the build (2026-12-10)**:
  - **CI (Q36) is held:** the user reserved every CI setting for a separate testing push on
    2026-12-10. Leave `.github/workflows/dev.yml`, `tools/ci_shards.py` and conftest's
    sharding untouched, and note the item as moved there.
  - **Survival (Q2):** `docs/guide/rmst.md` already says the horizon is fixed at 365 days (dev
    0aa1ab8). Keep that, and add only what Q12 and Q20 ask.
  - **No size or memory-budget work:** performance at size is out of scope (0.4's 33).

## Comments

- Tests phase: new tests, each failing for the missing behaviour: `test_intervals` (`level_text` "95%"), `test_comparing` (`paired_difference_html` says pairing is "whatever their settings", "about the same" where the median interval holds 0, the unit via a new `PairedTarget(measured_in=...)`, one precision in the median sentence), `test_report_explore` (search gain: "no difference was shown", `NOT_CONFIRMED` updated; "the plain fit did better on the Confirmation part"), `test_suite_models` (baseline purpose), `test_capability` (one rule-1 week is a flag; "reference"), `test_wording` (`not_detected_sentence`'s alike clause states 5%), `test_segments_best_level` (no "ran best" where all tie), `test_best_level` (one warning on why "Other" is never best), `test_effects_models` ("tied for best"), `test_forecasting` (no "beat", "lower MAE"; no "continues" with no pattern), `test_designs` (`effects` column `subtracted`), `test_charts_experiment` (Lenth note "by chance"; "percentage points"), `test_report_experiment` ("taken as stated"), `test_segments` (`segments_survival` median as an estimate, "on average"), `test_steps_explore` (synthetic time-to-event grid through `predictors_against_targets`: best/worst by `better`, "last day" warning, "on average"), and new `tests/repo/test_guide_and_glossary_wording.py` (guide entries and CONTEXT.md, Q12/Q19/Q20/Q25/Q26/Q28/Q29/Q30/Q31). Not pinned: Q5 (a searched winner's settings already reach its card, `steps_explore_models` `card_rows`), Q6, Q32 (already held by `test_segments_detectable`), Q25's "No row was left out", forecast caption and effective-rows wording, Q30's unbuilt-wiring sentences; Q36 moved to the testing push. `tests/file_seconds.json` not yet measured for the new repo test file.
- Implement phase: built every answered item. `level_words` (and `level_text` through it, a new "percent" form) writes a whole level as "95%" everywhere, judged levels too ("judged at 5%"), so no sentence mixes "95%" and "95.0%"; `text.numbers_text` writes an estimate and its interval at one precision (the paired median sentence, now "about the same" where its interval holds 0, with `PairedTarget.measured_in`). New `wording.ALIKE_JUDGED_AT` (TOST's 5%, also `means_are_alike`'s default), `run_file.better_of` (steps_experiment's private copy removed), `designs` effects column `subtracted` ("" for an interaction), `charts_experiment.PERCENT_UNITS`/`LENTH_NOTE`, `capability.CAPABILITY_BENCHMARK` renamed `CAPABILITY_REFERENCE`. Choice left open: the banned "average" now allows "on average", since Q20 asks the restricted mean to say it; the grid's best/worst by `better` falls back to longest/shortest with no `better`; four new guide entries (ljung-box, place-hexbin, half-normal-plot, pareto-of-standardized-effects) and a `forecast` glossary entry. Routine edits outside Files: `tests/repo/test_toolbox_registry.py` for the renamed constant; level-text expectations ("95.0%" to "95%") in 20 older test files, plus the alike sentence's and the "reference" wording's; regenerated `eda_helper/guide.html` and `dashboard.html`; measured the new repo test into `tests/file_seconds.json`. Left undone: `copilot/05-reading-a-report.md` still shows "95.0% interval" in its example.
- Fix phase: the baseline's purpose shortened to fit 120 characters ("The Training median, class shares or one Kaplan-Meier curve; a model should beat it by more than its interval's width."); `wording`'s banned "no difference" now allows "no difference was shown", the user's Q15 wording; `designs._effects_table`'s dense comprehension moved into `_subtracted_level`. Routine edits outside Files: level-text expectations ("90.0%" to "90%") in `tests/toolbox/test_effects_models.py` and `tests/toolbox/test_graph_data.py`; regenerated `eda_helper/guide.html` and `dashboard.html`.
- Review fixes: `_cox_test_of` binds the proportional-hazards warning before building its list; the log-rank's "chosen as" sentence is decided once in `_log_rank_test_of` and carried on `_TimeToEventTest.chosen`, so `_time_to_event_test_result` no longer takes `better`; `level_against_best_text` names its reference in one if/elif/else; `percent_text(whole_bare=True)` owns writing "95%" and `level_words` no longer patches its output; `numbers_text` renamed `texts_at_one_precision`, its digit check a named `_plain_digits`; `capability._lines_of` builds the "flags N of M weeks" prefix once; `charts_experiment`'s `PERCENT_UNITS`/`LENTH_NOTE` made private and `_units_words` folded into its one caller; `tied =group` spacing fixed.
- Declined: moving `_past_last_day_warnings` onto `survival.Durations` (survival.py is outside Files, and indexing `groups` by `durations.rows` is the module's standing pattern, as `_drawn_levels_of` does); `better` still reaches `_log_rank_test_of`, which is where the best/worst choice is made, once; `LEVEL_FORMS["percent"]` stays, since `level_text` needs the level alone and `level_words` is the one writer of a level; `ALIKE_JUDGED_AT` duplicates nothing (it replaced `intervals`' literal 0.05); Q18's Other note is one warning line in the Report, two sentences long; `copilot/05-reading-a-report.md`'s "95.0% interval" is outside Files, left for the maintainer.
- Wording phase: the beginner reader's report is [reports/37-beginner-reader.md](../reports/37-beginner-reader.md). Fixed: the paired median's "about the same ... as the earlier run's" (was "than"); the RMST entry's opening sentence and, there and in the grid's warning, "read off nothing" now "no Unit of that group is followed past that day"; the grid's "chosen as" sentence says "where fewer (more) days is better", no backticked key; `confidence-level.md`'s "99%" and "judged at 1%"; the fixed 80% power written whole (`wording.not_detected_sentence`, the detectable-difference entry); effects' tied sentence names the difference from the best, and the tied clause reads "one of the levels of <exposure> tied for best"; the Other warning says "the level the others are compared with", not "the reference"; capability's one-week line says "one flagged week", since any rule can flag it; Ljung-Box's opening, its lag rule ("one less than half the weeks") and its fixed 5% bar; the Factor glossary entry; cox's "as one ratio over the time followed"; top-terms' redundant "on the same side". Routine edits outside Files: "80.0%" to "80%" in `tests/toolbox/test_wording.py` and a comment in `tests/toolbox/test_steps_explore.py`; regenerated `eda_helper/guide.html`. Left for the user: the stops that change a claim (listed in the phase's reply).
- Fix phase: `DETECTABLE_CLAUSE` in `tests/toolbox/test_steps_explore.py` now expects "80%" (the wording phase wrote the fixed power whole; routine edit outside Files); the reader's report names the worktree relatively, not by an absolute path; four over-long lines rewrapped for ruff (capability, comparing, effects_models, wording).

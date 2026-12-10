# The user's answers of 2026-12-09

Type: task
Status: open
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

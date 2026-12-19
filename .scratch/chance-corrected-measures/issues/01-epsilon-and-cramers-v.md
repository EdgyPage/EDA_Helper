# 01: Epsilon squared and Cramér's V read as linked by chance alone

Status: resolved
Type: task

## What prompted it

The Toolbox faults ticket (`.scratch/toolbox-faults/issues/01-report-faults.md`, item 2)
corrected eta for chance and centred the share measures' bootstrap intervals. It left two
follow-ups for the user, both of which change what Explore reports:

1. Epsilon squared, Kruskal-Wallis' effect size, isn't corrected for chance. On groups that
   differ by chance alone, can its centred interval leave out 0?
2. Does Cramér's V's percentile bootstrap have eta's resampling bias, sitting above its own
   estimate on many sparse levels?

## The task

Check each one on a planted many-level fixture with no effect. Fix each that holds,
test-first, the way eta was fixed unless the evidence says otherwise. Otherwise, write it off
with its evidence. Say what moved in `CHANGES.md` (0.4.0). Don't raise the version.

## Evidence (no effect, 40 seeded fixtures each, 95%, 2,000 resamples)

| Fixture | Measure | Estimate | Interval | Leaves out 0 | Leaves out its estimate |
|---|---|---|---|---|---|
| 150 groups x 20 rows | epsilon squared, H / (n - 1) | 0.050 | 0.033 to 0.069 | 100% | 0% |
| 150-level x 3-level table, 3,000 rows | Cramér's V, Bergsma (association matrix) | 0.027 | 0.187 to 0.245 | 100% | 100% |
| 150 groups x 20 rows | Cramér's V of Mood's median test (uncorrected) | 0.223 | 0.283 to 0.340 | 100% | 100% |

Both follow-ups hold. A third measure has both faults: Mood's median V
(`effect_sizes.moods_median_cramers_v`) is uncorrected, and its percentile bootstrap sits above
its estimate.

## Decision (the user, 2026-12-18)

The proposal was put to the user. The answer came through the session that started this
one: "Implement your fixes and get them pushed to dev". All three as proposed:

1. Epsilon squared, corrected for chance: `max(0, (H - k + 1) / (n - k))`. This is Tomczak
   and Tomczak's (2014, p. 24) eta squared H, citing B. H. Cohen (2008), checked first-hand.
   The name is "epsilon squared (Kruskal-Wallis), bias-corrected", and its centred interval
   is unchanged.
2. The association matrix's Cramér's V: its table bootstrap is centred on the estimate in
   V squared, kept within 0 to 1, then rooted, as eta's interval is the root of omega
   squared's.
3. Mood's median V: Bergsma's correction on its 2-by-k table, with the same centred root
   interval. The name is "Cramer's V (Mood's median), bias-corrected".

## Why V squared and not V

Chance's share adds in phi squared. Prototype coverage of the population's V, 40 fixtures:

| Fixture | Plain percentile | Centred on V | Centred on V squared |
|---|---|---|---|
| 150x3, no effect | 0% | 52% | 100% |
| 150x3, effect | 0% | 85% | 98% |
| 5x3, 200 rows, effect | 82% | 92% | 100% |
| 4x3, 2,000 rows, effect | 100% | 98% | 98% |

The cost: on the small, well-filled 4x3 table, the interval leaves out 0 in 65% of fixtures,
against 98% before. The proposal said so.

Epsilon squared, corrected, 40 fixtures:
- 150x20, no effect: 0.0026, interval 0 to 0.022. It covers 0 in 100%, against 0% before.
- 150x20, shift 0.3: covers the population's share in 98%, against 0%.
- 4x200, shift 0.5: 95%, against 100%.

Mood's V, corrected and centred:
- 150x20, no effect: 0.031, interval 0 to 0.142, against 0.223 (0.283 to 0.340) before.
- 4x200, shift 0.5: 0.196, against 0.205. It still leaves out 0 in 100%.

## Where they are reported

- Epsilon squared: Explore's test grid, beside Kruskal-Wallis (`suite_tests`).
- Mood's median V: Explore's test grid, beside Mood's median test (`suite_tests`).
- Cramér's V: Describe's and Explore's association matrix (`associations.cramers_v`), and
  Explore's test grid for a category Target (`suite_tests`, chi-square).

## Rows for the one-function table

| Task | The one function |
|---|---|
| Cramér's V with Bergsma's correction | `effect_sizes.bias_corrected_v_of` (moved from `associations._corrected_v_of`) |
| The bootstrap interval of the root of a share, centred in the square | `effect_sizes.centred_root_interval_of` |

## Checks

- Scaling, only the tests of the measures changed, each run alone:
  - `test_epsilon_squared_scales_when_rows_double`: 2.08x (bound 2.5x).
  - `test_epsilon_squared_scales_and_keeps_peak_flat_when_draws_double`: 1.76x.
  - `test_the_mixed_pairs_step_scales_when_rows_double`, where Cramér's V's table bootstrap
    runs: 1.39x.
- `eda_helper/guide.html` is rebuilt with `tools/build_guide.py`. Its docstring says only a
  build map's named tickets rebuild the page. But `standard` holds the shipped page to its
  sources (`test_the_shipped_guide_matches_the_sources_and_their_anchors`), so this ticket
  rebuilds it, as the toolbox-faults ticket did in `8f3d8a2`.
- `standard`, first run: 9,930 passed, 7 skipped, 2 failed.
  - "averages" in `epsilon-squared.md` is banned wording. It now reads "H's mean is about
    k - 1".
  - The guide page didn't match its sources, so it is rebuilt.
- `standard`, after the review answers: 9,932 passed, 7 skipped.

## Review answers

Code review, both axes on Sonnet, against the uncommitted diff.

Standards (no hard violations):
- `_corrected_for_chance(h, groups, rows)` didn't name its value, and its `groups` count
  clashed with the file's `groups` lists. It is now `_epsilon_squared_from_h(h, group_count,
  rows)`.
- "Kelley's epsilon squared of the ranks" was unsourced. It is dropped from the docstring and
  the guide.
- The measure names were spelled in `effect_sizes` and again as `suite_tests` keys. They are
  now `effect_sizes.EPSILON_SQUARED` and `MOODS_MEDIAN_V`, as `ODDS_RATIO` is.
- `moods_median_cramers_v` builds its `Effect` by hand, beside
  `_share_with_bootstrap_interval`. Kept: the two differ in the interval (a plain share
  against the root of one). A builder taking either would be a parameter for one caller.
  `_effect_with_bootstrap_interval` still has its callers (the mean and median differences,
  d and g).
- The `phi²~` derivations in "Going further": kept. They are in the part for readers going
  further, and both carry a worked example.

Spec: no gaps.
- The one-function rows stay in this ticket, as the toolbox-faults ticket's did.
  `docs/agents/standards.md`'s table doesn't carry those rows either.
- Kelley: answered above.

Beginner reader, round 1 (`reports/01-beginner-reader-1.md`):
- Stop 1, "over its most": rewritten as "the square root of a share, as Cramer's V is".
- Stop 2: each mention of eta says "the correlation ratio eta".
- Stop 3: the method reads "percentile bootstrap of the table, centred on the estimate", with
  a comma, so the table isn't what is centred.
- Stop 4: `bootstrap-interval.md` now says centred means moved, not made even on both sides,
  and that an estimate near 0 sits near its interval's low end. "In V squared" stays in the
  guide and out of the Report's method line, which keeps the wording dev already uses for
  omega and epsilon squared. For the user: whether "centred" should change everywhere.
- Stop 5, "bias-corrected": kept. Dev already names "Cramér's V, bias-corrected" and
  "correlation ratio eta, bias-corrected", and one word for one correction keeps the three
  alike. For the user: whether "corrected for chance" should replace "bias-corrected" in
  every name.
- Stop 6: rewritten. Tomczak and Tomczak call it eta squared H, and the Toolbox keeps the
  name its Reports used.
- Stop 7: `bias_corrected_v_of`'s docstring now says the root is taken and what "one less
  than" attaches to.
- Stops 8 and 9, CHANGES: "each measure's interval", "in all 40 seeded tries", and the
  table's levels and rows are given.
- Stop 10, the accent: kept. Mood's names are spelled without it, as on dev.
- Overclaims:
  - "every time" now gives the count.
  - "every resampled V" now says the plain interval was wholly above.
  - `cramers-v.md` and CHANGES give the numbers.
  - "adds in V squared" now says why: Bergsma's correction takes chance's share out of
    V squared.
  - "9% of the spread" now says beyond chance.

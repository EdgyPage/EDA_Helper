# Testing Periods

Type: task
Status: resolved
Blocked by: 11, 16

## What to build

`eda_helper/period_tests.py`, the honest tests that found Periods differ:

- with three or more years, find on some years and test the frozen boundaries on a held-out
  year;
- a block permutation test that re-runs the whole search (ticket 16's) on each permutation;
- recurring Periods: proposed only when the pattern holds on a held-out year; with two years,
  "seen in both years, not tested on a held-out year", always exploratory, never primary;
- day-of-week groups tested on held-out weeks;
- per-Predictor effect sizes between Periods with block-bootstrap intervals (ticket 11), in-sample
  ones labelled optimistic, Benjamini–Hochberg across Predictors;
- each Target's distribution per Period, shown after the Periods were found.

## Files

- `eda_helper/period_tests.py`
- `tests/toolbox/test_period_tests.py`
- `docs/guide/` entries for the held-out-year test and the block permutation test

## Implements

v1-12 (naive tests after detection are invalid; held-out year and a block permutation that
re-runs the search; block-bootstrap intervals, in-sample labelled optimistic, multiplicity
across Predictors); v1-20 Q64 (each Target per Period afterwards), Q65 (recurring needs a
held-out year), Q111 (two years: seen in both, exploratory; day-of-week on held-out weeks).

## Done when

- Tests hold, on synthetic series: planted Periods pass the permutation test and a null series
  doesn't (at its nominal rate over seeds); a two-year recurring Period is labelled as Q111
  says and never primary; the in-sample label appears.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries and labels
  are what a user sees: the beginner reader reads them.

2026-12-03, from build 11 (`05b4a11`): `intervals.block_length_of` is a recurring task with no
row in the standards' table. By R5, add its row here, as the next ticket blocked by 11 that uses
it. `bootstrap_interval` and `block_bootstrap_interval` take a list of groups.

## Answer

Done, 2026-12-04, with `tdd` (the tests written first and seen red against the stub, then
green; the review's defects each got a red test first). `eda_helper/period_tests.py`, from the
Predictors alone until `targets_by_period`; 26 tests in `tests/toolbox/test_period_tests.py`.

- **The gate, `timeline_test(table, found, seed)`:** the block permutation test that re-runs
  ticket 16's search (`best_periods_by_count` and `elbow_and_runner_up`) on each of 199 block
  shuffles of the distance matrix. The statistic is the share of one Period's cost the Periods
  take off at the bend's count, each shuffle at its own bend; p = (1 + as clear) / 200; kept at
  p <= 0.05, else `count` is 1. One Period found, or no Predictor with 10 weeks of values (too
  few to choose a block length), is one Period without a test. Block length:
  `intervals.block_length_of`, the longest over each measure's weekly medians and each level's
  weekly shares, missing weeks left out; shuffles are circular-shifted, cut into blocks, and
  the blocks reordered.
- **Recurring, `recurring_test(table, seed)`:** with 3+ full years, found by
  `recurring_periods` on all but the last, the ISO-week boundaries frozen, and tested on the
  last year two ways: the frozen cut against 199 block shuffles of that year, and that year's
  own search at the same count, each boundary within 2 weeks. Proposed only when both hold.
  With two years, Q111's `wording.recurring_period_sentence` per Period, `exploratory_only`.
  Held-out effects per Predictor and pair have block-permutation p-values, adjusted by
  Benjamini-Hochberg across every Predictor and pair.
- **Day-of-week groups, `day_groups_test(table, seed)`:** found on the earlier half of the
  weeks, tested on the later half by shuffling which day is which within each week; they hold
  when p <= 0.05 and the later weeks' own grouping is the same.
- **Effects, `in_sample_effects(table, starts, seed)`:** per Predictor and neighbouring pair,
  the difference in the median of the weekly medians (a category: of each level's weekly
  share, a two-level one its second level only), with `block_bootstrap_interval` within each
  Period and its block length stated in `interval_method`; labelled `IN_SAMPLE` (optimistic);
  none under 10 weeks a Period.
- **Targets afterwards, `targets_by_period(targets, periods)`:** each Target's quantiles (or
  level shares) per Period from a Period column, "outside" included.
- **Shown by:** planted Periods kept (20 of 20 seeds off the suite); null weeks fall back to
  one Period in 77 of 80 seeds, the test allowing 9 kept (21 of 460 kept while building, 4.6%); the search re-run
  once per shuffle; the two-year label, never primary; 3 years held out, a flat or
  trend-only third year not proposed; weekend groups held, days alike falling back; in-sample
  label and intervals; each sentence through `banned_phrases_in`. Two years at day grain take
  about 20 s for `timeline_test`, at week grain about 1 s.
- **Guide:** `docs/guide/block-permutation-test.md` (Runs as `period_tests.timeline_test`) and
  `docs/guide/held-out-year-test.md` (Runs as `period_tests.recurring_test`,
  `period_tests.day_groups_test`), Level Beyond, `Source checked: no`, citing Wikipedia and the
  arXiv copies of Matteson and James (2014) and Phipson and Smyth (2010). `guide.html` not
  rebuilt: no test needs it, and R2 leaves that to 25 and 54.

### Readings this ticket took (confirm or correct)

- **Benjamini-Hochberg on held-out p-values only.** In-sample effects have no valid p-value
  (the same weeks chose the boundaries, v1-12), so they carry intervals and the optimistic
  label; BH adjusts the held-out year's per-Predictor p-values.
- **The held-out year is for recurring Periods only**; timeline Periods happen once, so their
  test is the permutation gate.
- **Block length from the raw weekly series**, not from what's left after the Periods: in
  prototype runs residual-based lengths kept Periods in 25 of 60 autocorrelated null series.
  The raw lengths keep about 1 in 9 when weeks are strongly alike (correlation 0.6, 104 weeks,
  23 of 200), which both guide entries say; a doubled block length only brought that to 8 of
  100 at a cost in power, so it wasn't taken.
- **"Holds" needs the held-out data's own search to agree** (boundaries within 2 weeks, or the
  same day groups), beyond the permutation p-value: the beginner reader showed a trend-only
  held-out year passing the p-value alone 5 of 5 times.

## Comments

- **From build 16 (finding Periods, `430aa49`):** on data with no Periods the elbow still picks 3 to 5, so "one Period by default" rests on this ticket's permutation test: it must be the gate that falls back to one Period. The entry point to call is in ticket 16's Answer.

**For other tickets** (2026-12-04, build 29):
- **42 (periods' steps):** after `timeline_periods`, call `period_tests.timeline_test(table, found, seed)` and use its `count` (1 unless `kept`) and `sentence`; when `count` is 1, propose no timeline Period column ("the data are one Period"). `recurring_test(table, seed)` on the weekly table; `day_groups_test(day_table, seed)` only when the Run file asks for day grain. `in_sample_effects(table, found.starts[count], seed)` only for kept Periods; `targets_by_period(targets, period_column)` after the column is written. Day grain over two years takes about 20 s.
- **46 (periods' Report):** each test's `sentence(s)` as written; `IN_SAMPLE` or `HELD_OUT` beside every effect; an effect's `n` is rows but its interval rests on `weeks_or_days`, so show both (the beginner reader's costliest stop); a held-out effect has `p_value` and `adjusted_p_value`; a two-year recurring Period is `exploratory_only`, never primary. Link the `block-permutation-test` and `held-out-year-test` entries.
- **53 (checking guide sources):** both entries say "Source checked: no". Read through a fetch this session: Wikipedia "Permutation test" ("Method", "Limitations"), "Cross-validation (statistics)" ("Holdout method"), "Multiple comparisons problem", and "Bootstrapping (statistics)" (only its "Block bootstrap" heading; the body was cut off); arXiv 1306.4933 section 2.4 and 1603.05766 sections 5 and 6.2. Jewell, Fearnhead and Witten (2022) isn't cited: its arXiv number couldn't be confirmed.
- **The standards' table (R5), for the user or the build's lead:** this ticket may not edit `docs/agents/standards.md`, so build 11's row is still to add: "A block length from the autocorrelation | `intervals.block_length_of` (11)". A second candidate: "A Period's (or group's) cost", now done in three places (`period_search._period_costs`, `day_of_week_groups`'s inline sum, `period_tests._share_removed_by_codes`); and `period_search`'s `_iso_years_and_weeks` and `_weekday_of`, which this ticket imports by their private names, could be made public there.

**Code review** (2026-12-04, `code-review`, the change uncommitted against `8f0f5f3`; `review-standards` and `review-spec` on Sonnet).

Standards axis, fixed: `_day_distances` (named as `period_search`'s different one) is `_day_pair_means`; the held-out p-values no longer ride on a running index beside `_effects_between`'s loop (it takes a `p_value_of`); the p-value is one function, `_p_value_of`, over a small `_Shuffles` record, which also shortened the sentence functions' arguments; one Period found returns before any shuffle; bool sums are plain loops; "at most 1 in 20 of the p-value's shuffles" now "the p-value is at most 1 in 20". Answered and left: the cost of grouped steps repeats `period_search`'s (another ticket's file; row proposed above); `FEWEST_FOR_A_BLOCK_LENGTH` mirrors `block_length_of`'s refusal, which has no constant to import, and is checked before calling it rather than catching a refusal; `_median_difference` takes a list of two because `block_bootstrap_interval` hands its statistic one; "held out" is held-out time, not the Validation set the glossary's "holdout" means; the two private imports (above).

Spec axis, fixed: short data now falls back to one Period instead of refusing (the gate). Answered: BH on held-out p-values only, and the held-out year for recurring Periods only (Readings); the block-length row (above, can't be edited here); the guides' rates come from runs while building, now each with its count in the guide and in this Answer; the per-pair permutation p-value and day shuffles are how "tested on held-out weeks" and "multiplicity across Predictors" get p-values at all; `recurring_periods` over every year runs first only for its list of full years, a fraction of a second.

**Beginner reader** (2026-12-04, Opus, on the two entries, the module's docstrings, refusals, labels and sentences). Done: two defects (a Predictor with a missing week crashed the block length; 9 weeks refused with an unexplained 10) each fixed with a test; a trend-only held-out year passing (now the year's own boundaries must agree, and the entry says why); "median weekly median" now "the median of the weekly medians", with the weeks the interval rests on in `interval_method` and the entries; the sentences reworded to parse in one pass and to show the size (the share of cost taken off, against the shuffles' median); "clearness", "turned round", the backwards independence sentence, "primary" glossed, `exploratory_only` now True only for a two-year proposal, "3 to 6" made one number, the in-sample label now says optimistic how, the held-out example has its interval, "held-out" claims softened, each rate with its count, the blocks' possible loss of power stated, "taken as" one Period, the refusals' "later" and "categorical" said. Left: "Level" and "Source checked" are the template's lines, which 25's page explains.

- **From build 42 (periods steps, `95910ab`):**
  the beginner reader stopped at "take 61% off one Period's cost,
  how far apart the weeks within Periods are", at a block length that differs by Segment with
  no reason given, and at "exploratory only, never a primary finding" with no word on what
  accepting the column means.

- **Done in cleanup sweep 2 (`331eb72`):** one cost, `period_search.cost_of_groups`; the tests' sentences reworded (block length's reason, what accepting means); `recurring_test` writes plain Python values.

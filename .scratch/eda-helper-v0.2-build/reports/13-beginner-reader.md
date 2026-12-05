# Beginner reader: ticket 13, the confidence level through every interval and test

Read on the newest Opus (`.claude/agents/beginner-reader.md`) over `git diff a78d5ae -- eda_helper/`
before the commit. Advisory only. Line numbers are the uncommitted tree's.

## Real confusion

1. **`intervals.py` `resamples_of`**: "each end of the interval rests on at least 25 of them …
   and 25,000 above, the count at 99.9%" contradicts the comment above it ("12 or 13 at 99.9%");
   at 99.9%, 25,000 × 0.0005 = 12.5. Stuck: had to do the arithmetic.
2. **`period_tests.py` (module, `MOST_P_VALUE` comments, timeline/recurring/day-groups
   docstrings) and `leads.py`**: "at most 1 less the run's confidence level" first read as
   "one less than the level" (0.94); only "(1 in 20 at 95%)" fixed it. `intervals.py` says "1
   minus the level" for the same number. Reread each time.
3. **`period_tests.py:9`**: with 199 permutations the smallest p-value is 0.005, so above 99.5%
   (the Run file accepts up to 0.999) no Period, recurring Period or day-of-week group can be
   kept, whatever the data. Resamples follow the level; permutations don't. Stuck: behaviour,
   not only wording.
4. **`level` beside `levels`**: `streamed_fits.py` (`level: float, levels: dict[...]`),
   `suite_tests.games_howell_table(groups, levels, level)`, "widened for every pair of levels".
   Reread.
5. **`intervals.py` module docstring and `significance_level_of`**: "'its interval leaves out
   0' and 'its p-value is below 1 minus the level' say the same" holds only for a test and its
   own interval; a claim may pair a Welch p-value with Hedges' g's interval, or Mann-Whitney's
   with a bootstrap median interval, and adjusted p-values have no interval. Stuck a while.

## Minor

6. `interval_ends_of`: "the two shares an interval runs between": expected "percentiles".
7. `normal_reach_of`: expected "z critical value"; the examples saved it.
8. `level_text`: "as a sentence writes it before 'interval'" undersells its use ("at the 5%
   level", "95% CI").
9. `percentile_interval_of`: "for a bootstrap that draws its own resamples too": what does
   "too" point at?
10. `confidence_of`: "the whole Run file or the sections a step reads of it": had to guess it
    means any dict with an `objective` key.
11. `suite_tests.py:19`: "disagree at 1 minus the run's confidence level" is clumsy.
12. `effects_models.py`: "the normal's upper interval end (its 97.5th percentile at 0.95)"
    sounds like 0.975, not 1.96.
13. `Effect` and `Association` say "interval at the run's confidence level" but don't record
    the level, where `CrossProductTable`, `PartialCorrelation`, `ModelRows` and `_Model` do.
14. `suite_transforms.py:395`: a reflow merged two paragraphs with a double space.
15. "95% CI" and "95% interval" both appear (older than the ticket).
16. `leads.py`: the false discovery rate now follows the level ("0.05 at 0.95"), stated but
    not explained.

## Sentences that claim more than their numbers

- `intervals.py`'s "say the same" (stop 5); `resamples_of`'s "at least 25" (stop 1);
  `period_tests.py:8-9` drops the old "about" and fails above 99.5% (stop 3); `graph.py`'s
  "suggests the graph is missing a path" gives no size (unchanged in meaning).

## The steps' captions

Read well at 0.95. At 0.85, `one_in_text` writes "1 in 6.7", odd in a sentence; minor, and
only off the defaults.

## Costliest three

Stop 3 (permutations cap the level a Period can be kept at), stop 5 ("say the same"), stop 1
(`resamples_of`'s "at least 25").

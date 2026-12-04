# The Split

Type: task
Status: resolved
Blocked by: 01

## What to build

`eda_helper/split.py`: one three-part Split per Clean dataset (Training, Validation and
Confirmation parts, 60/20/20 by default), never at plain random, never reading the Target,
seeded, versioned in its name. Method `auto`:

- with three or more whole years, forward by whole years, 7 days dropped before each cut;
- with fewer (the usual two), whole weeks held out within each month-of-year so every part sees
  every month, the week never cut, 2 days dropped from fit on each side of a held-out week (the
  cost in Training rows stated, about 23%);
- with no date, Units shuffled within Segments;
- always grouped so a Unit sits in one part, and stratified on the Run file's Target-blind
  columns, a too-small stratum merged into its column's "other" with each merge listed.

Plus the other `split` options of research v1-26 §13 that v1-14 kept (`forward_cycles`,
`blocked_season`, `units_within_segments`, `stratified_random` only with no Unit key and no
date, `column` with the user's partition; `hold_out_units`; `cluster_strata` only when named;
no twinning). Floors of 100 rows and 5 Units per Segment in the Validation and Confirmation
parts where the Segment has them; stratum weights so overall scores estimate the real mix.
Redraws only under the rule written beforehand (every floor met, every standardized difference
at most 0.1, at most 20 draws), the count reported. The match checks, Target-blind, as sizes:
rows and Units per part and Segment, standardized mean difference, KS, one energy distance.
A new season extends a forward split; other shapes are redrawn as a new version. One plain
sentence per shape says what the Confirmation score means.

## Files

- `eda_helper/split.py`
- `tests/toolbox/test_split.py`
- `docs/guide/` the Split's entry is an Idea (v1-29 Q119) and is ticket 25's; none here

## Implements

v1-13 Q48 (the three parts, never plain random, by time, grouped by Unit, stratified by
Segment); v1-14 Q88-Q95 (all the Split's rules); v1-26 (allocation in pandas, not
scikit-learn; merges of rare strata; checks; the §13 options); v1-13 Q61 (the parts' names).

## Done when

- Tests hold, on synthetic two-year and three-year seasonal panels: the shape `auto` picks;
  no week is cut; no Unit spans parts; buffers dropped and counted; floors met where possible;
  the redraw rule and its count; the Target is never read (a test passes a Target column that
  raises on access); 1M rows split in seconds within the memory budget.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The sentence on what the
  Confirmation score means is what a user sees: the beginner reader reads it.

## Answer

Done, 2026-12-03, with `tdd`: the first 50 tests were written and run red (no `split_of`)
before the module, then green slice by slice. The tests added after the review (rows dated
in another part, weeks held out two at a time, the plain-random refusal, the one-sentence
hold-out clause) were written after their code, and two of them found real faults first
(the week count, the plain draw). 56 tests in `tests/toolbox/test_split.py`, on synthetic
order panels the file makes and on `synthetic.seasonal_daily_table`.

- **`split.split_of(columns, options, *, grouping_columns, check_columns, name) -> Split`**
  reads only the columns named: the date, the Unit key, the strata (`split.strata`, or the
  Grouping columns when null), the found groups' Predictors, the partition column, and the
  check columns, which the caller (40) must never fill with a Target. A test passes a
  Target that raises when read, in four shapes. `Split` is a plain dataclass in `split.py`,
  not a public name.
- **`auto`:** three or more whole years (counted back from the last day; `min_cycles_forward`)
  go forward by whole years, nearest the shares (3 years 1/1/1, 5 years 3/1/1), with the
  7 days before each cut left out. Fewer years go `blocked_season`: Monday-to-Sunday weeks
  (or days, or months, or `held_out_run` of them together) shuffled within each month of
  the year (its middle day's month), each month rounded up or down at random in proportion
  so the parts keep their shares, at least one week to each part, so every part sees every
  month. Training rows within 2 days of a held-out week are left out; the cost is stated
  (`buffer_share_of_training`, 20 to 26% on the tests' panels). No date: whole Units within
  strata, cut by rows. No Unit key either: rows within strata, refused when there is
  nothing to stratify on (that would be plain random). `column` uses `partition_map`,
  refusing a value it sends nowhere.
- **Units** sit in one part: in the time shapes a Unit is placed by its first date, unless
  its rows span half the data's dates or more (a location, which stays in every part as
  Q89 decided; `hold_out_units` then gives each one a part and leaves out its rows in other
  parts' time). The rows dated in another part's time are counted
  (`rows_dated_in_another_part`), as research §12 asks.
- **Strata, floors, weights, redraws:** crossed strata, a stratum under
  `min_stratum_blocks` Units merged into its last column's "other" first, each merge listed
  with rows and Units; `cluster_strata` adds k-means groups found on a stated sample, only
  when named. Floors of 100 rows and 5 Units in each held-out part for a stratum holding
  three times that (by allocation in the Unit shapes, by the redraw rule in the blocked
  shape); others marked too small to judge. Each kept row gets its stratum weight (float32).
  The random shapes draw again under `rebalance` (floors, |SMD| at most 0.1, each stratum's
  share within 0.01), up to 20 draws, then the best, flagged; `draws` and `rule_met` are kept.
- **Checks**, Target-blind, as sizes: the coverage table (rows, Units and share per part and
  stratum), SMD and KS per number column, the largest share gap per category column, and an
  energy distance per held-out part on 5,000-row stated samples.
- **Versions:** `name` must end in its version. `extended_split` extends only a forward Split,
  by a whole new year (the old Confirmation part joins the Validation part), under a new
  name; any other shape is refused with "make a new version".
- **Shown:** a million rows (two years, about 500,000 orders, 30 sites) split in 1.8 s at a
  93 MiB traced peak, held by a test at under 20 s and 400 MiB.

## Comments

**For other tickets and the user (readings this ticket took; confirm or correct):**
- **04 and 40, needs a decision:** a buffer row, and under `hold_out_units` a row whose Unit
  sits in another part, keeps its part but is marked in `Split.left_out`, because
  `clean_dataset.write_clean_dataset` takes a `part` column of the three parts only. The
  Clean dataset has nowhere to keep `left_out` or the weights. Without them a later run would
  fit on buffer rows. Either `part` gets a fourth level ("left out") or the Clean dataset
  keeps a second column. 40 exports it, and 04's file would change.
- **09 and 40:** the strata default to `columns.grouping_columns`, but `split_proposal` reads
  only `("split", "decisions")` in `workflows.py`, so a changed Grouping column wouldn't
  redo the Split. Its `reads` should add `columns`.
- **25 and 53:** the ticket leaves guide entries to 25 (the Split is an Idea). The match
  checks also use the standardized mean difference, the two-sample KS statistic, the energy
  distance and stratum weights, each a method with no suite row. By G5 each entry names its
  function (`split.split_of`), and 25's coverage test will look for them.
- **40 and 44:** the caller supplies `check_columns` (prepare has no Objective, so it can't
  tell a Target from a Predictor), and 44 states `buffer_share_of_training`, the merges, the
  draws and the samples beside the sentence. In a forward Split a difference in the checks is
  drift, a finding.
- **Numbers this ticket chose:** a long-lived Unit spans at least half the data's dates
  (`LONG_LIVED_SHARE`); a stratum holds its floors with three times them (`FLOOR_HOLDING`); the
  forward buffer is left out before both cuts, not only the first; a picked seed comes from
  `numpy.random.SeedSequence`.
- No new recurring-task row: the one sample is `cache.stated_sample`, and the refusals use
  `refuse`.

**Code review** (2026-12-03, `review-standards` and `review-spec` on Sonnet, fixed point
`ae2a1bf`, the change uncommitted).

Standards, fixed:
- `_check_values` returned values, against the `check_` rule: it is now `_numbers_and_categories_of`;
- "energy distance" had no plain gloss: the module docstring and its function now explain it;
- "item", a word to avoid for a Unit: now rows, members and blocks;
- `(1, None)` passed as `drawing`: now `draws=` and `rule_met=` keyword arguments to
  `_split_from_draw`;
- `reserved = 1 + int(...)`: now an `if` with a comment;
- the floors test was repeated: it is now `_is_below_floors`;
- `_whole_years` was called twice, and a date expression was nested: both untangled.

Standards, answered and left:
- `options: dict[str, object]` is what `run_file.read_run_file` returns. The Run file has no
  typed section, and making one is 05's file;
- `method` and `block` as strings: plain types, as "No abstraction to study first" asks;
- `rows, part, kept` travel together, which is clearer than a fourth record;
- the guide entries: see 25 above.

Spec, fixed:
- (c1) short-lived Units moved off their real week uncounted: research §12 places them by
  first date and counts the rows that still straddle, and the Split now counts them, with
  tests in both time shapes;
- (b2) a second sentence under `hold_out_units`: it is now one sentence;
- (c2) what an extension does with the days between and with the old buffer: now in its
  docstring.

Spec, answered:
- (a1) the buffer cost lives in `buffer_share_of_training` and 44 states it. It has no place
  in a sentence about what the score means;
- (a2) one energy distance per comparison, for Validation and for Confirmation;
- (a3) Segment coverage in the blocked shape: the floors test holds all four sites in both
  held-out parts;
- (b1) `FLOOR_HOLDING`: see "Numbers this ticket chose";
- (b3) Training rows get weights, which harms nothing;
- (c3) forward and column draw nothing at random, so `rule_met` is None, as the `Split`
  docstring says.

**Beginner reader** (2026-12-03, Opus, on the six sentences, the refusals and the module
docstring). Eight stops and five overclaims. Done:
- stops 1 and 5 ("likely better than a forecast", which is costliest, and "at random"): the
  sentences now say the score "likely flatters" the models, and a stratified draw with
  nothing to stratify on is refused as plain random;
- stop 2 ("Confirmation score", "Segment search", not glossary words): now "the score on the
  Confirmation part" and "which no model was fitted on or judged by";
- stop 3 ("rows near each other"): now "recorded close together";
- the weeks bug: with `held_out_run` 2 the sentence counted runs, not weeks. It now counts
  calendar weeks, held by a test;
- the forward overclaim: it now adds "if that year is like these";
- the column wording: values are joined by "or";
- refusals 6 and 7: they now name the Run file key to change; "1 whole years" is reworded;
  the partition refusal says "such as".

Left:
- stop 4 (22 against 20 weeks): two different datasets in the examples, not hold_out_units;
- "a score for new Units" resting on few Units: the coverage table beside it gives the count,
  and 44 places it;
- the module docstring's ticket references: an internal module, weighed lower as asked.

**Full suite:** at the commit, the only failures are in other tickets' files in progress:
`test_graph_data.py` (15), `test_period_search.py` (16), `test_units.py` (17), and their long
lines in `tests/repo/test_standard.py`.

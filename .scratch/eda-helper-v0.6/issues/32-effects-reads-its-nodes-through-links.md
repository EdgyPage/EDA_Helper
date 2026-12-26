# 32: Effects reads its Nodes through links

Type: task
Status: resolved
Blocked by: 16, 29

## What to build

Added 2026-12-24 by [D23](../decisions.md#d23---the-topics-left-open-join-06).

16 builds one reader for matching datasets as known before a row's cutoff. Effects still builds its own Unit table,
with its own time rules.

- Effects reads its Nodes through 16's reader: the Run file's links, the known-at columns and the fixed-values mark. A
  Node with no link named joins on the Unit key, as today.
- A dataset joined on several keys, such as staffing by site and day, can then measure a Node.
- One set of time rules. Where effects' rule and 16's differ today, list each case, and take the one that never reads
  what wasn't known. Each is a **result change**, named in `CHANGES.md`.
- The Unit table keeps its counts, happened and hours, and the counts of what was left out and why.
- Remove what the reader replaces.

## Files

`steps_effects.py`, `units.py`, 16's module, `run_file.py`, `report_effects_checks.py`, tests, the guide,
`CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: a Study joined on its Unit key gives the same bytes but for the differences listed; a planted effect of a
  site-and-day dataset is found; nothing recorded after the outcome is read.
- The scaling test of the Unit table passes at its bounds.

## Comments

- 2026-12-25, maintainer, from 17's close. The rules for which dataset, key, date and cutoff to use are in `links.py`,
  and `start_and_end_of` is now in `units.py`. A dataset with no times stays out with a warning, and a later date in the
  same dataset is warned of (D17, D13): effects says both the same way. Remove the text that says only explore reads
  `links`. 19, 25 and 31 are being built beside this one: leave explore's steps and `run_plan.py`'s Search plan alone.
- Tests phase: `tests/toolbox/test_steps_effects_links.py`, through `steps_effects.graphs_and_units` (the table it gets
  from `unit_table_of`, its record and warnings), the steps' fingerprints, and one small effects run to its end. 15 fail
  since effects reads no link. 3 pass today and must stay so: naming the Unit key changes nothing, a dataset said to be
  fixed is read, and a later time the Node attaches keeps a row out.
- For the implement phase, from the tests. The result changes found are listed at the top of the test file. Three aren't
  what `links.py` or a day's join gives alone: where a Node attaches a later date than the one prepare split on, the
  attached one counts too, since effects reads it so today; a Node joined by day isn't read on the outcome's own day where
  its times are only dates; and Units that share a row by site and day need clustered standard errors.
- Not pinned: no outcome time in the Run file or in prepare's Split. Explore refuses there; effects reads everything.
- Today's tests that the new rules make wrong include `test_units.py`'s
  `test_a_keyless_row_stamped_at_the_outcome_is_read` and
  `test_a_keyless_node_dated_by_day_alone_is_read_as_before_with_a_warning`. `test_steps_effects.py`'s Study dispatches
  each order on its staffing's own day, so its staffing would no longer be read: dispatch a day later there. Its
  `first_piece_of` and `piece_inputs` calls pass no `links` section.
- The Unit table's scaling tests in `test_units.py` are unchanged. None covers a Node linked by its own keys: add one once
  `unit_table_of` takes them.
- Implement phase: effects works out how each Node's dataset is read with `links.reads_of_datasets` (explore's rules,
  split from `linked_reads_of`), keeps it in `record:graphs-read`, and builds the Unit table from it. A Node linked by its
  own keys is read by `links.matches_of`. Joining by day uses the same sorted-rows core, now in `units.py`. Choices the
  ticket left open:
  - A Node attached to the Target's own dataset is read by the date it attaches alone, as before, unless the Run file
    lists that dataset. Explore checks no time there either. With no date, all its events count, with a warning.
  - With no outcome time in the Run file or in prepare's Split, a dataset with times is refused, as explore does.
  - A Unit with an outcome but no cutoff time is left out. So is, from the counts, an event at the end of the follow-up days.
  - A Unit's last event is still the last to happen, not the last known, where a Node joins on the Unit key.
  - A Node left out reads as one that can't be measured, so its exposures have no row; the warning says why.
  - A Node linked by its own keys clusters by the day of the row read, or by the row where the data are fixed. The graph
    check still counts its Units as independent.
  - A dates-only Node joined by day into the Target's Node now has no value at a lag of 0; the warning says to set 1.
- Outside Files: `workflows.py` (`graphs_and_units` reads `links`) with `docs/workflows.md`; `effects_models.py` (clusters
  wherever a day column is given, and says "shared row" for fixed data); `dashboard.html` and `guide.html` regenerated;
  `tests/file_seconds.json` measured; expectations and callers in `test_units.py`, `test_steps_effects.py` (dispatch a
  day later, lag 1), its `_questions` and `_segments` files, `test_report_effects.py` and `test_steps_explore_links.py`.
- Scaling: added `test_reading_a_node_linked_by_its_own_keys_scales_with_the_rows` to `test_units.py`. It and the Unit
  table's others pass at their bounds (`scaling.ROWS`, `scaling.COLUMN_COPIES_BYTES`).
- Fix phase: two scaling tests failed in the workflow's test run, and both pass alone with no code or test changed.
  - `test_screens.py`'s mutual information screen took 2.57 times as long for twice the rows (the bound is 2.5), and 2.38
    times on a rerun. The ticket doesn't change `screens.py` or that test: a timing near its bound.
  - `test_report_overview.py`'s growth test measured a peak of 12.9 MB, against 5.2 MB alone. The extra 7,689,584 bytes are
    Python's own table of interned strings doubling while the render was traced. Filling that table first gives the same
    peak once, and 5.2 MB on the next call. The table fills as a test process runs, so the failure can come back. The
    cure is in `peak_bytes_of` (`tests/toolbox/scaling.py`), which every scaling test shares: left for the maintainer.
- Review fixes, from the two reviews:
  - Fixed: a Unit whose outcome came after its follow-up days lost its earlier cutoff, and now keeps the earlier of the
    two (`test_units.py` tests it). A linked column's Lineage names the later date its Node attaches (a new test).
    `CHANGES.md` lists the two missing cases. The Nodes' table's column is now "events left out for coming too late".
    `column_types_of` reads the types, `_attached_linkable` and `_key_read_by` are new names, the new text says
    "linked", and `_outcomes_of` keeps the outcome times and the cutoffs apart.
  - The byte comparison: `test_steps_effects.py`'s Study, whose Nodes with a Unit key name no link, was run whole, Report
    included, by the base's Toolbox (69347339) and by this one, and compared with `byte_check.py compare`. 7 of 134 files
    differ. Each differs in the time rules' wording, the renamed column or the links that `record:graphs-read` now keeps;
    no estimate does. `byte_check.py check` needs a commit, so it is left for the merge.
  - Declined: renaming `days` and `day_columns`. `days` is a saved column of the effects' tables, which the Report and
    later steps read by name. `NodeEffect.clustered_by` says what it counts, and each claim's text does too.
  - Declined: a kind of its own for the text `_key_read_by` gives. The graph code asks only whether a dataset has a key,
    and a second field on `AttachedDataset` would be saved in every Causal graph.
  - Declined: carrying what a column clusters by beside it. Its type says so, and `UnitTable` would need a second mapping
    to keep in step.
  - Declined: renaming either `DAY`. One is a noun for a sentence, the other a column of a private table, and neither
    module imports the other's.
  - Declined: one helper for the two ends of `_add_columns_linked`. They differ in type, missing value and name.
  - Left for the maintainer, outside Files: the Dashboard's two help texts, the Report's method text on clustering
    (`report_effects.py`), and the rows of `standards.md`'s table for `units.seconds_known_of`, `units.keyed_rows_of` and
    `links.reads_of_datasets`.
- **Wording phase.** The beginner reader's report is [reports/32-beginner-reader.md](../reports/32-beginner-reader.md)
  (its absolute path written as `<user folder>`). Fixed: what to do where a linked dataset's rows are only dated (stop 1);
  the two warnings of Units with no value, the count and the reason first (2, 5); the known-at rule as one numbered list
  in the guide, with effects' later date in the Run file's docstring (3); "whichever comes first" where there is more than
  one limit (6); "shared rows" explained in the guide (7); a reminder to check prepare's date (8); an example for a Node's
  own date (9); the Nodes' table's caption (10); "is used instead" (11); what a Node that can't be measured loses (12).
  Left: the Copilot file and the Dashboard (4), the dataset's name in a claim's "shared rows" (7), whether a linked Unit
  had no row or a late one (2), and the four sentences that claim more than their numbers.
- **Wording phase, routine edit outside Files.** `eda_helper/guide.html` and `eda_helper/dashboard.html` regenerated.
- **2026-12-25, finish phase: the maintainer's eight answers.**
  1. The four sentences that claimed more than their numbers are mended (the table below).
  2. A claim's "shared rows" names the dataset. The warning of a linked Node's missing values counts the Units whose keys
     have no row at all, those with only rows known too late, and those with only rows that have no time. Its advice on
     times of day is given only where some row was too late.
  3. With no outcome time known, a dataset with times is still refused, and the message gives both ways on. The second
     didn't work: `fixed` was refused too. **A result change, for explore as well:** such a dataset, said to be fixed, is
     now read with no time checked. Tests in effects and in explore follow both ways.
  4. A dates-only Node read by day at a lag of 0 stays as it was, with the warning that names `effects.keyless_lag_days`.
  5. The Report's method text says that Units can share rows by a day or by a link of other keys, and what the standard
     errors are clustered by.
  6. The Dashboard's two help texts on a Node's events are mended, and two more that had become untrue: the outcome time
     column's ("Leave it empty for none") and the `fixed` box's. `dashboard.html` and `guide.html` regenerated.
  7. `peak_bytes_of` measures twice and takes the smaller. Filling the table first isn't sure to work: nothing says how
     full it is, and later tests fill it again. Both peaks were logged for the 280 or so scaling tests that take one: a
     second run of the same job agrees within 3% in all but eight. In six of those the first run is higher, since it also loads or keeps something.
     One keeps what grows with its count (the Bayesian network's fit leaves 0.6 MB a Node on its input), which a second
     run would hide. So `check_peak_flat` and `check_peak_grows_at_most` make their job anew for each run, and a job that
     writes files writes them in a `scaling.new_folder_in`: six jobs in `test_run.py`, `test_kept_fits.py`,
     `test_report_exposure.py` and `test_steps_describe.py` changed for it, none of their bounds.
     Each traced run also collects earlier garbage first. `test_finding_keys_written_two_ways_scales_with_the_keys` failed
     in two runs of the suite and passed alone: Python collected garbage halfway through one size and not the other (64 and
     149 MB). Now it gives 74 and 149 MB each time, within its bound.
  8. `test_reading_a_link_scales_with_the_rows`: the measuring, not the reading. Timed by part, twice the rows take 2.1
     times as long to match the keys (two thirds of the time), 2.6 times to sort the rows and 2.2 times to look the
     cutoffs up, 2.28 times in all and 2.23 from 500,000 to 1,000,000. One step was repeated, putting the sorted places in
     order twice, and is mended (`units._stable_order_of` gives them back). The rest is memory that no cache holds, and a
     sort's own growth. The best of 12 timings of one size and then of the other still gave 2.64 once, since the machine
     slows between the two. So this test times the two sizes in turn, 12 times each (`turns`), within the same bound of
     2.5. Ten runs alone:

     | | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
     |---|---|---|---|---|---|---|---|---|---|---|
     | Before | 2.12 | 2.42 | 2.11 | 2.44 | 2.28 | 3.06 | 2.63 | 2.51 | 2.18 | 2.21 |
     | After | 2.22 | 2.30 | 2.36 | 2.31 | 2.21 | 2.28 | 2.25 | 2.35 | 2.31 | 2.21 |

     Another gave 2.50 while a second copy ran beside it.

- **2026-12-25, each sentence changed for a reader.**

  | Where | Before | After |
  |---|---|---|
  | Lineage, an event known by another column | 60 picking events that came at their Unit's outcome or after it are left out. | 60 picking events that count as known, by their posted_at, only at their Unit's outcome or after it are left out. |
  | Lineage, events with only dates | 60 inspection events that came at their Unit's outcome or after it are left out. | 60 inspection events that count as known, by their inspected_on, only at their Unit's outcome or after it are left out. There are only dates in inspected_on, so an event counts as known at the end of its day, though it may have come earlier that day. |
  | Warning, a Node read by day | ... isn't read for that Unit, since the outcome was already settled by then. | ... isn't read for that Unit, since nothing shows that it came before the outcome. |
  | `CHANGES.md` | Effects never reads what wasn't known before the outcome | Effects reads a row only where its date, in the column you name or the default, is before the outcome. It can't tell whether that column is the right one, and it takes your word that a dataset marked `fixed` never changes. |
  | The Nodes' table's caption | An event comes too late if it came or ended at or after its Unit's outcome time | An event comes too late if it wasn't known before its Unit's outcome time ... A date with no hour is known at the end of its day. |
  | A claim | on 12 shared rows, standard errors clustered by shared row | on 12 shared rows of clean-sites-1, standard errors clustered by shared row |
  | Warning, few shared rows | Only 12 shared rows stand behind this estimate | Only 12 shared rows of clean-sites-1 stand behind this estimate |
  | Warning, a linked Node's missing values | (no count of why) | Of these, 2 have no row with that site and day at all, 3 have only rows known too late and 1 has only rows with no time. |
  | Refusal, no outcome time known | The rows of clean-picking-1 have times, and the Target's dataset has no outcome time to read them before. Name its column in effects.outcome_time_column. | The rows of clean-picking-1 have times, and nothing says when each outcome in clean-shipping-1 was recorded, so no row can be shown to come before it. Name the column of clean-shipping-1 that holds the outcome's time in the Run file's effects.outcome_time_column. Or, if the values of clean-picking-1 never change, set fixed to true for it in the Run file's links.datasets. |
  | The Report's method text | Where a Node has no Unit key, every Unit on one day shares that day's values, so the standard errors are clustered by day | Units can share one row of a Node's dataset: where the Node has no Unit key, or the Run file's links join its dataset by other key columns, such as site and day. Where the exposure's Node or one held fixed is such a Node, the standard errors are clustered by day, the day whose row each Unit read, or, for a dataset with no times, by the row itself. |
  | Dashboard, a Node's events | Where the Run file names an outcome time, only events before the Unit's outcome count. | Only events known before the Unit's outcome count: its time is the outcome time column that the Run file names, else the date that prepare split the Target's dataset on. A date with no hour is known at the end of its day. |
  | Dashboard, a Node's duration | Where an outcome time is also named, every column of this Node leaves out an event that started before the outcome and ended after it. | Every column of this Node then leaves out an event that hadn't ended before the outcome, even one that started before it. |
  | Dashboard, the outcome time column | Leave it empty for none. | Leave it empty to use the date that prepare split the Target's dataset on, and check that it is when the outcome was recorded. |
  | Dashboard and Run file, `fixed` | For a dataset that has times, this changes nothing | For a dataset that has times, this matters only where there is no outcome time to read its rows before: ticked, they are read all the same. |

- **For ticket 30**, what `copilot/27-an-effects-report-s-events-and-units.md` should say:
  - Terms, Outcome time: `effects.outcome_time_column`, else the date that prepare split the Target's dataset on, which
    the person checks. With neither, the run refuses a dataset that has times, unless `links` says it is fixed.
  - R1: only visits known before the outcome count, always. One at the outcome's very time doesn't. One that
    shares the outcome's day does, where either has only a date, and the Report warns of it. A visit "counts as known" by the column the Report names, which can be later than when it
    came, so say "wasn't known before the outcome", never "came after it".
  - R5: this holds wherever the outcome's time is known, named or prepare's.
  - R7: the last row of the day known strictly before the outcome, or before the end of the follow-up days, not "up to"
    it. With only dates, the rule there stays as it is: the row of the outcome's own day is read, and the date alone
    doesn't show that it was known first. The same warning now comes for any Node with only dates, so P4's row in the
    table and the rule are for all three joins, and the lag is a way out only for a dataset read by day. Of the ways out, "attach times of day" is now to name a column that holds
    them as the dataset's `known_at` in `links`. `tools/copilot_tasks/27-...toml` quotes the warning's old words.
  - A new rule: the Run file's `links` can name keys for such a dataset, such as site and day. Each Unit then reads the
    row last known before its outcome with its own keys. Quote the Report's count of each reason for no value: keys with
    no row at all (check how they are written) and rows known too late.
  - A new rule: "n = 600 Units on 12 shared rows of clean-sites-1" means that many Units read each row, so the estimate
    rests on the 12 rows, not on the 600 Units.
- **Outside Files, finish phase:** `dashboard.py`, `report_effects.py`, `tests/toolbox/scaling.py` and `test_scaling.py`, by the
  maintainer's answers, with the four test files that answer 7 names. One expectation of the wording phase's in `test_steps_effects_links.py` changed with answer 2: a Unit whose keys
  have no row isn't told that dates are why.
- **Left, outside Files:** `test_run_plan.py`'s scaling test `test_planning_feature_counts_peak_is_flat_as_predictors_double`
  fails before this phase too: it calls `run_plan._planned_feature_count` without `linked_types`, which another ticket
  added. `standards.md`'s table still lacks its rows, now with `links.last_rows_of` and `scaling.new_folder_in`.
- **Checks, finish phase:** `run_tests.py near 58ab3ed6` ran once and failed three: line lengths (mended), the test of keys
  written two ways (answer 7) and `test_retained_evidence_growth[proposals]`, a timing that passes alone. The scaling tests
  that take a peak by size were then run with the last `scaling.py`: all their peaks pass. The mutual information screen
  took 2.60 times as long in that run and 2.18 alone. `test_readme.py`'s two failing walks fail on dev the same way, and
  are mended there.
- **2026-12-25, the rule for a Node read by day where there are only dates comes back.** This replaces the implement
  phase's last choice above, the finish phase's answer 4 and its table's row on a Node read by day.
  - The rule, 0.5's: a Unit takes its day's last row, less the lag, even on the day of its outcome. The run warns that the
    date alone doesn't show that the row was known first, says what could be wrong with the estimate, and names two ways
    to be surer: a `known_at` with times of day, or a lag of 1 where the day before's value is what mattered. A row that a
    time or a later date shows to come after the outcome is never read. It holds for a dataset with no Unit key and no
    keys in `links`; a Unit key, keys of its own and explore stay as they were.
  - Two dates are held for each row, the earliest and the latest it may have been known (`NodeEvents.known_from` and
    `known_times`). So a row whose day is the outcome's, posted after the outcome, is kept out by prepare's split date.
  - Why it came back: the maintainer saw that the README's own effects example had lost its staffing estimate, and that a
    lag of 1 reads the wrong day.
  - **The example still has no staffing estimate, since it isn't read by day.** The README has the person join staffing
    on the Unit key, `order_id` (a row for each order), and both `date` and `order_date` are dates on the same day. The
    rule for a Unit key leaves out all 5,010 events. Order_value was 55.58 and late -3.71 percentage points in 0.5, and
    neither has an estimate here. Its numbers are the same as before this fix.
  - Tried and not built: the same rule for dates only at a Unit key too gives back every number of 0.5's effects run
    (55.5792 and -3.7115, on Confirmation 55.4937 and -3.4490). It would undo the result change on a date with no hour,
    and `test_a_date_with_no_hour_is_known_at_the_end_of_its_day`, so it is the maintainer's to decide.
  - Not handled: an outcome with only dates beside a `cutoff_column` with times. A Unit whose outcome's date comes first
    reads nothing of that day, and the run says so.
  - Tests: the restored one in `test_units.py`, two more there on a later posting date and on an outcome with only a date,
    and two in `test_steps_effects_links.py`, one of them an estimate from staffing by day with dates only.
    `test_a_node_joined_by_day_isn_t_read_on_the_outcome_s_own_day` held the rule taken back, so it now holds this one.
    `test_steps_effects.py`'s Study dispatches on its staffing's own day again, at a lag of 0. Its `_questions` and
    `_segments` files had changed only for `links`, so they stay.
  - Outside Files: `dashboard.py` and `test_report_effects.py`, which no longer sets the lag back to 0; `dashboard.html`
    and `guide.html` regenerated.
  - Checks: `run_tests.py near c331a2f7` ran to its end and failed two timings, of the Node linked by its own keys (2.66
    times) and of the relief screen (2.51 times), against a bound of 2.5. Neither runs the code changed here, and both
    pass alone.
  - Linked by site and day with dates only, a row of the outcome's own day is never read, in effects or in explore. effects
    warns of it and says what to do. explore says that 0% of the pairs were known before the cutoff and to check the keys,
    not that dates with no hour are why.
- **2026-12-25, D33: a same-day row is read, with a warning, in effects and in explore.** The user: "go with the warn.
  Creating datasets is so combinatorialy and business logic dependent that the toolbox can assume the dataset I gave it has
  what I'm looking for". It replaces the entry above where the two differ: what it left to decide, and what it says of the
  example, of site and day and of explore.
  - The rule, one for both, told in the docstring of `links.py`: where a row and the outcome, or an earlier cutoff, share a
    day and one has only a date, the row is read, and the run warns. A row that a date or an hour shows to be later is
    never read. Where both have hours, it is still strictly before. It holds for every join. The end of the follow-up days
    follows it too, and so does an outcome with only a date beside a cutoff with hours: the cutoff's hour still keeps
    later rows out. An outcome at 00:00:00 in a column that has hours is taken as midnight, so no row dated that day comes
    before it.
  - effects warns once for each Node: how many Units have a value that rests on such an event, what could be wrong and how
    to be surer. A lag is named only for a Node read by day, and an earlier day's key only for one linked by its own keys.
  - explore warns once for each linked dataset, beside its columns in the Report: how many Training rows read such a row,
    and that the scores can look better than on new rows if it was written after the outcome. The shares that judge a key
    count such a row as known, so dates with no hour no longer send anyone to check a right key.
  - A result change, in `CHANGES.md`: an event with an hour on the day of an outcome with only a date now counts. 0.5 left
    it out where the Node joined on the Unit key. "An event dated the outcome's day no longer counts" is out.
  - Tests that held the strict rule, rewritten. 17's (written with 16), in `test_links.py`:
    `test_a_date_with_no_hour_is_known_at_the_end_of_its_day`, now
    `test_a_row_of_the_cutoff_s_own_day_is_read_where_one_of_them_has_no_hour`. This ticket's, in
    `test_steps_effects_links.py`: the test of the same name, now
    `test_a_date_with_no_hour_counts_on_the_outcome_s_own_day_with_a_warning`; what a reason may claim of a date; and the
    counts of why a linked Node gives no value, whose late rows are now a day later. `staffed_run` plants its effect twice, on
    the day before and on the outcome's own. `test_units.py` gives `cutoffs` as the earliest and the latest.
  - **The effects example gives every number of 0.5's:** order_value 55.5792 and late -3.7115, on Confirmation 55.4937 and
    -3.4490. What differs is words, the renamed column, the `links` kept in `record:graphs-read`, and the new warning, which
    counts all 5,010 Units.
  - Memory: each measured column of the Unit table kept an index with its numbers written out, 8 bytes a Unit, that
    `reindex` had filled in. `units._values_by_unit` gives it a fresh one. The step's peak grew by 249 bytes a Unit before
    and by 217 after, against the bound of 256.
  - **For the merge with 36**, which stays as it is but for what it says of times:
    - `run_plan.py`: `READ_BEFORE`, "read before the cutoff by a link", and the module's docstring with it: a link also reads
      a row dated the cutoff's own day where one of the two has no hour, and the Report says how many Training rows rest on
      one. The same goes for the reason `_times_by_link` gives ("only where its ..., is before
      ..."). The plan reads a sample at most, so it can't count them. `link_rows_and_cutoffs_of` returns one cutoff for each
      row: explore's step also needs the earliest (`cutoff_bounds_of`) to count the rows it warns of.
    - `leakage-audit.md`: "only values known before the outcome are read" becomes "a value known before the outcome is read,
      or one dated its own day where either has no hour, with a warning". "Not shown to be before the outcome" is of
      `columns.known_times`, where a date on the same day is still not shown to be before: it stays.
    - `leakage.rows_known_before` holds that rule, not the links', and stays.
    - `links.typical_lead_of` takes a date as the end of its day, so a row of the cutoff's own day gives a lead under 0
      where the cutoff has an hour: count it as 0, or as unknown. `cutoffs_of` now gives an outcome with only a date the end
      of its day.
  - Outside Files: `dashboard.py`, `steps_explore_dataset.py`, `report_explore_opening.py`, `test_links.py` and
    `test_steps_explore_links.py`, by the maintainer's answers; `dashboard.html` and `guide.html` regenerated.
  - Checks: `run_tests.py near 051642d4` ran to its end and failed one, the offline policy's reading of a new test, which
    read a table with pandas and now reads it with `csv`. Every scaling test passed in that run.

- 2026-12-26, maintainer. The first byte check, at `c331a2f7`, showed the example's staffing estimate gone, which led to the entries
  above. The [last one](../../byte-check/69347339-9759d2c7.md) finds 17 of 3,058 files different: words, the renamed column,
  the saved `links` and the new warning. Every estimate is 0.5's.
- 2026-12-26, maintainer, merging with 19 and 36. `run_plan.link_rows_and_cutoffs_of` now gives the earliest and the latest
  cutoff, which explore's step counts same-day rows by. A same-day row counts as a lead of 0 hours in time's order of the
  Nodes. 36's texts say that a same-day row is read. Run with both, the tickets' tests pass.

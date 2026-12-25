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

# 90: What effects can't count is missing, and its readers' stops

Type: task
Status: resolved
Blocked by: 83, 84, 85, 86

## What to build

Split from [66](66-the-beginner-readers-stops.md) and from 85's reader by the maintainer on 2026-12-24.

**1. A count nobody can give is missing, not 0.** 85 leaves out an event with no time where the Run file
names an outcome time. A Unit whose only event at a Node has none then reads as a count of 0 and
"happened" no, the same as a Unit never there ([85's reader](../reports/85-beginner-reader.md), stop 1).
In a commit of its own, a **result change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number))
only for such data:

- `count` is missing for a Unit with any event at the Node left out for having no time.
- `happened` is yes where another of its events counts, and missing where none does.
- `duration` and measured columns read the events that count, as now, and are missing where none does.
- The warning says how many Units this leaves without a value, and the Lineage says the rule. A Unit
  with no event at all at the Node still counts 0 and "no".

**2. The Units left out are accounted for.** `graphs_and_units` records how many Units have no outcome
time, the Report gives them their own sentence beside the Units that hadn't reached the end, and the
Nodes' table or its caption adds up (85's stops 2 and 7).

**3. The readers' stops in effects**, as 66's Comments settle them for 83, 84 and 86, and 85's 3, 4, 5, 6
and 9: why one missing time drops an event while a missing column keeps them all; what a blank outcome
date does; the column's name where only the end is missing; and `CHANGES.md` on fewer Units. Soften the
over-claims those four readers list, "what can't be placed in time is left out" among them.

## Files

- `eda_helper/units.py`, `steps_effects.py`, `effects_models.py`, the effects Report's writers, the Run
  plan's sentences on Segments, `docs/guide/total-effect-model.md` and `adjustment-sets.md`, their tests,
  the rebuilt guide, `CHANGES.md`'s effects lines, and this ticket.
- Not explore, the search, its guide entries or the Dashboard: 66 owns them.

## Done when

- Tests: each row of the rule in 1, with several events, some with no time; no outcome time named gives
  today's table exactly; the counts in the Report add up to the run's Units.
- Every changed sentence is in one table here, before and after, with the stop it answers.
- The byte check is the same on the example Study but for wording and the new record's fields.
- The beginner reader has read the result, and its report is linked here.

## Comments

- 2026-12-24, maintainer. Built beside 66.
- 2026-12-24, tests phase. Through `units.unit_table_of`, `test_units.py` pins each row of the rule in 1, today's
  table with no outcome time, a Nodes' table column "events of Units left out" (there only where a Unit was left
  out) and 83's and 84's warnings; three of 85's expectations changed with the rule. Through the steps and the published Report,
  `test_steps_effects.py` and `test_report_effects.py` pin the record's new `units_without_outcome_time`, its
  paragraph, the Units adding up, and a whole run on untimed events. `test_effects_models.py` pins that an
  estimate says how many Units a missing count or "happened" leaves out, as it does for a duration (the tests
  phase's reading of 2). `test_steps_effects_segments.py` pins 86's Segment stops. Two of those, the Nodes behind a shared
  cause and "still fair", come from sentences written in `eda_helper/graph.py`, which Files doesn't list; under
  a searched graph alone, the Run plan's `model_fits` for a Segment becomes 0, a count and not only wording.
- 2026-12-24, implement phase. A count is missing for a Unit with any untimed event, "happened" only where no
  other event counts. A column with such a Unit is held as numbers (1 and 0 for "happened"), as measured
  yes/no columns are; one with none keeps today's type. The claim's new wording for an interval that holds 0
  applies to every effects claim, not only Segments'. `SEARCHED_GRAPH_NOTES` moved from `steps_effects.py` to
  `run_plan.py`, which now reads it too.
  Three helpers on unmatched Units moved from `report_effects.py` to `report_effects_read.py`, to keep the first
  within its size bar.
  Edited outside Files: `test_run_plan.py`'s expected words in two captions;
  `dashboard.html` and `guide.html` rebuilt. In `test_units.py`, 84's helper that gathers the
  outcome warnings leaves out the several-rows warning, which now names the outcome.
  **Left, blocked:** two tests in `test_steps_effects_segments.py` need `eda_helper/graph.py`, outside Files:
  `why_no_estimate_within`'s "something that leads to" should name the Nodes behind each (supplier, humidity),
  and `_stand_in_note`'s "the comparison is still fair" should go.
- The changed sentences, for `../reports/changed-sentences.md`. The stop is the reader's ticket and its number.

  | Where | Before | After | Stop |
  |---|---|---|---|
  | Units: untimed events warning | "... no later than its Unit's outcome." | adds "Among all the run's Units, that leaves 2 Units with no value for weight and staffing's staff; 3 Units with no value for pick: count. A Unit's values from staffing are those of the day of its first pick event that counts. An estimate that uses such a column leaves those Units out of its model." | 85: 1; 90: 1, 2, claims |
  | Lineage of a count, and of "happened" | "0 for a Unit with none"; "no for a Unit with none" | "0 [no] for a Unit never there, or there only after its outcome, and missing for a Unit that had an event there with no time ..." | 85: 1, claims; 90: 8 |
  | Lineage of a duration | "A Unit with no event there has no duration" | "A Unit with no event there that counts has no duration" | 85: 1 |
  | Units: outcome with no time warning | "7 Units have an outcome with no time ... left out of every estimate." | "7 Units have a row at deliveries, the last Node, with no time in dispatched_at, so nothing shows which events came before the outcome: they are left out of every estimate. If a blank dispatched_at means that the Unit hadn't got there yet, take its row out of that dataset ..." | 85: 4; 90: 6 |
  | Units: no time column warning | "couldn't be checked against the outcome or the edges." | adds ": they all count, and some may have come after their Unit's outcome." | 85: 5 |
  | Nodes' table and caption | events of Units left out in no column | the columns "events of Units left out", where there are any, and "events that count", where any event doesn't, so that a row adds up, with the sum written out; and what these and a missing end time are | 85: 2, 6; 90: 4 |
  | Units section | Units with no outcome time only among the warnings | the warning above moves out of the list into a paragraph of its own, then "The count above doesn't include them." The late starters' sentence says the same of the count | 85: 7; 90: 6 |
  | Units section, keys written two ways | "some weren't matched" | "2,851 Units seem to be there under another spelling ... If those are the same Units, the 8,851 counts each of them twice" | 83: 1, claims |
  | Keys warning | "so each such Unit counts as two" | "so if they are the same Unit, it would count as two" | 83: claims |
  | Keys warning, keys of one dataset | "But 3 different keys at order would then be the same as another key at the same Node" | "But 3 different keys at order, such as "A-01" and "A01", would then no longer be told apart" | 83: 5 |
  | Caption of what the run read | "with the share that hadn't reached the last Node and each warning about the data's times" | "with the share that has no outcome at the last Node, the Units left out, and each warning about the data's Unit keys and times" | 83: claims |
  | Several rows a day warning | "takes its day's last row (...)" | adds ", or the last one up to its outcome" where an outcome time is checked | 84: 1 |
  | Dates-only warning | ends "may have come after it." | adds "Attach times of day. Or set the Run file's effects.keyless_lag_days to 1: each estimate then asks about staffing the day before, not the same day." | 84: 2; 90: 10 |
  | Later row warning, with follow-up days | "or after the end of the Unit's 30 follow-up days, isn't read ..., since the outcome was already settled by then" | "or after the end of its 30 follow-up days, whichever comes first, isn't read for that Unit" | 84: 3, claims |
  | Later row warning | "so no value from staffing" | adds ": an estimate that uses it leaves them out of its model" | 84: 4; 90: claims |
  | Every claim whose interval holds 0 | "changes scrap by 0.01" | "shows no clear change in scrap: the estimate is 0.01" | 86: claims |
  | After an estimate | nothing on a missing count | "Of the 2,368 Units in the Split parts this estimate reads, 31 Units had a visit to Inspection with no time, so their number of visits before the outcome isn't known. This estimate uses that number, so it leaves them out of its model." For "happened": "so whether they had been there before the outcome isn't known. This estimate uses whether they had". A duration's sentence opens the same way; a second reason opens "Of those 2,368 Units" | 85: 1; 90: 2, 3, claims |
  | Run plan evidence | a sentence a graph on "the groups of reworked", then "often because the exposure may change the column. For a graph you drew, the Report gives each reason." | a sentence for each reason, said once: "Where an exposure may change a column, the run won't estimate within that column's Segments: temperature within reworked or grade, under causal-graph-1 and causal-graph-5." | 86: 3, 11; 90: 5 |
  | Run plan evidence, a searched graph | listed only some columns | "Under causal-graph-4, which the graph search found, the run estimates over every Unit only, and within no Segment." | 86: 4 |
  | Run plan table caption | "estimates within every group, however small, of a column the graphs allow ... It is 0 for a column they allow for none" | "once for each Segment, however small, of a column that a graph you drew allows ... It is 0 for a column that no graph you drew allows" | 86: 5 |
  | Run plan groups table caption | "An effects run estimates within every group, however small" | "An effects run estimates within a group however small it is", since a graph may rule a group's column out | 86: 5 |
  | Guide, total-effect model: a count, "happened" | a Unit never there only | adds what a visit with no time does to each | 85: 1 |
  | Guide: events with no time | "what can't be placed in time is left out" | "an event with no time is left out, since nothing shows that it came before the outcome", with the Units it leaves with no value | 85: 3, claims |
  | Guide: outcome with no time; no time column | the rule alone | what to do about a blank date; why a missing column keeps every event | 85: 3, 4 |
  | Guide: a Node with no Unit key | "every Unit passing on one day shares its value"; no value | "Units passing on one day share its values, or most do"; its Units leave the estimate; a lag of one day | 84: 2, 4, 7 |
  | Guide: the share with no Target | "the share that didn't" | "the share with no outcome there", some of whom may have their key written another way | 83: claims |
  | Guide: how to read it | nothing on an interval that holds 0 | what "shows no clear change in" means | 86: claims |
  | Guide, adjustment sets | "Looking within one level of a Grouping or Period column"; "within a column's levels" | "Looking within one Segment"; "within the Segments of a column" | 86: 11 |
  | CHANGES.md | "within groups the cause can change"; "leaves out what it can't place in time" | "within groups that the drawn graph says the exposure may change"; "leaves out events and outcomes with no time", with fewer Units | 86: claims; 85: 9 |
  | Report, rows dropped | the Units that hadn't reached the last Node only | a row before it for those left out: "left out of every estimate: 7 Units whose outcome has no time, as the Units section says" | 90: 7 |
  | A level against the best whose interval holds 0 | "delivery days at site north would be 0.03 higher (...) than at site east" | "delivery days at site north isn't clearly higher or lower than at site east, ...: the estimated difference is 0.03 (...)" | 90: claims |
  | Why no estimate within a column, a shared cause | "are each linked to something that leads to reworked" | "temperature is linked to "supplier" and the Target to "humidity", and each of these leads to reworked, so looking within reworked ties the two together, temperature and the Target" | 86 |
  | A Node standing in for one not measured | "the comparison is still fair, only less precise" | "that still closes every other route between temperature and the Target (each way the graph links the two, other than temperature's own effect), and the estimate is only less precise" | 86: claims |
  | Guide and CHANGES.md: intervals | nothing | a level is higher or lower only where its interval leaves out 0; a category's levels, compared together, have wider intervals (the guide), and no other interval is widened for how many estimates the run makes | 90: claims |

- 2026-12-24, review fixes. `is_searched` (now in `run_plan.py`) and `holds_zero` (now in `effects_models.py`) are
  each one function for effects; a measured column passes None, not `DURATION`; names and the adjustment-sets
  entry's "Segment" fixed, `guide.html` rebuilt, two rows added above. Not done, each with why:
  - "Still fair" and the shared cause's Nodes: the sentences are in `graph.py`, outside Files. Two tests in
    `test_steps_effects_segments.py` stay red until the maintainer allows that edit.
  - `report_claims.py` keeps its own `_holds_zero`: one copy for both belongs in `intervals.py`; neither is in Files.
  - `they_are` stays in `units.py`: its better home, `wording.py`, is outside Files.
  - `dashboard.py` reads `SEARCHED_GRAPH_NOTES` through `steps_effects`: the Dashboard is 66's, by Files.
  - The claim's wording for every interval that holds 0 stays: one that isn't a Segment's over-claims the same way.
  - `model_fits` of 0 under a searched graph stays: the tests phase pinned it, and the run fits none there.
  - The byte check and the beginner reader come after this phase.
  - `test_finding_keys_written_two_ways_scales_with_the_keys` went over its memory bound once (88 MB more for a bound
    of 80), in a parallel run of many files, and held in four reruns (18 to 25 MB more). Cause not found.
- 2026-12-24, wording phase. The beginner reader's report is
  [reports/90-beginner-reader.md](../reports/90-beginner-reader.md), saved verbatim but for its one absolute
  path, written `<worktree>`. Fixed: 3 (a missing count or "happened" in an estimate); 4 (the caption's "but" and
  its triple negative); 5 (columns ruled out for the same exposures share one phrase, "There" and "another way" are
  gone); 8's "one" in the Lineage; 9 ("the estimate is"); 10 (only the lag reads the day before); 11 (the guide's
  bullet on a Node with no Unit key is now three, and line 52 covers a Unit with a late visit too); 12. The table
  above has the new words. Regenerated: `eda_helper/guide.html` and `eda_helper/dashboard.html`. Left for the user,
  as they change what a sentence or table says: 1, 2, 6, 7, an "events that count" column (4), which reason goes with
  which pair (5), the 0 of a Unit whose visits all came too late (8), what a lag changes (10), and the
  over-claiming sentences.

- 2026-12-24, maintainer, answering the block. `eda_helper/graph.py` is in Files: change its two
  sentences. `intervals.py`, `report_claims.py` and `wording.py` are too, for one `holds_zero` and for
  `they_are`'s move.
- 2026-12-24, maintainer, on the reader's stops. Do these:
  - 1: the warning on untimed visits names every kind of value it can cost a Unit, a shared Node's among
    them.
  - 2: first find why the counts differ. Each count then says which Units it covers: all of the run's, or
    those of the parts an estimate reads.
  - 4: the Nodes' table has an "events that count" column where any were left out, so a row adds up.
  - 5: the Run plan gives each refused column its own reason. One reason several share is said once.
  - 6 and 7: one description of a Unit with no outcome time, in one place, with its advice: it has a
    row at the last Node and no time there. The "Rows dropped" table counts them or says where they are.
  - 8: a Unit whose visits all came after the outcome counts 0 before it, and the text says so.
  - 10: a one-day lag asks about the day before, and the advice says so.
  - Over-claims: a level compared with the best says "higher" or "lower" only where its interval leaves
    out 0. `CHANGES.md` says that a single estimate's interval isn't widened for how many were made,
    if that is so. "Leaves those Units out" says out of what.
- 2026-12-24, implement phase, the maintainer's answers. Built: `graph.py`'s two sentences and all the stops listed
  above; the table has the new words. The two red Segment tests pass. **Why the counts differed** (stop 2): the warning
  counts every Unit in the run's table, and the sentence after an estimate only those in the parts (and Segment) that
  estimate reads, so by the code the other 4 of the 35 are in parts it doesn't read. Each now says which. An interval isn't widened for how
  many estimates are made: only the p-value is adjusted, though a category's levels, compared together, do have wider
  intervals. Choices: `graph.ruled_out_by` names the rule, which the Run plan and the Report's reason both read; a
  graph-ruled column that breaks two rules gives the first, as the Report does; the untimed-outcome warning stays in the
  record's `warnings`, and the Report shows it as the paragraph, not twice. `holds_zero` is in `intervals.py`,
  `they_are` in `wording.py`, and `_rows_dropped_of` in `report_effects_read.py`, for the size bar. Six tests added for
  these. `guide.html` rebuilt; `dashboard.html` rebuilt with no change. `segments_best_level.py` still tests for 0
  inline: it isn't in Files. `test_finding_keys_written_two_ways_scales_with_the_keys` went over its memory bound once
  more in a parallel run of many files (88 MB for 80), and held in four runs alone (18 MB). Cause still not found.
- 2026-12-24, review fixes, second round. Standards: `_segment_exposures_of` writes its default as an `if`;
  `_has_no_value` is `_units_without_value`; `is_searched` and `SEARCHED_GRAPH_NOTES` moved to `graph.py`;
  `_ruled_out_texts` groups through one helper, `_values_by_key`. The Unit table and the record keep the
  untimed-outcome warning by name (`untimed_outcomes_warning`), and the Report shows that saved sentence instead of
  writing it again. "Rows dropped" counts those Units and points to the Units section for the rest, and the
  late-starter words are one function there and in the Units section. Spec: the guide says that an estimate counts its
  missing Units only for a count, "happened" or a duration; the duration's Lineage is in the table above.
  `guide.html` rebuilt. Declined or left:
  - The re-export in `steps_effects.py` stays: `dashboard.py` reads it there, and the Dashboard is 66's.
  - The late starters' warning keeps its own words: it says how "too late" is counted, which the Report's two don't.
  - No sentence after an estimate for a measured or keyless column with missing values: the Units warning counts them,
    and the estimate leaves such Units out as it does for any missing value.
  - The byte check compares commits, so it runs once this phase's work is committed, by the finish phase. Expect the
    new record fields and the Nodes' table's new columns beside the wording.
- Memory of finding keys written two ways: `_node_spelling_of` no longer copies the keys or looks up a 64-bit count for each.
  Its own traced peak, on 100,000 and 400,000 keys, went from 14.7 and 14.2 bytes a key to 10.0 and 10.0.
  `test_units.py::test_finding_keys_written_two_ways_scales_with_the_keys`, run alone (`--full -n 0 -rP`), at 250,000 and
  500,000 keys: time 2.34 times (bound 2.5), traced peak 72.4 and 90.2 MB, so 17.8 MB more (bound 80). The same test by
  Nodes, 4 and 8: time 1.08 times, 30.8 and 41.6 MB. The growth alone was 18 MB before too, so the copy isn't shown to
  be the cause of the two 88 MB readings, which came only in parallel runs. Cause still not found.
- 2026-12-24, wording phase, second reading. The beginner reader's second report is
  [reports/90-beginner-reader.md](../reports/90-beginner-reader.md), verbatim. It replaces the first reading at the
  same path, which commit 11691d82 holds; stop numbers above are the first reading's. Fixed, with the table above
  updated: 1 (the 14-word opening comes once), 2 ("that"), 4 (the guide says that a category's levels have wider
  intervals), 5 (a semicolon between the lists), 6 (the sum written out), 8 ("route" explained), 9 ("the two" named),
  10 and 11. `guide.html` rebuilt. Left for the user, as they change what a sentence claims: a total of the
  Units left out and that the groups overlap (1), "and none that counts" (2), "for every Unit left" (3), the exception in
  `CHANGES.md` (4), the names of the Split parts (7), and "claims a change only where one is clear" and "only less
  precise".
- 2026-12-24, fix phase. `dashboard.html` rebuilt again, for the wording phase's last words.
- 2026-12-24, fix phase. `test_interactions.py::test_rulefit_time_and_indicator_memory_when_rules_double` failed once in the
  workflow's run (3.50 times, bound 2.5). Run alone five times (`--full -n0`) it passed each time: 2.07, 2.01, 2.35, 1.82
  and 2.04 times. This ticket changes neither `interactions.py`, the test nor `scaling.py`, so nothing was changed for it.
- 2026-12-24, finish phase. This ticket's commit is 5e264d0f. The
  [byte check](../../byte-check/689c9e47-5e264d0f.md) against 689c9e47 finds 17 of 2,962 files that differ. The
  difference it shows for each is this ticket's wording or the record's new `units_without_outcome_time`, 0 there. It
  shows one difference a file, so a later one in those 17 isn't ruled out; the other files, among them every table but
  `confirmation-late.csv`, are the same. The example Study has no untimed outcome, so the tests show the result change.
- For the user: whether this result change moves the Toolbox version, and the reader's stops left above.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Whether an interval holds 0 | `intervals.holds_zero` (0.5's 90) |
| Which rule keeps an exposure from being estimated within a column's Segments | `graph.ruled_out_by` (0.5's 90) |
| Whether the graph search found a Causal graph | `graph.is_searched` (0.5's 90) |
| "it is" or "they are" for a count | `wording.they_are` (0.5's 90) |

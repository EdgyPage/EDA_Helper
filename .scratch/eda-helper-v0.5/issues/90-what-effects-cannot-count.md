# 90: What effects can't count is missing, and its readers' stops

Type: task
Status: open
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
  | Units: untimed events warning | "... no later than its Unit's outcome." | adds "That leaves 2 Units with no value for pick: happened. An estimate that uses such a column leaves those Units out." | 85: 1 |
  | Lineage of a count, and of "happened" | "0 for a Unit with none"; "no for a Unit with none" | "0 [no] for a Unit with no event there that could count, and missing for a Unit that had an event there with no time ..." | 85: 1, claims |
  | Units: outcome with no time warning | ends "left out of every estimate." | adds "If a blank shipped_at means that the Unit hadn't got there yet, take its row out of that dataset ..." | 85: 4 |
  | Units: no time column warning | "couldn't be checked against the outcome or the edges." | adds ": they all count, and some may have come after their Unit's outcome." | 85: 5 |
  | Nodes' table caption | events of Units left out in no column | a column "events of Units left out" where there are any, and what it, a missing end time and the events that count are | 85: 2, 6 |
  | Units section | Units with no outcome time only among the warnings | "7 Units reached deliveries, the last Node, with no time in dispatched_at ... so the count above doesn't include them." The late starters' sentence says the same of the count | 85: 7 |
  | Units section, keys written two ways | "some weren't matched" | "2,851 Units seem to be there under another spelling ... If those are the same Units, the 8,851 counts each of them twice" | 83: 1, claims |
  | Keys warning | "so each such Unit counts as two" | "so if they are the same Unit, it would count as two" | 83: claims |
  | Keys warning, keys of one dataset | "But 3 different keys at order would then be the same as another key at the same Node" | "But 3 different keys at order, such as "A-01" and "A01", would then no longer be told apart" | 83: 5 |
  | Caption of what the run read | "with the share that hadn't reached the last Node and each warning about the data's times" | "with the share that has no outcome at the last Node, the Units left out, and each warning about the data's Unit keys and times" | 83: claims |
  | Several rows a day warning | "takes its day's last row (...)" | adds ", or the last one up to its outcome" where an outcome time is checked | 84: 1 |
  | Dates-only warning | ends "may have come after it." | adds "Attach times of day. Or set the Run file's effects.keyless_lag_days to 1, which reads the day before instead." | 84: 2 |
  | Later row warning, with follow-up days | "or after the end of the Unit's 30 follow-up days, isn't read ..., since the outcome was already settled by then" | "or after the end of its 30 follow-up days, whichever comes first, isn't read for that Unit" | 84: 3, claims |
  | Later row warning | "so no value from staffing" | adds ": an estimate that uses it leaves them out" | 84: 4 |
  | Every claim whose interval holds 0 | "changes scrap by 0.01" | "shows no clear change in scrap: the estimate is 0.01" | 86: claims |
  | After an estimate | nothing on a missing count | "400 Units had a visit to Inspection with no time, so their number of visits before the outcome isn't known. This estimate uses that number, so it leaves them out." | 85: 1 |
  | Run plan evidence | a sentence a graph on "the groups of reworked", then "often because the exposure may change the column. For a graph you drew, the Report gives each reason." | each exposure and column once, with every graph that rules it out, "within the Segments of reworked", then the three reasons, at least one of which rules each out | 86: 3, 11 |
  | Run plan evidence, a searched graph | listed only some columns | "Under causal-graph-4, which the graph search found, the run estimates over every Unit only, and within no Segment." | 86: 4 |
  | Run plan table caption | "estimates within every group, however small, of a column the graphs allow ... It is 0 for a column they allow for none" | "once for each Segment, however small, of a column that a graph you drew allows ... It is 0 for a column no such graph allows" | 86: 5 |
  | Run plan groups table caption | "An effects run estimates within every group, however small" | "An effects run estimates within a group however small it is", since a graph may rule a group's column out | 86: 5 |
  | Guide, total-effect model: a count, "happened" | a Unit never there only | adds what a visit with no time does to each | 85: 1 |
  | Guide: events with no time | "what can't be placed in time is left out" | "an event with no time is left out, since nothing shows that it came before the outcome", with the Units it leaves with no value | 85: 3, claims |
  | Guide: outcome with no time; no time column | the rule alone | what to do about a blank date; why a missing column keeps every event | 85: 3, 4 |
  | Guide: a Node with no Unit key | "every Unit passing on one day shares its value"; no value | "Units passing on one day share its values, or most do"; its Units leave the estimate; a lag of one day | 84: 2, 4, 7 |
  | Guide: the share with no Target | "the share that didn't" | "the share with no outcome there", some of whom may have their key written another way | 83: claims |
  | Guide: how to read it | nothing on an interval that holds 0 | what "shows no clear change in" means | 86: claims |
  | Guide, adjustment sets | "Looking within one level of a Grouping or Period column"; "within a column's levels" | "Looking within one Segment"; "within the Segments of a column" | 86: 11 |
  | CHANGES.md | "within groups the cause can change"; "leaves out what it can't place in time" | "within groups that the drawn graph says the exposure may change"; "leaves out events and outcomes with no time", with fewer Units | 86: claims; 85: 9 |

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

# Describe's capability, Pareto and top terms

Type: task
Status: resolved
Blocked by: 03, 04, 08, 12

## What to build

In describe:

- capability as a section beside a column's control chart, for each `capability:` name;
- each category column's level counts drawn as a Pareto, replacing the plain bar chart;
- the top terms of each free-text column by each Grouping column's levels (R11), found on
  Training and checked once on Confirmation, under the privacy floor.

## Files

- eda_helper/steps_describe.py
- eda_helper/report_describe.py
- tests for each

## Implements

D35 Q1, Q4; D40 Q22.

## Done when

- The Example describe Report shows capability, Paretos and top terms.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


- Tests phase: `tests/toolbox/test_steps_describe.py` (the Example run now states `capability:travel_minutes::60`; capability, top-terms and privacy tests on a written Clean dataset `clean-notes-1` with a free-text `notes`, run through every describe step in order by `describe_steps_of`) and `tests/toolbox/test_report_describe.py` (a Pareto per category, no `level-counts` chart, capability after its measure's weekly chart with the `process-capability` link, top terms cited with the `top-terms` link and no raw text) test the seams `steps_describe`'s step results (Artifacts `table:capability-<column>` with `measure`/`estimate`/`low`/`high`, share outside spec first; `table:top-terms*` one per free-text and Grouping column, titled with both) and `report_describe.describe_report`. Not tested: top terms in the Example Report, since the Example has no free-text column and `eda_helper/example.py` is outside Files.
- Implement phase (2nd pass): the code already linked `process-capability` and `top-terms` through `_available_guide_links`, but the committed `eda_helper/guide.html` lacks both entries until 35 rebuilds it (35 only), so `tests/toolbox/test_report_describe.py` now builds the guide page afresh from `docs/guide/` for the whole file (a module-scoped autouse fixture patching `report.PAGE` and `eda_helper.guide.PAGE`), as `test_report_effects.py` does; no expectation changed. Both test files: 67 pass. For 35: rebuild `guide.html` so the Example describe Report links both entries.
- Review fixes: done: `read`/`made`/int `read` renamed `request`/`tables`/`rows_read`, the `capability:` string `name`; the Report finds each capability by its request's `column` and `artifacts.artifact_of` (no title stripping, no `next(...)`, no `pop`); both conditional expressions are `if`s; one `_split_units_of` and `_part_rows` replace the repeated part and Units reads. Both test files: 67 pass.
- Declined, Standards 1: `_capability_reading_of` stays private: `test_steps_describe_adds_no_public_function_but_its_steps` holds `steps_describe`'s public functions to its steps, and `_strongest_rows` is imported the same way.
- Declined, Standards 3 (one parse): `capability_limits` is in `eda_helper/run_file.py`, outside Files; returning the column from it is for its owner (left for the maintainer).
- Declined, Standards 6: a counts-based Pareto entry belongs in `eda_helper/charts_quality.py`, outside Files (left for the maintainer); the codes rebuilt are at most the levels table's rows, one int32 each.
- Declined, smells: the request stays a dict, since an Artifact's data is what the Data packet writes; the Report reads the Clean dataset to draw the capability graph, since the graph needs every value and an Artifact holding them would cost a copy of the column; the steps stay as the workflow table fixes them.
- Spec answers: the Example's Run file states no `capability:` name and the Example has no free-text column, and `eda_helper/example.py` is outside Files (left for the maintainer); Paretos are capped at `CHARTS_DRAWN` as the weekly charts are, with a sentence saying so; a Grouping column is a category by the Run file's rules, so the type filter only skips what can't be grouped; the beginner reader's report is the finish phase's, with `guide.html` rebuilt at 35.
- Wording: the [beginner reader report](../reports/16-beginner-reader.md) (its scratchpad paths written as `<scratchpad>`). Fixed: a top-terms table with no word shows, cited, a caption saying none passed (interval above 0 and the privacy floor) in place of an empty table, so its caption no longer claims words were found (stop 1, claim 5); the capability and top-terms captions are no longer printed above their tables as well as in them (stop 3); "(R11)" gone from `row_groups`'s docstring (stop 5); "checked once" is "read again" and "none is a significance test" (stop 6); the caption names the Confirmation log-odds ratio as the last column, not `confirmation_log_odds` (stop 7); a lead sentence before the Paretos (stop 11, part); the capability refusal says "number column (a measure)" (stop 13). Both test files: 67 pass. Left for the user: stop 2 (headings for capability and top terms; the `group` column, pinned by the tests phase and made by `text_features`), stop 4 (step titles, `eda_helper/workflows.py` and `docs/workflows.md`), stop 8 (interval column names across modules), stop 9 (packet link text, `report.py`), stop 10 (`capability.py` precision), stop 11's guide entry and "Wilson" (`docs/guide`, `charts_quality.py`), stop 12, and the claims in `capability.py` ("the process shifted") and `docs/guide/process-capability.md` and `docs/guide/top-terms.md`.
- Outside Files (caller): `eda_helper/workflows.py`'s describe Steps now give `row_groups` and `weekly_charts` the `objective.confidence` (and `suite.add`) reads their new work takes, and `docs/workflows.md`'s step table says the same.

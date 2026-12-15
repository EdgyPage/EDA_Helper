# Separate analysis choices from Topic selection

Type: task
Status: resolved
Blocked by: -

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q5–9, 12, 23, 51, 56, 58, 61–62

Define validated settings for full Explore or EDA alone, Training or explicit whole-population Describe, optional preparation comparison, Topic selection and configurable page and working-memory budgets. Keep export selection independent. Document the contract for downstream tickets.

## Files

- `eda_helper/run_file.py`
- `eda_helper/rules.json`
- `tests/toolbox/test_run_file.py`

## Done when

Absent settings choose full Explore, Training Describe, all applicable Topics and 5/10 MiB page thresholds. Test invalid combinations, unknown Topics and budget boundaries. A presentation-only edit leaves analytical inputs identical.

## Answer

Use `analysis.explore` for full Explore (`full`) or Training EDA alone (`eda`).
`analysis.describe` defaults to `training` and accepts `whole_population` by
explicit choice. Set `analysis.compare_preparation` to true to request the
Raw and Clean comparison. It defaults to false.

`report.topics` selects what to generate and `report.export_topics` independently
selects what to export. Each defaults to `null` for all applicable Topics. Use
`[]` for none or a list of unique registry keys. Set `preferred_page_mib` and
`warning_page_mib` in positive whole MiB (defaults 5 and 10). The warning
threshold can equal or exceed the preferred size. Set `memory_share` above
zero and at most one (default 0.25). These settings live under `report`.

`analytical_inputs` keeps analysis choices and excludes presentation choices.
Run file and Dashboard checks cover defaults, validation, saved hashes and
presentation independence. Focused fixes and the coordinator's standard run
passed. The coordinator will run the Luna dev round after integration.

## Comments

- Tests phase — `test_run_file.py` covers defaults and older files, analysis choices, invalid settings and Report selection through starting, checking, writing, reading, hashing and `analytical_inputs`. The new sections are absent on the base. Tests assume a 25% default memory share and allow equal page thresholds.
- Implementation — Defaults live in the shared rules. Topic lists are independent, null selects all applicable Topics and [] selects none. Page sizes use positive whole MiB. The configurable memory share defaults to 25%. `analytical_inputs` omits Report settings, Graph requests and the earlier Report comparison. The focused Run file tests passed with 02’s Topic registry. Coordinate Dashboard validation and regeneration with 26 before integration.
- Near fix — Brought forward 26’s field definitions and JavaScript validation in `eda_helper/dashboard.py`. Workflow reads still determine visibility. Ticket 26 retains guidance and end-to-end editing checks.
- Regenerated `eda_helper/dashboard.html` with `-m eda_helper.dashboard`.
- Updated `tests/toolbox/test_dashboard.py` with Node 22 hashes and validation results. The script initially accepted six invalid choices and now matches Python. All 95 Dashboard tests passed.
- The user delegated the memory share and requested no assumption of multiple cores.
  Use the configurable quarter share and render sequentially by default. See 13.
- The Dashboard's saved Run file in `tests/toolbox/test_dashboard_graph_and_plan.py`
  now includes both sections as printed by Node 22.3.0. Checked canonical rules
  formatting and exact Dashboard parity. The network fit growth test passed in
  isolation at the original workload after missing its bound during concurrent suites.
- The new Run file sections require 02's Topic registry. Integrate this ticket after 02.
- Spec review — Python now accepts safe integral floats for both page sizes using
  the Suite count conversion. The Dashboard test reproduced both refusals before
  the fix and now checks acceptance and the saved Run file hash for 5.0 and 10.0.
- Standards review — Both validators use the Topic example, page minimum and
  memory bounds from rules.json. Named each problem list for what it checks,
  used an f-string for Topic help and regenerated the Dashboard.
- Brought the Run file part of 30 forward. Copilot 02 now covers both sections.
  Added held-out T0217 before tuning and dev T0218 in its paired task file.
  Updated task counts in `docs/copilot-eval.md`. The shared instruction checks
  distinguish the Report filename in the definition from invented Run file keys
  in 02, 12 and 13. All 465 focused checks passed. The coordinator owns Luna rounds.
- Review of Copilot 02. Clarified Derived sets and Topics and marked JSON literals
  as code. Dev case T0218 now asserts distinct generation and export lists. TOML
  cannot express a null expected value for T0217, which remains held out and
  unchanged. The focused Copilot checks passed after revision.
- [Beginner reader](../reports/03-beginner-reader.md) flagged the missing Topic key
  source, EDA rows and comparison evidence. Pointed Copilot 02 to the registry,
  clarified both Dashboard fields and regenerated the Dashboard.

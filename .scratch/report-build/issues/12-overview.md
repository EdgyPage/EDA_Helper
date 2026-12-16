# Summarize findings and navigate by Topic

Type: task
Status: resolved
Blocked by: 04, 06, 07

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q1–4, 13, 24–25, 45, 62–63

Build the new overview with cited principal findings, limitations, warnings and a Topic index. Distinguish completed, excluded, inapplicable and failed analysis. Provide Topic-first navigation, then Targets, and both measure and group routes for forecasts. Surface exposure uncertainty.

## Files

- `eda_helper/report_overview.py` (new)
- `tests/toolbox/test_report_overview.py` (new)

## Done when

Exclude a Topic containing a material warning and show it beside the affected finding and in the overview. Test a missing required page versus a failed analysis, no dead navigation, shared results once and no disclosure of unrelated excluded detail.

## Comments

- Tests exercise `render_overview` at the publisher boundary. Supply ordered plans,
  rendered pages by Topic, the evidence index and principal findings. Supply exclusions,
  reasons for inapplicability and analysis failures separately. Attach material warnings
  and limitations to affected findings before filtering. Pass prior exposure records.
- `render_overview(plans, *, pages, index, findings, excluded, inapplicable, failed,
  exposures)` returns HTML beside the Topic pages. The last four inputs default to
  empty. `Finding(topic, text, evidence)` names the owning Topic and evidence key.
  Optional warnings, limitations and targets are tuples. Forecasts supply measure
  and group. Ticket 15 verifies files and anchors on disk. Focused pytest stopped
  at collection because `eda_helper.report_overview` is absent.
- Registered `report_overview` in the pages layer in `tools/toolbox_registry.py`.
- Added the explicit module import to `tests/toolbox/test_public_names.py`.
- The publisher supplies principal results with material qualifications attached.
  Only visible findings resolve citations. Exclusion hides failure details too.
  Each Topic lists Target links and forecast routes sorted by measure and by group.
  The exposure history reads the shared record so the pages layer stays
  independent of the Study runner. Ticket 15 owns file and
  anchor verification and the final entry filename in the same folder.
- Focused pytest passed 208 cases across the overview, public names and Toolbox
  registry. Ruff passed on the four Python files with `--no-cache`.

- Near check fix. `Finding` requires keyword arguments and the overview resolves
  citations from `paths.OVERVIEW`. All 210 focused cases passed with `--full -n 0`,
  including the failing one-way check, public names and registry. Ruff passed.
- Run `.venv/Scripts/python -m pytest tests/toolbox/test_report_overview.py --full -n 0 -rP`.
  With one EDA page, one Target and shared evidence prepared outside timing,
  2,048 and 4,096 findings produced 2,048 and 4,096 citations and one Target
  link each. Five paired renders took 1.38 to 2.65 times as long at double
  the count. The median passed the 2.5 bound. Traced Python peak rose from
  1,556,063 to 3,101,215 bytes including the returned HTML. These measurements
  cover fixed-width findings and a single shared route.

- [Beginner reader](../reports/12-beginner-reader.md) found identical Target links
  to different evidence. The index now identifies the numbered principal finding
  for each such link across Targets, measures and groups. Shared destinations keep
  one link per label, using the first matching finding.

- Spec review. The regression showed three copies of a finding across two Targets.
  Matching Topic, evidence key and text now produce one citation and one finding
  with every route and each distinct warning and limitation in input order.
- Standards review. Moved `Exposure` from `report_exposure.py` to `records.py` so
  the Study and overview use the same frozen record without a Protocol.
- Standards review. Ambiguous route labels use an f-string and `text.number_text`.
- Ruff passed and 269 focused tests passed with `--full -n 0`. Repeating the
  overview workload above after grouping gave 1.91 to 2.09 times the runtime
  and traced peaks of 1,876,279 and 3,880,071 bytes. Citation and Target link
  counts stayed the same.

- Added the shared Exposure fields in order to `tests/toolbox/test_records.py`.
- Standard check fix. One loop collects distinct warnings and limitations in
  first-seen order. Both failed checks and all eight overview tests passed with
  `--full -n 0`. Ruff passed on both changed Python files.

### Rows for the one-function table

| Task | The one function |
| --- | --- |
| The Report overview with cited findings, prior exposure and Topic navigation | `report_overview.render_overview` (12) |

## Answer

The overview cites each shared finding once and keeps its material warnings and
limitations beside it even when the source Topic is excluded. It shows prior
exposure and uncertainty, then links completed Topics by Target and forecasts by
measure and group. Excluded, inapplicable and failed Topics have no links.
A missing required page stops rendering.

Near passed 4,416 cases on the first run. The remaining case and both failures
from standard passed on targeted reruns after fixes. The growth check passed.
The Comments record the review fixes and the reader's navigation finding.

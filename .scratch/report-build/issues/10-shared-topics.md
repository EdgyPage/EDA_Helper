# Build reusable analytical sections

Type: task
Status: resolved
Blocked by: 06, 07

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q5, 8, 10, 14, 29, 32, 35, 38, 42–43

Provide common rendering for EDA, Data quality, Data stability, Process performance and repeated statistical sections. Share layout and meaning across Workflows while retaining Workflow-specific evidence. Distinguish observed collinearity from pruning, drift from control charts and declared hypotheses from held-out checks.

## Files

- `eda_helper/report_shared_topics.py` (new)
- `tests/toolbox/test_report_shared_topics.py` (new)

## Done when

Render the same evidence in two Workflow contexts. Show shared results once, label the population, show derived origins and carry diagnostics warnings beside affected claims. Test absent evidence and a capability result with no control chart.

## Comments

- Tests phase. `shared_sections(topic, findings, *, population, evidence)` takes a
  registered Topic and EvidenceIndex and returns a list of report_pages.Section,
  one per distinct finding. Each `Finding(section=..., claim=...)` carries a
  registered section key and saved Claim, with optional tuples of LineageEntry
  in `origins` and diagnostic strings in `warnings`. Workflow context goes to
  render_topic. The seven cases cover Describe and Explore overlap, absent and
  missing evidence, quality, drift, capability without a chart and Confirmation.
  Focused pytest stopped on the missing report_shared_topics module at collection.
  Ruff passed on the test file.

- Implementation. Workflows supply saved Claims and Lineage entries in contribution
  order. Each distinct heading and body travels as one Section, including the
  population, warnings and evidence links. Capability always explains why a
  control chart matters, without assuming that a chart exists for this measure.
  The Report shell formats numbers and assumptions. Supply the run's level for
  intervals and pass ReportLinks.ledger_anchors for ledger rows.
- Registered the module in the pages layer of `tools/toolbox_registry.py`.
- Imported it explicitly in `tests/toolbox/test_public_names.py` for isolated checks.
- Focused pytest passed all 162 shared Topic and public name cases with one
  process. Ruff passed on the module, registry and both test files.

- Addressed both [beginner reader stops](../reports/10-beginner-reader.md).
  Confirmation explains the score was measured again on held-out rows. Links
  display the saved Evidence label, falling back to the key for unlabeled entries.
- All eight checks passed with `.venv/Scripts/python -m pytest tests/toolbox/test_report_shared_topics.py --full -n 0 -rP`.
  Ruff passed on the module and tests. With one link per distinct finding,
  doubling from 1,024 to 2,048 rendered sections gave elapsed ratios of
  1.66–2.15 across five pairs (median 1.97). Peak traced allocations grew from
  480,291 to 1,027,963 bytes. The measurement covers section assembly with
  fixed-length claims and a prebuilt index.

- Review fixes. The Spec review found that a ledger ID could resolve to an
  Artifact and a bare guide name could miss its method. The saved Claim test
  uses the run's ledger mapping and ticket 11's index shape to check all three
  links, including both forms of a guide name. Verify together with ticket 11
  at integration. A second regression checks notes keep their section keys
  after findings move or disappear. Keys now use the Topic, population and
  saved finding independently of headings and page destinations.
- Standards review. Added EvidenceIndex.label in `eda_helper/report_evidence.py`
  with an explicit fallback and used wording.joined_as_list for Raw columns.
- Near passed 4,419 checks before the review fixes. Afterward Ruff and 78
  focused checks passed with `--full -n 0` across shared Topics, Evidence,
  standards and the registry. Doubling from 1,024 to 2,048 sections with one
  link each took 1.80–2.67 times as long across five pairs (median 2.16).
  Peak traced allocations rose from 547,296 to 1,161,560 bytes.

### Rows for the one-function table

| Task | The one function |
| --- | --- |
| Building shared Topic sections from saved findings | `report_shared_topics.shared_sections` (10) |

## Answer

Describe and Explore can render the same saved findings once per Topic with
the population, derived column origins, warnings and evidence links beside
each claim. Stable section keys keep Analyst notes attached when findings move.
The capability section explains why readers need a control chart to assess
stability even when the run supplies no chart.

Near passed 4,419 checks and standard passed. The Comments record the growth
measurements, review fixes and reader report. Integration with ticket 11 will
check the links against its evidence index.

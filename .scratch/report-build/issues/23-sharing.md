# Export selected Topics with verifiable evidence

Type: task
Status: resolved
Blocked by: 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q19–22, 60–64

Provide selective offline sharing using the dependency index. Rebuild the selected overview, links, notes and library for the included material. Preserve material warnings and disclose exclusions. Inspect whole shared files for unrelated evidence before inclusion.

## Files

- `eda_helper/report_share.py` (new)
- `tests/toolbox/test_report_share.py` (new)

## Done when

Move a partial export away from the Study. Verify indirect inputs, local links and citations, no unrelated notes or model files and one copy per shared Artifact. Refuse unverifiable exports and explain missing dependencies. No analytical calls.

## Comments

- [Beginner reader](../reports/23-beginner-reader.md) reviewed the migration wording.

- Tests phase at 3fc5083. Exercise `report_share.export_topics(run_folder, destination,
  ["eda"])` on the generation selected by `published_generation`. Move the export,
  check the overview, library, links, notes, warning and shared indirect input,
  and refuse missing evidence or a whole file shared with an unrelated result.
  The fixture supplies the indirect edges in publication.json. The three focused
  pytest cases reached the missing report_share import after publication.
- Implementation at 3fc5083. Registered report_share in tools/toolbox_registry.py.
  With maintainer approval, report_publish saves the overview's Topic questions,
  statuses, findings and exposure records. report_overview accepts saved Topics,
  report_evidence exposes the selected dependency closure and report_library
  records individual test, Lineage and guide dependencies alongside full sections.
  Older publications lacking overview metadata are refused.
- The 88 focused sharing, publication, overview, library, evidence and registry
  cases passed. Ruff passed for the changed modules and registry. A manual check
  using the library fixture verified each test row in isolation with its own
  Lineage and guide links, full Methods, full Lineage and a single guide entry.
- Review limits. The export preserves Finding warnings and limitations. It omits
  free-form opening and comparison HTML that could reveal excluded claims.
  Cross-Topic links to missing pages cause refusal. Detection of mixed packet
  files depends on the publication index identifying their contents.
- Review fixes. report_publish records final packet and library hashes and a
  requested graph's source table. A real calibration graph now exercises the
  indirect input. Changed CSV or ledger contents, aliases and incomplete Topic
  selections for a mixed Artifact prevent publication of the copy. The hashes
  assume the original publication index is trusted.
- report_library owns fragment boundaries and rejects unmatched anchors.
  Sharing uses EvidenceIndex.label and omits the run-wide name inventory,
  including an excluded name matching the CSS property width.
- report.py records plain qualifications and the Topics in a mixed Artifact.
  report_describe.py supplies the whole-population limitation. report_explore.py
  and report_explore_models.py preserve winner warnings and identify preparation
  profiles containing Data quality and EDA evidence. test_report_describe.py and
  test_report_explore.py exercise those producers.
- tests/toolbox/explore_walks.py removes the exact copied stub before rerunning
  a changed walk or rebuilding its Report. The historical Report guard stays
  intact. All seven tests in test_report_explore_narrowed.py and
  test_report_explore_99.py passed with --full -n 0. Ruff passed on both files
  and the shared walk helper.
- charts_findings.py now says “mean predicted chance” in the calibration caption
  so the graph export passes the wording check.
- Reader responses. The docstring gives an EDA example and explains the notes,
  supporting files and whole-folder handoff. The refusal names run.rebuild_report()
  for older publications. The index distinguishes exclusions from this shared
  copy from exclusions in the original run.
- Run test_report_share.py with pytest --full -n 0 -rP. One EDA export per
  measurement, with 16,384 then 32,768 run-wide names, took 1.09× to 1.59×
  across five paired runs. Peak traced allocations rose from 1,055,689 to
  2,104,265 bytes. This measures name growth at a fixed page and evidence count.
- tests/toolbox/test_public_names.py imports report_share for module coverage.
  The five package names and public Study and Run methods remain unchanged.
- Near fixes. report_library preserves the published ledger wrapper and replaces
  its rows. report_share flattens page groups with itertools.chain. The public
  names, one-way, standards, sharing and library modules passed 220 tests with
  one symbolic-link case skipped on this machine. Ruff passed.

## Answer

`report_share.export_topics` builds a movable folder from the published Report.
It rebuilds the overview and Evidence library for the selected Topics, keeps
their notes and qualifications and copies each required Artifact once. It
checks the files against the trusted publication index and refuses missing,
changed or mixed evidence that would make the selection unsafe to share.
The export runs no analysis.

Near recorded 5,588 passes and the six corrected cases passed on rerun.
The seven Explore cases that failed in standard passed with `--full` after
the walk fixture fix. All five focused Workflow qualification checks passed.
The review responses, reader report and growth measurements are linked or
recorded above.

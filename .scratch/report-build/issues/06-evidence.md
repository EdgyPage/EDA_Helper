# Resolve citations and evidence dependencies

Type: task
Status: resolved
Blocked by: 02

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q19–21, 46, 53, 64

Build one index linking claims, section IDs, Artifacts, chart data, methods, Lineage and indirect dependencies. Resolve relative destinations from each page and compute the evidence closure for selected roots. Store each underlying Artifact once.

## Files

- `eda_helper/artifacts.py`
- `eda_helper/report_evidence.py` (new)
- `tests/toolbox/test_report_evidence.py` (new)

## Done when

A diamond of shared dependencies yields one copy. Test moved pages, missing required evidence, cycles, external and escaping paths, duplicate labels and independent runs. A broken required link prevents publication.

## Answer

Each run's EvidenceIndex builds relative links from the citing page and collects
each required file once, including companion files and indirect dependencies.
Before publication, verification rejects cycles, missing evidence, paths outside
the Report and cited sections that are missing or appear more than once.

The standard check passed. The near check passed 4,407 cases and both failures
passed on rerun after fixes. All 16 evidence tests passed, including scaling.
The Comments record the Spec and Standards review fixes. This change is internal.

## Comments

- Tests in `tests/toolbox/test_report_evidence.py` exercise `artifact_evidence` and `EvidenceIndex.files`, `href` and `verify` for selective export, shared dependencies, missing chart data, broken or cyclic citations, unsafe destinations and moved sections across runs.
- Registered `report_evidence` in the pages layer of `tools/toolbox_registry.py` per the map. The index reuses `artifacts.packet_path_of`, follows selected dependencies iteratively and parses each cited page once per verification. Generated paths use literal ASCII letters, digits, underscores, dots, hyphens and tildes within components. Verification rejects destinations that resolve outside the Report folder.
- All 59 focused evidence and registry cases passed. Ruff passed on the module and registry.
- Added explicit imports of `report_evidence` and `report_exposure` to `tests/toolbox/test_public_names.py` so the module check runs independently. Wrapped two link assertions without changing their expectations. The isolated import check and repository Ruff check passed.
- Spec review added missing and duplicate section cases on an existing moved page with a valid section left at the old destination. Both prevent publication. A separate check counts one HTML parse for two sections sharing a page.
- Standards review made ID and fragment checks explicit and formatted the relative link with an f-string. Checked `paths.PACKET_FOLDER` and `artifacts.ARTIFACT_ID` against the path rules. The diamond test verifies the paths against files from `write_artifact`. Windows device names remain reserved.
- Ran `.venv/Scripts/python -m pytest tests/toolbox/test_report_evidence.py -n 0 --full -rP` (16 passed) and Ruff on both files. Five paired runs of `verify` with one root and fixed one-section pages excluded index construction. Doubling direct dependencies from 4,096 to 8,192 on one page took 1.86–2.01 times as long and raised traced peak from 1,019,308 to 2,631,740 bytes. Doubling pages from 64 to 128 with 1,024 dependencies took 1.85–3.95 times as long and raised peak from 274,590 to 296,074 bytes. The timing check uses the median. An initial runtime-ratio bound on memory failed for dependencies, so the test budgets 512 bytes per additional node or page to allow for set resizing. These measurements cover only these workloads.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Recording an Artifact and its companion files for a Citation | `report_evidence.artifact_evidence` (06) |
| Linking a page to a Citation | `report_evidence.EvidenceIndex.href` (06) |
| Collecting the files needed for selected claims | `report_evidence.EvidenceIndex.files` (06) |
| Checking selected files and cited sections before publication | `report_evidence.EvidenceIndex.verify` (06) |

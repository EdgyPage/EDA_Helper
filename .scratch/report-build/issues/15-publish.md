# Verify and publish a complete generation

Type: task
Status: resolved
Blocked by: 09, 11, 12, 13, 14

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q13, 16, 46–49, 62–63, 65–69

Connect a shared publisher to the runner. Build a candidate set, verify required pages, anchors, notes and evidence, then switch the entry point to the complete set. Preserve the previous pages and their evidence until success. Record potential exposure for findings made available, including previews. Introduce a transition path only while Workflows move.

## Files

- `eda_helper/run.py`
- `eda_helper/report.py`
- `eda_helper/records.py`
- `tests/toolbox/test_run.py`

## Done when

Inject interruption, bad link, missing evidence and failed render. Reopening the last successful generation still resolves its own evidence. Retry publishes one consistent set. A note-only rebuild runs no analytical step. Tests distinguish unavailable history from a clean history.

## Comments

- [Beginner reader](../reports/15-beginner-reader.md) reviewed publication and recovery.
  Clarify the run folder, explain missing evidence and identify broken Citations.
- Spec review. All 12 publication cases passed, including four added for a link
  that would break when the overview moves, changed evidence on retry, selection
  retaining an unchanged Topic and a graph with only its second placement shown.
- Standards review. With 4 MiB available and a quarter share, doubling 700,007-byte
  Topics from eight to 16 initially raised traced Python peak allocation from
  9,862,896 to 15,504,981 bytes. After using available memory and releasing batches,
  peaks were 4,940,795 and 4,950,240 bytes. Five paired time ratios ranged from
  1.39× to 1.86× with a 1.72× median. The share bounds estimated active rendering
  work. Total allocations also include verification, packet and page overhead.
  Four Topics at 4 and 64 MiB produced identical HTML after normalizing the
  generation name. See `test_report_publish.py` with `--full -n 0 -rP`.

- From 04, pass `replacing=True` to `record_exposure` when replacing a Report.
  Keep missing older records visible. Resolve the dependency on `run.runs_of` and
  `run.REPORT_FILE` before importing `report_exposure` in the runner. Verify that
  interrupted publication cannot erase earlier exposure history.
- From 09, scope changes invalidate checkpoints. Test replacing full Explore with
  EDA-only Explore and population Describe with Training-only Describe. After
  publication, the current packet must contain no leftover files from the wider
  scope. A failed replacement must leave the prior generation intact.
- Tests phase at `9817b1a`. The maintainer approved `workflows.py` for the
  Report return type and `report_exposure.py` for the runner dependency and
  detection of earlier overviews. Keep existing imports of ExposureScope usable
  if moving its definition to records.
- Migration contract for 16–22. Return `report.ReportPlan(context=..., findings=...,
  previews=...)` from the Workflow's Report function. Context is HTML, findings
  are a tuple of report_overview.Finding and previews a tuple of ExposureScope
  for any held-out results shown. Existing Workflow.topics contributions name
  required steps and supply `renderer(inputs: StepInputs) -> list[Section]` from
  report_pages. Only this return type activates publication until 28. Plan for
  library evidence, Graph gallery placements, charts and scope history alongside
  these inputs. Resolve note identities before selective rendering and retain
  sufficient page dependencies to reuse an untouched Topic without calling its
  renderer. Never reuse a page across a changed scope without checking inputs.
- For 23–26, the run's overview.html is a real overview. Its links address a
  generation subfolder containing Topic pages beside their own packet. Preserve
  that evidence even as analytical steps rewrite the working packet. Replace the
  overview atomically after verification. Remove stale packet files and obsolete
  generations on success. Keep earlier exposure records even after interruption.
- Red with `-m pytest tests/toolbox/test_run.py -k publication -q -n 0` and one
  BLAS thread. Seven cases reached the missing ReportPlan and one found that
  unrecorded overview history appeared empty. Ruff passed after simplifying the
  synthetic link selection. Test scope includes failed renders, absent required
  pages, invalid anchors, missing current evidence, interruption at replacement,
  narrower retries, preview exposure and a note edit with no analytical calls.
- Implementation. Registered `report_publish` in the running layer and in the explicit
  imports in `tests/toolbox/test_public_names.py`. Workflow.report accepts ReportPlan
  or a single ReportPage during migration. ReportPlan accepts `inapplicable` and
  `failed` reasons by Topic, `method_entries`, `rows_dropped` and `lineage` for the
  library. Supply prepared ReportLinks under `links` with any drawings already registered,
  requested (GraphRequest, Chart) pairs under `graphs`, and extra placements by request
  Artifact id under `extra_topics`. Include every exposed result in `previews`.
- For 23–26, `publication.json` beside the Topic pages holds the run and generation
  names, Evidence entries, and per-Topic page metadata, note headings, references,
  hashes and fingerprints. Only the overview switch publishes these files. Generation
  links remain relative to the pages. The runner records exposure immediately before
  replacement, conservatively keeping possible exposure if interrupted at the switch.
- Focused publication checks and the repository tree rules passed with one BLAS thread
  and `-n 0 -p no:cacheprovider`. Ruff passed with `--no-cache`.

- Standards fixes. Publication now uses the configured share of available memory.
  An unknown reading allows one Topic per batch. Estimates use the preferred
  size, visible inputs and verified earlier page sizes. The publisher releases
  both the batch and its last item before requesting the next batch.
- The shared Run file hash now covers the settings that affect retained pages.
  File operations have action names, and one writer saves continuation, gallery
  and library pages and returns their metadata. The Topic record is frozen.
  JSON dictionaries name their contents, the manifest uses indented UTF-8 with
  LF, and string construction uses f-strings. Only an absent ReportLinks value
  triggers creation of default links.
- Reader fixes. Missing evidence identifies the Topic and steps to check before
  retrying. A missing Citation identifies the generated page and tells the reader
  to keep their notes. Both explain that any prior Report remains available.
- The 19 exposure checks passed. Publication, one-way choices, standards,
  Toolbox registry and Ruff checks passed.
- Updated the expected ExposureScope fields in `tests/toolbox/test_records.py`.
  The focused records check passed.
- The runner now directs readers to the run's folder for `overview.html`.
  `tests/toolbox/test_report_publish.py` holds the publisher's growth checks.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Verify and publish a complete Report with its own Data packet | `report_publish.publish` (15) |

## Answer

The runner verifies each candidate's pages, links, notes and evidence before
replacing the run's overview. A failed attempt leaves the earlier Report and its
Data packet usable. The exposure history includes previews and distinguishes
missing records from an empty history. A note edit rebuilds affected pages
without repeating analysis. No Workflow has migrated to ReportPlan yet.

Standard passed. Near recorded 8,579 passes and three skips, and both corrected
cases passed on rerun. All 12 publication checks passed, including synthetic
walks. With the final input estimates, doubling the workload above raised
peak traced allocation from 4,940,136 to 4,950,156 bytes. Time ratios ranged
from 1.60× to 1.93× with a median of 1.90×.

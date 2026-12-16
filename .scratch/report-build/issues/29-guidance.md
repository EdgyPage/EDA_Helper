# Align analyst instructions with the new Report

Type: task
Status: resolved
Blocked by: 28

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q1–70 as applicable

Update terminology and instructions for the new entry point, scope choices, citations, notes, warnings and sharing. Reconcile the glossary with actual behavior. Regenerate affected outputs from their sources. Keep release and version files unchanged.

## Files

- `docs/agents/instruction-rules.md` (read)
- `CONTEXT.md`
- `docs/workflows.md`
- guide sources
- README template
- relevant generated pages and tutorial tests

## Done when

A beginner can follow each changed path on synthetic examples. Verify generated parity, anchors, take-away instructions and named Report versus Data packet. No directions to obsolete Report destinations.

## Comments

- [Beginner reader](../reports/29-beginner-reader.md) reviewed the migration wording.

- The Experiment reader flagged the sample ratio wording in the guide.
  Unequal group counts warrant investigation and do not establish an error.

- The [Describe reader](../reports/17-beginner-reader.md) found that
  `docs/guide/the-split.md` promises Confirmation is opened only at the last step.
  Explain whole-population Describe and its effect on later confirmation.
  Replace transitional notebook guidance with the final overview entry point.

- Tests phase at `5b58f2d` ran the five new checks in
  `tests/repo/test_readme.py` and `tests/repo/test_guide_and_glossary_wording.py`.
  All five failed as expected. The tutorial lacks the run overview paths and
  snapshot instructions, the shipped guide differs from a fresh build, and
  both reader findings remain. Evidence is in `.pytest_cache/t29/red.txt`.
  Run the full README walk after updating its existing checks for headings,
  Lead evidence and the retained Proposal to follow the published Topics.

- Implementation at `5b58f2d` updated the glossary and README, including the
  Study and run overviews, independent scope choices, warnings, notes, the
  Take-away Dashboard and the difference between snapshots and Topic exports.
  The notebook's final step already points at the run's overview.
- Edited `eda_helper/workflows.py`, the source of `docs/workflows.md`, and
  regenerated the page to remove the obsolete Effects destination.
- Regenerated `eda_helper/guide.html` from 230 entries after correcting
  independent-check and sample-ratio guidance. Guide, workflow and focused
  README tests passed (`.pytest_cache/t29/guide2.txt`). Sharing and history
  checks passed apart from the Windows symlink skip (`.pytest_cache/t29/guide.txt`).
- Updated existing README walk assertions for Topic headings by Target,
  Lead evidence and the retained model Proposal in the published pages.
- Spec review clarified that a rebuilt single-file Report cannot supply a
  snapshot or Topic export. Both need the original overview and its generation.
- Standards review kept visitors as the assigned unit throughout the sample
  ratio example and renamed the tutorial helper to `published_page_text`.
- Addressed all three reader stops by explaining what the Report records,
  where to find Topic keys and what the Confirmation badge establishes.
  Regenerated the guide from 230 entries. All 37 focused README and guide
  wording checks passed (`.pytest_cache/t29/fixes.txt`).
- Near passed 5,584 checks and skipped one. Its three failures all passed
  on a focused rerun with `--full -n 0` (`.pytest_cache/t29/near-rerun.txt`).
  Guide parity passed after regeneration, Ruff after wrapping the Explore
  heading list, and the network scaling check with its workload unchanged.
- The full README walk found one stale destination for retained model Proposals
  (`.pytest_cache/t29/walk2.txt`). The tutorial and assertion now use Model
  checks under Diagnostics. All ten walk tests passed on direct replay with
  the saved synthetic walk and all 14 focused README tests passed
  (`.pytest_cache/t29/replay.txt` and `.pytest_cache/t29/final.txt`).
- Standard had one Windows file lock on `part.npy`. The affected check,
  `test_comparing.py::test_two_runs_of_the_example_give_the_section_read_from_their_data_packets`,
  passed on its own with `--full -n 0`.

## Answer

The tutorial now starts at the Study and run overviews and shows how to
choose Topics, follow citations, read warnings and share findings. It
distinguishes the Report from the underlying Data packet and explains which
files a snapshot or Topic export needs. The glossary and regenerated guide
explain when Confirmation findings become available and what a checked
score establishes. Both reviews and the beginner reader led to the changes
recorded above. All ten tutorial checks passed on the saved synthetic walk.

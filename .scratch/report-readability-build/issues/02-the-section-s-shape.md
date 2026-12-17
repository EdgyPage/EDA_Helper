# A section's shape: Headline, How we know, one note, one graph

Type: task
Status: claimed
Blocked by: 01

## What to build

Every section has the same shape (D03, D05, D06, D41).

- `report_pages.Section` gains a Headline (from `report_claims`, or a plain label when the
  section has no single finding) and its essential graph: the graph that shows the number its
  Headline states, its interval drawn where it has one (D41). The rest stay behind Citation
  chips.
- `page.article` writes each section as its Headline, its finding, its graph, then How we
  know folded: method, provenance and caveats, the provenance in small monospace.
- An empty Analyst note shows once a page, as one control, not a box a section.
- D14's criteria 2 to 5 join the shared check.

## Files

- eda_helper/report_pages.py
- eda_helper/page.py (`article`, `figure`, `collapsed`, the CSS)
- tests/toolbox/report_checks.py
- tests for each

## Implements

D03, D05, D06, D41; D14 criteria 2 to 5 ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- Each criterion's check passes on a planted page and fails on one that breaks it.
- Pages stay within ADR 0002's size budget: the build's end-to-end Reports' page sizes are
  compared to dev's before the change, and the comparison goes in the Comments.
- The Definition of done.

## Comments

- 2026-12-17, maintainer, from 01's beginner reader (stop 6): a Headline's pointer names a
  table or a Data packet file, never the section it opens, which would point to itself.

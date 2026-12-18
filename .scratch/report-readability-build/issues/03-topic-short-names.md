# Topic short names, the question as subtitle

Type: task
Status: claimed
Blocked by: 02, 13

## What to build

A Topic is found by its answer (D03). Each Topic in `report_topics.TOPICS` gets a short name
(Causal structure) for the rail, the index and the page title; its question becomes a one-line
subtitle. The six questions `workflows.py` overrides keep their overrides as subtitles.

## Files

- eda_helper/report_topics.py
- eda_helper/workflows.py (the six overrides)
- eda_helper/report_pages.py (the page's heading)
- eda_helper/report_overview.py (the Topic index)
- tests for each

## Implements

D03 ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- Every Topic has a short name; the index and each page's title use it.
- The beginner reader reads the names; its report is linked here.
- The Definition of done.

## Comments

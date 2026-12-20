# 11: How this run ran

Type: task
Status: open
Blocked by: 03, 10

## What to build

[D12](../decisions.md#d12---how-this-run-ran). A Topic in every Report for its Run summary,
which today sits only in the evidence library (`run_summary.run_summary_artifact`).

- **A Topic in `report_topics.TOPICS`**, named "How this run ran", with its question (such as
  "How long did each part of this run take, and what did it do?"), contributed by every
  Workflow.
- **What it shows**, from 03's whole Run summary: each step's time and share, each sitting,
  the long steps' Targets, model fits and search stages, peak memory, and the Run plan's
  estimate against the time taken. Graphs as the Report's other Topics draw them, each with
  its data in the Data packet.
- **What it doesn't show**: anything that identifies the computer (the Run summary's rule).
- The evidence library keeps the full Run summary table; the Topic cites it.
- Its glossary entry in `CONTEXT.md`, beside the other Topics'.

## Files

- `eda_helper/report_topics.py` (the Topic in `TOPICS`), a new module for the Topic's page
  (listed in `tools/toolbox_registry.py` with what it may import), and
  `eda_helper/report_shared_topics.py` where every Workflow contributes it. It reads
  `run_summary.py`, which 08 owns this stage: a change needed there goes in Comments first.
- `CONTEXT.md`: the Topic's entry.
- The new module's test file, `tests/toolbox/test_report_topics.py`,
  `test_report_shared_topics.py`, and each Workflow's Report test where its index or Topics
  are asserted.
- This ticket.

## Done when

- Every Workflow's small walk publishes the Topic, and its numbers are the Run summary's.
- The byte check passes but for the new Topic's page, the index and `publication.json`.
- The beginner reader has read the new page; its report is linked here.

## Comments

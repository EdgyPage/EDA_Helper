# The overview in three views

Type: task
Status: claimed
Blocked by: 04

## What to build

The overview's three views (D40):

- **Brief** is `a`'s (round 2's views): the Principal findings in plain words, each with its
  pointer (D37).
- **Decide** is `c`'s: the findings grouped by how sure, the verdict in each group's heading,
  a line under each finding with its number, interval and where to look.
- **Evidence** shows all of it.
- The overview says once that the Data packet holds every table, and where.

## Files

- eda_helper/report_overview.py
- tests for it

## Implements

D37, D40 ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- Each view of each Workflow's overview matches its design in 12's round 2 pages.
- The beginner reader reads every view; its report is linked here.
- The Definition of done.

## Comments

- 2026-12-17, maintainer, from 01's beginner reader (stop 4): today's overview line ends in
  "... See the section Weekly rates. See evidence": the finding's pointer and the old link
  both. Keep one route per finding.

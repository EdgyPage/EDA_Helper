# Topic pages in three views

Type: task
Status: claimed
Blocked by: 04

## What to build

A Topic page's three views (D40):

- **Brief** shows each section's Headline and finding with its pointer; How we know and the
  tables fold.
- **Decide** adds the line under each finding: its interval and how sure.
- **Evidence** is `c`'s: the Topic as its question, its answer, then the trail of evidence,
  the Headline keeping its interval in sight.

## Files

- eda_helper/report_pages.py
- tests for it

## Implements

D40 ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- Each view of a Topic page matches its design in 12's round 2 pages.
- The beginner reader reads every view of one page per Workflow; its report is linked here.
- The Definition of done.

## Comments

- 2026-12-17, maintainer, from 02's beginner reader: (stop 13) a Headline in an `h2` reads
  "See the table ..." with no link. Write the Headline's claim as the heading and its pointer
  as a link on its own line under it, as `c`'s "Where to look" lines are. And a Headline
  carries no how-sure line ("how sure it is stays with the Principal finding"), so a reader of
  the opening line alone gets the number with less doubt than the finding has: put the
  section's how-sure line right under its Headline in every view, as `c`'s Decide does.

- 2026-12-18, maintainer, from 04's reader (second pass, point 7): a page printed in Brief or Decide says it left parts out and that Evidence holds them, under the view name 04 prints. Point 2 (Brief and Decide change nothing yet) is this ticket's and 05's: once each section sets `show`, check the views differ on every Workflow's pages.

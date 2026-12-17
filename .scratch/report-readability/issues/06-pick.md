# The user's pick

Type: grilling
Status: resolved
Blocked by: 12

## Question

Which Report design does the Toolbox build, and what does the build map hold?

## How

Grill the user with 05's pages, scorecards and the decision log open. Among the branches:

- the views as made, changed, or turned down (and then what layers the Report instead);
- how the Toolbox writes a Headline and a Principal finding: which step decides what the
  finding is, and in which words, for each Workflow, held by the wording rules
  (`eda_helper/wording.py`) and the Statistics guide's links;
- which graph is each section's essential one;
- whether the change raises the Toolbox version (the user's call, per AGENTS.md);
- what the Copilot files say about reading a Report (`copilot/05-reading-a-report.md`).

## Outputs

- `D..` entries in the log for each decision; the chosen pages marked `chosen` in its table.
- An ADR in `docs/adr/` if the views are chosen: hard to reverse, surprising without context,
  and a real trade-off.
- The build map, `.scratch/report-readability-build/map.md`, with its tickets. They include
  D14's criteria as tests in `tests/toolbox/report_checks.py`, the beginner-reader on every
  ticket a user sees, `CHANGES.md`, and a sweep of the built Reports with this map's tasks as
  the check that the build kept what the prototype won.

## Answer

Decided with the user on 2026-12-17, in two rounds (D36 to D43):

- The Toolbox builds the three views (D36), as `a`'s Brief with pointers and `c`'s Decide and
  Evidence, with `c`'s switching script (D40). `variants/r2/a/` and `c/` are marked chosen,
  `b/` rejected.
- Every finding says where its detail is (D37): round 2's largest break, in every design.
- Headlines and findings come from templates behind the claims library's seam (D38), and each
  Workflow picks its own findings through one shared type that a shared check holds (D43).
- A section's essential graph shows its Headline's number (D41).
- Copilot file 05 is rewritten to teach the views (D42).
- No version change: the build ships within 0.4.0 (D39).

[ADR 0003](../../../docs/adr/0003-report-views.md) records the views. The build map is
[report-readability-build](../../report-readability-build/map.md), twelve tickets, starting
after the side session fixing 12's Toolbox faults lands on dev.

## Comments

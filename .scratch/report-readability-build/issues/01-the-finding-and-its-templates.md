# The Principal finding, its templates and its check

Type: task
Status: resolved
Blocked by: -

## What to build

One shared type for a Principal finding, and the one seam its words come from (D38, D43).

- `report_overview.Finding` requires a finding's number, its interval, its unit, its pointer
  (D37: the section, the table, or the Data packet file and its row) and how sure it is:
  held up on the rows set aside, did not hold, measured there, or not checked with its reason
  (the four groups of `c`'s Decide, D40). A finding without a number and interval can't be made.
- A new module, `eda_helper/report_claims.py`, holds every template that writes a Headline, a
  Principal finding, a pointer and a how-sure line. Each Workflow's Report code calls it; no
  Workflow writes these sentences itself. The templates claim no more than the interval allows
  (D30): no "within every" where a group's interval holds zero, no "matters most" unless the
  ranked table puts it first. This module is the seam the claims library replaces later (D34).
- The shared check in `tests/toolbox/report_checks.py` holds D04 and D14's criterion 1 for
  every Report: 3 to 5 Principal findings, each with a number and interval, or one line saying
  there are none; no row counts, test statistics or bare ranks.

## Files

- eda_helper/report_overview.py (`Finding` only)
- eda_helper/report_claims.py (new)
- tools/toolbox_registry.py (its row)
- tests/toolbox/report_checks.py
- tests/toolbox/test_report_claims.py (new)

## Implements

D04, D30, D37, D38, D43; D14 criterion 1 ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- `report_claims`' tests pin each template on planted numbers, the D30 cases among them.
- The check fails today's effects, experiment and prepare Reports (no findings) and explore's
  row-count leads; those fixes are 07 to 10's, so each Workflow's own Report tests mark the
  check expected to fail until then, and each of 07 to 10 removes its Workflow's mark.
- The Definition of done.

## Comments

- 2026-12-17, tests phase: `tests/toolbox/test_report_claims.py` pins three seams. `report_overview.Finding` (kw-only `topic`, `evidence`, `what`, `number`, `interval` as `(low, high)`, `unit`, `pointer`, `how_sure`, optional `difference`; refuses a missing field with TypeError and a NaN or reversed interval with ValueError; its `text` is `report_claims.finding_text(finding)`). `report_claims`: `Pointer(section= | table= | file=, row=)`, `HELD`, `DID_NOT_HOLD`, `MEASURED`, `not_checked(reason)`, `NO_FINDINGS`, `estimate_text`, `difference_text`, `within_groups_text`, `ranked_text`, `pointer_text`, `how_sure_text`, `finding_text`, with D30's cases on planted numbers. `report_checks.principal_findings_problems_in(overview_html)` checks D04 and D14 criterion 1: `<section id="findings">` holds 3 to 5 `<li>` items, each with a number and a "95% interval a to b", or the `NO_FINDINGS` line, and no "N rows", "n =", test statistic or rank words. This is a function of its own, not part of `problems_in_report`, because every Workflow's Report fails it today. The expected-failure tests the map gives 01 (one strict xfail per Workflow, calling the check on its overview, in `test_report_{describe,prepare,explore,effects,experiment,forecast,periods}.py`) are outside this ticket's Files, so the tests phase did not write them.
- 2026-12-17, implement phase: built `eda_helper/report_claims.py` (the templates, `Pointer`, `HowSure` with `HELD`/`DID_NOT_HOLD`/`MEASURED`/`not_checked`, `check_estimate`, `NO_FINDINGS`, and `NumberClaim`, the claim's fields with its `text`), `report_overview.Finding` as `NumberClaim` plus topic, evidence and the qualifications, and `report_checks.principal_findings_problems_in`. Choices the ticket left open: `Finding` subclasses `report_claims.NumberClaim` because `finding_text` must take a Finding and the registry refuses the import cycle a hint would make (no Protocol, and a `TYPE_CHECKING` import still counts); a finding's line is its claim, its how-sure line and its pointer; every interval is written "95% interval"; refusals are ValueError (the one-way test counts a raised TypeError as a break; a missing field is still dataclass's TypeError).
- 2026-12-17, implement phase: the Workflows' current overview entries can't carry a number and interval, so they move to a transitional `report_overview.WrittenFinding` (topic, text, evidence and the same qualifications) that `render_overview` still shows; 07 to 10 replace each Workflow's with `Finding`s, and 05, which owns `report_overview.py` after them, deletes `WrittenFinding` and `finding_of`'s branch for it.
- Outside Files, caller update: `eda_helper/report.py` (`ReportPlan.findings` type, import), `report_share.py` (`finding_of` rebuilds a saved finding, nested pointer and how-sure included), and `report_describe.py`, `report_explore.py`, `report_forecast.py`, `report_periods.py` (`report.Finding(` to `report.WrittenFinding(`).
- Outside Files, caller update in tests: `tests/toolbox/test_report_overview.py`, `test_report_share.py`, `test_run.py` construct `WrittenFinding` where they built the old text-only `Finding`.
- Left undone (outside Files, not a routine edit): the strict xfail per Workflow calling `principal_findings_problems_in` on its overview, in `test_report_{describe,prepare,explore,effects,experiment,forecast,periods}.py`.
- 2026-12-17, review fixes: fixed `HowSure`'s two-bool comparison (two `if`s, each message naming its half), the redundant reason check in `not_checked`, `direction, = directions` (now `.pop()`), the missing Headline template (`report_claims.headline_text`: the claim stated with its pointer, D37, no how-sure line; `finding_text` and it share `_stated_text`; a test pins it), and the comment in `report_checks.py` the new constants had orphaned from `ON_THE_LINE`.
- Declined, Standards, shared base for `Finding` and `WrittenFinding`'s qualification fields, and `text` stored on one and computed on the other: `WrittenFinding` and `finding_of`'s branch for it are transitional, deleted by 05; a base class would outlive it or need its own removal.
- Declined, Standards, Primitive Obsession and Repeated Switch (`unit`, `HowSure.kind`, direction strings): four kinds and two directions read plainly as strings checked in one place; an enum would add a type to the seam the claims library replaces (D34).
- Declined, Standards, Data Clump `(number, interval, unit)`: the tests phase pinned `estimate_text` and `difference_text` on those arguments, and `NumberClaim` already carries them for every finding.
- Declined, Standards, Speculative Generality of `within_groups_text`, `ranked_text`, `NO_FINDINGS`: the ticket asks for the D30 templates and the none line; 07 to 10 call them, and `NO_FINDINGS` is read by `report_checks`.
- Declined, Spec, `TEST_STATISTIC` matching a lone "H =" or "W <": a single letter set against a value is how a test statistic is written, which the check refuses; the non-word guard keeps units such as "kW" out.
- 2026-12-17, wording phase: the beginner reader's report is [reports/01-beginner-reader.md](../reports/01-beginner-reader.md) (saved verbatim but for its closing Files line, whose absolute paths are written from `<user folder>`, since no tracked file may hold one). Fixed its wording stops: 5 and 6 (`pointer_text` quotes the section, table and row names: `See the "overall" row of effects.csv, in the Data packet.`), 7 and 8 (`difference_text` and `NumberClaim` docstrings say "one group's number minus another's" and that a lower difference reads turned positive), 9 (`unit` "such as"), 13 (`NO_FINDINGS`: "none of its results came with both a number and its interval"), 14 (the reason refusal says to give a reason only with `not_checked(reason)`), 15 (the non-finite refusal names which value is wrong), 17 and 18 (`Finding` and `WrittenFinding` docstrings name the qualifications and drop the lowercase "principal result"). Left for the user, as they change what a sentence claims or shows: 1, 2, 3, 4, 10, 11, 12, 16 and the "claim more than their numbers show" list.
- Still open, for the maintainer: the per-Workflow strict xfails calling `principal_findings_problems_in` (Done when) are in `test_report_{describe,prepare,explore,effects,experiment,forecast,periods}.py`, outside Files; the ticket's Files and its Done when disagree, and the maintainer decides which wins.

- 2026-12-17, maintainer, after the build, before landing (the fix commit after `323aaab`):
  - Fixed, test-first, the reader's three costliest stops and stop 16, which were correctness
    and D40's design, not taste:
    - `check_estimate` refuses an estimate outside its own interval (stop 16; the eta fault
      the faults fix found was this).
    - An interval is written with enough places to show its width: "12.0 (95% interval 11.6
      to 12.4)", never "12 to 12" (stop 2).
    - `ranked_text` states the rank with its score, "Region ranks first by importance, at
      0.31; Priority is next, at 0.22", and says it is a Headline, never a Principal finding
      (stop 3, which the new check refused).
    - `HowSure` for held, did not hold and measured carries what the rows set aside gave, as
      `c`'s Decide lines do (D40): "Held up on the rows set aside for checking: -1.9 points
      (95% interval -3.0 to -0.7)". `HELD`, `DID_NOT_HOLD` and `MEASURED` become `held`,
      `did_not_hold` and `measured`, each taking that number and interval (stop 1).
  - The per-Workflow expected-failure marks: dropped. The planning slip was mine (Files and
    Done when disagreed). No Workflow's tests run the check until its Workflow passes it: each
    of 07 to 10 adds its Workflow's check, passing, in its own Report tests, which their Files
    now list.
  - The other stops: 4 (the overview line ending in "See evidence") is 05's overview rewrite; 6
    (a Headline pointing to its own section) is 02's; 10 (units differ between callers) is each
    caller's choice, 07 to 10's; 11 and 12 keep the wording round 2's readers were tested on;
    the rest are docstring rereads, left as they are.

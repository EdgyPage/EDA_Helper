# The Principal finding, its templates and its check

Type: task
Status: claimed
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

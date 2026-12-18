# The three Report views on every page

Type: task
Status: claimed
Blocked by: 03, 13

## What to build

The mechanism that layers every page into Brief, Decide and Evidence (D17 to D20, D29, D40).

- A page with views declares them on its `<html>`, `data-views="brief decide evidence"`, and
  `data-show`, `data-open` and `data-first` say what each view shows, opens and puts first (D29).
- A view bar on every page switches views. The address keeps the view (`?view=decide#exposure`,
  written with `history.replaceState`, D20) and the section's `#id`, so switching never drops
  the reader's place; where the address can't be rewritten, the view lives in sessionStorage.
  The switching script is `c`'s from 12's round 2 (`Prototype/report-readability/variants/r2/c/`
  in the main checkout, and `build_variants.py`'s `place_keeping`): a part the new view hides
  lands on the nearest part both views show.
- A page opens in Evidence; printing prints the view on screen, folded parts folded.
- The script and styles are inline, as every page's are; nothing loads from outside the file.
- D18's cross-check joins the shared check: switching through every view, no view hides a
  Principal finding, a warning beside one, or a Citation chip. So does D14's criterion 6: in
  Brief and Decide, at most about 60 words before the first Headline.

## Files

- eda_helper/page.py (the view bar, its script and CSS)
- eda_helper/report_pages.py (the view attributes on each section)
- tests/toolbox/report_checks.py
- tests for each

## Implements

D17, D18, D19, D20, D29, D33, D40; D14 criterion 6 ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- The cross-check passes on every end-to-end Report.
- A browser check of switching on one page of each Workflow, as 12's round 2 did, lands on
  the same part or its nearest shown part every time; its notes go in the Comments.
- `tools/offline_policy.py` and `tools/code_audit.py` pass on the new script.
- The Definition of done.

## Comments

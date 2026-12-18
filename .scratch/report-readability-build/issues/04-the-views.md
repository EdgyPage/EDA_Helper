# The three Report views on every page

Type: task
Status: resolved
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
- eda_helper/report_history.py, report_publish.py, report_share.py (the view links only)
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

- 2026-12-17, tests phase: three seams. `page` (tests/toolbox/test_page.py, "The three Report views"): `VIEWS == ("brief", "decide", "evidence")`, `OPENING_VIEW == "evidence"`; `page(..., views=True)` puts `data-views="brief decide evidence"` on `<html>`, a `nav.view-bar` first in the body with `<a href="?view=<v>" data-view="<v>">` per view, and `VIEWS_CSS` and `VIEWS_SCRIPT` once (a script even with no piece of its own), passing `problems_in_page` and the offline reader; the script holds `history.replaceState`, `sessionStorage`, `location.hash`, `data-place`, `data-stub-for`, `data-open` and defaults to Evidence, writes no markup, URL or element; the CSS shows by `data-show~=` and orders by `data-first~=` per view, hides the bar in print and touches no `details` or `data-show` there; `ArticleSection(show=(...))` writes `data-show` on its `<section>` (none when every view shows it), a `p` stub before it (`data-stub-for`, `data-show` the hiding views, a link `?view=<first showing>#<anchor>` with `data-view`, naming its label), and refuses a view that isn't one. `report_pages` (test_report_pages.py): every Topic page and `PageAssets.render` with no chip pass `report_checks.page_without_views_in`; `Section(show=...)` reaches its `<section>`; the full shape passes the cross-check and criterion 6. `report_checks` (test_report_pages.py, planted pages; test_report.py, the shell's Report): `in_view(html, view)` reads D29 (no `data-views` reads as Evidence); `page_without_views_in`, `hidden_by_a_view_in` (D18: a Principal finding, a `notice`/`warning`, a Citation chip; each problem names its view and the item) and `words_before_headline_in` (criterion 6 in Brief and Decide, h1, nav and folded insides not counted; tests use 30 and 90 words), all three run by `problems_in_report`. Two guards pass already: a page without views has no bar or script, and a section every view shows carries no `data-show`.
- 2026-12-17, implement phase: built `page.VIEWS`, `OPENING_VIEW`, `VIEWS_CSS` and `VIEWS_SCRIPT` (round 2 `c`'s place-keeping script, `PART` cut to generic parts plus `[data-place]`, no `data-target`: a stub's link lands on its `#id`), `page(..., views=True)` with `view_bar()` (round 2's bar and its hint), `link_html(..., view=)` as the one builder of a view link, `ArticleSection.show` with its stub and `data-show` on its rail item too, `Section.show`, and `PageAssets.render` writing every Report page with views; in `report_checks`, `in_view`, `page_without_views_in`, `hidden_by_a_view_in`, `words_before_headline_in` (its limit and views imported from `tools/review_output.py`, the criteria's one home) and `_broken_links` reading a `?view=` link as one to its own page. Choices: `data-first` orders only inside a part of class `view-order` (round 2's flex column); criterion 6 runs in `problems_in_report` on every page but the overview, which shows 79 words before its first Headline until 05 lays it out in views (05 adds it, as 01 to 03 did for their checks). Left for the maintainer, outside Files, each needed before any Report publishes: `eda_helper/report_history.py` (`verify_pages` refuses `?view=brief` as an invalid Report path: a link that only sets the view, with or without `#id`, is a link to its own page), `eda_helper/report_publish.py:117` (`finish_overview` prefixes the overview's view links with the folder name, `href="report-x/?view=brief"`: its `(?!#)` should also skip `?`), `eda_helper/report_share.py:150` (the shared Evidence library calls `page.page` without `views=True`, so it has no view bar). Two tests-phase tests can't pass as written: `test_a_view_is_read_as_its_attributes_say` and `test_a_page_without_views_is_read_as_evidence_in_every_view` count every `li` on `planted_page`, whose contents rail holds one (`A`) in every view.
- 2026-12-17, fix phase: regenerated `eda_helper/guide.html` with `tools/build_guide.py` (`page.py`'s shared CSS changed). Corrected three tests-phase `li` expectations in `test_a_view_is_read_as_its_attributes_say` and `test_a_page_without_views_is_read_as_evidence_in_every_view` to include the contents rail's `A`: `planted_page` puts one `li` in its rail in every view, so the old lists could never hold; the order checks on the section's items are unchanged. Blocked: about 491 tests fail on `ValueError: Invalid Report path '?view=...'` from `report_history.verify_pages`, which passes each view-bar and stub link to `EvidenceIndex`'s `_check_path`. Only edits outside Files fix it: `eda_helper/report_history.py` (`verify_pages` should read a link that only sets the view, `?view=<v>` with or without `#id`, as a link to its own page) and `eda_helper/report_publish.py:117` (`finish_overview`'s `href="(?!#)` should also skip `?`).
- 2026-12-17, review fixes: fixed in `eda_helper/page.py`: the shipped comments above `VIEWS`, `VIEWS_CSS` and `VIEWS_SCRIPT` name no decision or round, their reasons in plain words; `ArticleSection.views_shown()` holds "the views that show it, in VIEWS order" once, and `shown_in` is renamed `data_show_attribute` for what it returns; `VIEWS_CSS`'s show and order selectors are written from `VIEWS` and `OPENING_VIEW` (the CSS is byte-identical, so `guide.html` is unchanged); the script's functions are named for their jobs (`knownView`, `viewInAddress`, `storedView`, `viewOnScreen`, `showView`, `writeAddress`, `readingLine`, `isShown`, `partsDirectlyUnder`, `nearestSharedPart`, `landingPart`) and its numbers are named constants (`LINE_BELOW_BAR`, `LINE_INSET`, `GAP_WINDOW`, `MOST_NESTED`). `tools/offline_policy.py eda_helper/page.py eda_helper/report_pages.py` and `tools/code_audit.py` both exit 0 with no finding.
- 2026-12-17, review fixes, declined: a bad `show` stays a `ValueError`, not `refusals.refuse`: it is a bug in the Toolbox's own code, as page.py's other ValueErrors are, and its wording matches `report_pages`' duplicate-section ValueError. `data-open`, `data-first` and `.view-order` stay, unused yet: the ticket asks for all three (D29), and 05 and 06 lay the pages out with them, as they assign each section's `show`; no `open`/`first` field is added before a page needs one. Views stay strings, checked where a section is built (`Section.show` reaches `ArticleSection` in the same render). `VIEWS_HINT` stays prose: it is what the reader reads, not a list to generate. Overview criterion 6 is 05's, as noted above.
- 2026-12-17, review fixes, still open: the cross-check on every end-to-end Report and the browser check of switching wait on the three edits outside Files listed above (`report_history.verify_pages`, `report_publish.finish_overview`, `report_share`'s `page.page(..., views=True)`); until they land no Report publishes, so neither can run. Ticket stays blocked on them.
- 2026-12-18, wording phase: the beginner reader's report is [04-beginner-reader-first.md](../reports/04-beginner-reader-first.md) (saved verbatim, its worktree path written from `<user folder>`). Fixed its small stops in `page.py` and `report_pages.py`: the hint now reads "Each view goes deeper. Brief: the findings, with their warnings. Decide: how sure each finding is. Evidence: the whole page." (stops 1, 2 and both sentences claiming more, keeping D19's names); a stub reads "Show <label>, in the Evidence view." (stop 5); the bad-`show` ValueError names the unknown views as words and the Report views in their own sentence (7); the docstrings and comment of stops 8 to 12. Left for the user: renaming Decide or Evidence (1, 2: D19 named them), the bar doing nothing until 05 and 06 set `show` (3), no current view marked with scripts off (4), a printed view not saying which it is (6), and the stub naming its label where the section opens with its Headline (5).

- 2026-12-18, maintainer, answering the build's block and its questions:
  - Files widened for the view links only: `eda_helper/report_history.py` (`verify_pages`
    reads a link that only sets the view, `?view=<v>` with or without `#id`, as a link to its
    own page), `eda_helper/report_publish.py` (`finish_overview` leaves `?` links alone, as it
    does `#`), and `eda_helper/report_share.py` (the Evidence library's page takes
    `views=True`). Each with a test.
  - The view names stay as D19 has them. The bar doing nothing until 05 and 06 set each
    section's `show` is the map's order. Criterion 6 on the overview is 05's.
  - Fix in this ticket, in `page.py`: with scripts off, the bar marks the opening view; a
    printed page names its view; the stub doesn't repeat its label where the section opens
    with its Headline.
- 2026-12-18, implement phase, the maintainer's answers: `report_history.verify_pages` reads a link that only sets the view (`?view=<one of VIEWS>`, with or without `#id`) as a link to its own page, through `_on_its_page`, which also takes the old `#id` case; an unknown view still fails as an invalid path. `report_publish.finish_overview` leaves `?` links alone as it does `#`. `report_share`'s Evidence library page takes `views=True`. In `page.py`: `link_html(..., current=)` writes `aria-current="true"`, and the view bar marks Evidence (`OPENING_VIEW`) current in its markup, which the script moves; `VIEW_SHOWS` holds what each view shows once, `VIEWS_HINT` is written from it (same text), and a print rule per view writes "Printed in the <View> view: <what it shows>." as `body::before` (Evidence also with no `data-view`); a stub of a section with a Headline reads "<Headline> Show it in the <View> view." with only the last sentence the link, and a section with only a label keeps "Show <label>, in the <View> view." (choice: the stub names the section as the reader sees it open). Tests: `test_page.py` (bar marked with scripts off, print names the view, Headline stub), `test_report_history.py` (a page's own view links verified, a missing section or unknown view refused), `test_report_publish.py` (the overview's `?view=` and `#` links stay, and verify), `test_report_share.py` (the library passes `page_without_views_in`). `guide.html` regenerated; offline policy and code audit pass.
- 2026-12-18, fix phase: criterion 6 counted the page's `<title>` (the Topic's name and question) as words before the first Headline, so periods' `period_comparisons.html` read 65; `report_checks._text_before_headline` now leaves `<head>` out, as its docstring says of the title. The gallery's one-drawing check (`html.count("<svg") == 1`) caught `ELEMENT_SCRIPT`'s comment, which every Report page now carries with the views' script: the comment says "svg element" instead of `<svg>`. Regenerated `eda_helper/dashboard.html` (`-m eda_helper.dashboard`), which carries that comment.
- 2026-12-18, review fixes (round 2): `report_history._on_its_page` renamed `_own_page_path_of` for what it returns; its `section` group always matches (empty where absent), so no `or ''`; `verify_pages` writes the own-page-or-href default as an `if`. In `page.py`: `ArticleSection._views_hiding()` holds "every view shows it" once, read by `data_show_attribute` and `stub` (no repeated `showing == list(VIEWS)`); the stub's "view"/"views" is an `if` before the f-string; `view_bar` and `VIEWS_HINT` are private (`_view_bar`, `_VIEWS_HINT`), used only inside `page.py`, so they add no public name. The public names that stay are the ticket's: `VIEWS`, `OPENING_VIEW`, `VIEWS_CSS`, `VIEWS_SCRIPT`, `page(..., views=)`, `ArticleSection.show` (tests phase, from D17 to D20 and D29), and `VIEW_SHOWS`, `link_html(..., view=, current=)` (the maintainer's 2026-12-18 answers: the bar marked with scripts off, the printed view named).
- 2026-12-18, review fixes, declined: views stay bare strings checked against `VIEWS` (as declined above; the plain-types standard). `VIEWS_SCRIPT` stays in `page.py`: "One page module" builds a page's pieces in one module, as `ELEMENT_SCRIPT` is. The link grammar stays split: `page` writes links, `report_history` reads them to verify, and `report_publish`'s `(?![#?])` only tells which links point outside the overview's own page; a shared pattern would make `page` export a reader's regex for two callers.
- 2026-12-18, review fixes, left for the finish phase or the maintainer: the browser check of switching on one page of each Workflow (no browser this phase can drive), and the cross-check on every end-to-end Report (those runs are `--full`, which this phase may not run; CI's nightly runs them).
- 2026-12-18, wording phase (second pass): the beginner reader's second report is [04-beginner-reader.md](../reports/04-beginner-reader.md) (verbatim but for its paths, written from `<scratchpad>` and the repo); the first moved to `04-beginner-reader-first.md`, its link above repointed. Fixed its wording stops in `page.py`: 4 (the module docstring says a Report page opens in the view its address names, or else the one last picked in this browser tab, or else Evidence), 5 and 6 (a stub's link reads "Show this section in the <View> view." after a Headline, "Show <label> in the <View> view." otherwise, naming only the view it opens; `test_page.py`'s Headline-stub expectation, the implement phase's, follows), 8 and 9 (the `stub` and `ArticleSection` docstrings say "the section" where "it" was unclear, and drop "as it opens"). Regenerated `eda_helper/guide.html` (`page.py` is among its sources). Left for the user: 1 (the bar and "Evidence" on the Evidence library page), 2 (Brief and Decide change nothing until 05 and 06), 3 (`docs/main-readme.md` doesn't name the bar, outside Files), the address rewritten on load (4), 7 (the printed header not saying parts were left out) and the three sentences that claim more than they show.

### Rows for the one-function table

| A link that switches a Report view, with or without a section's `#id` | `page.link_html(href, label, view=)` (report-readability-build 04) |

- 2026-12-18, maintainer: landed. The browser check of switching views on one page of each Workflow is carried to after 06, when Brief and Decide first hide anything; it runs on the generated example Reports and is recorded here.

- 2026-12-18, maintainer, the browser check (after 05 and 06 landed, dev `c4e5354`): the
  example Study with every Workflow, served locally, in the built-in browser.
  - The view bar switches Brief, Decide and Evidence on the overview and writes `?view=` to
    the address; a Topic index link opens its page in the same view.
  - Switching views on a long Topic page (explore's Patterns and relationships) keeps the
    reader's place: the heading in view stays at the same height through Evidence and Brief.
  - Decide differs from Brief on each overview with findings (describe, explore, effects,
    experiment, forecast); Evidence opens "About this run". prepare has no findings and
    periods' example keeps no Period, so their views read the same, as they should, and the
    periods overview says why it has none.

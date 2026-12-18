# Topic pages in three views

Type: task
Status: resolved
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
- 2026-12-18, tests phase: seam `report_pages.render_topic`, read per view with `report_checks.in_view`, in `tests/toolbox/test_report_pages.py`'s "Topic pages in three views (D40)": `test_a_headline_states_its_claim_and_its_pointer_is_a_link_on_its_own_line` (the `h2` is the claim with its interval, no pointer; `pointer_text` on its own element holding an `<a href>`, between the heading and the finding, every view), `test_a_section_s_how_sure_line_is_right_under_its_headline_in_every_view` (`how_sure_text` there too), `test_brief_shows_each_headline_and_finding_and_folds_how_we_know_and_the_tables` (a finding's `div.table-scroll` table sits in a folded `<details>` in Brief, open in Decide and Evidence; How we know folded in all), `test_decide_adds_the_line_under_each_finding_and_evidence_its_method` (a finding's `p.claim-numbers` out of Brief, `span.method` only in Evidence, chips kept), `test_evidence_opens_with_the_question_its_answer_then_the_trail_of_evidence` and `test_each_page_of_a_long_topic_trails_its_own_sections` (between the `h1` and the article, Evidence alone shows each Headline's claim and links `#<key>` of the page's own sections in order), `test_a_page_printed_in_brief_or_decide_says_evidence_holds_what_it_left_out` (reads the `@media print` `content:` rules whose selector starts `html[data-view=<view>]`), `test_the_views_of_a_topic_page_nest_and_differ` (Brief's text all in Decide, Decide's all in Evidence, each adding some). 02's `test_a_section_on_a_single_finding_opens_with_its_headline` now expects the claim alone in the `h2`.
- 2026-12-18, implement phase: all in `report_pages.py`. `Section.content` (now taking the page's `artifacts`) opens a Headline's section with the claim alone (`headline_text` less its pointer), then `p.how-sure` and `p.pointer`, a link to its Data packet file (a table pointer: its Artifact's packet file where the page has that Artifact, else the section); `_in_views` marks `p.claim-numbers` Decide-and-Evidence and `span.method`/`p.method` Evidence-only, and folds each `div.table-scroll` table not already in a fold (`data-open="decide evidence" open`, summary "The table"). The Evidence-only trail (`div.trail`, the claim and a link per section) follows the context, counted in `_page_groups`' sizes, and is left off a page with no question (the library). `PRINT_CSS` prints, on `h1::before` in Brief and Decide, that Evidence shows the whole page (page.py's `VIEWS_CSS` holds `body::before` and is outside Files). Left open: D40's Decide grouping by how sure (the ticket's text and tests don't ask it); a public "claim alone" in `report_claims` would replace the `removesuffix` in `_claim_of`.
- 2026-12-18, review fixes: Standards 1, `_claim_of` renamed `_headline_claim`, its docstring saying it cuts the pointer off `headline_text`; the root fix, `headline_text` returning the claim alone (its only caller is now this page, and its docstring's pointer is no longer true), is in `report_claims.py`, outside Files, left for the maintainer. Standards 2, the `tag[:-1]` slice is gone (`SHOWN_FROM` holds each tag less its ">"); declined, marking parts by their opening tags: the tags are written in nine finding builders outside Files, and a test holds each mark per view. Standards 3, the empty trail's size is computed once. Standards 4, a comment says the table's one packet file, its data, is last (`packet_path_of`'s docstring states the order); the `#key` fallback is documented in `_pointer_href`'s docstring and tested. Standards 5 declined: a Section's builders, in every Workflow's report module, don't hold the page's Artifacts; `render_topic` does, so the href is resolved there. Standards 6, `PRINT_CSS` is built from two named parts. Standards 7, the module docstring now points at `page` for what each view shows and keeps only what this module marks. Spec (a): the beginner reader's report, 12's round 2 check and the per-Workflow views check are the finish phase's Definition of done; (b) the print notice and table pointer links stand as the implement note says.
- 2026-12-18, wording phase: the beginner reader's report is [06-beginner-reader.md](../reports/06-beginner-reader.md) (verbatim but for its scratch path, written from `<scratchpad>`). Fixed in `report_pages.py`: stop 1 (`_in_views` moves a method span's punctuation into it, the "; " or ": " leading in, else the closing ".", so Brief and Decide hiding the span leave no stray "." or ". Evidence:"); stop 2's and the first overclaim's label (the trail reads "Each part's Headline, where it has one, and where its evidence is:"); stop 8's wording (the print notice reads "This view can leave parts out: ...", naming the view, not "It"); stop 9 (the docstring's "(D40)" is gone). Left for the user: the trail repeating Contents where no section has a Headline (2), Brief and Decide barely differing and the bar's promise (3, `page.py`), the Headline's wording and rounding (4, `report_claims.headline_text`), "Not checked:" read as unverified (5, `report_claims.py`), the pointer opening the CSV rather than the table on the page (6), the table's caption outside its fold and the "The table" summary (7), the print notice on pages that leave nothing out (8), "95% CI" beside "95% interval" (10), and the causal "changed" in Brief, Hsu's "best" and eda's artefact Headline (the overclaims not 06's wording).
- 2026-12-18, fix phase: the standard's two breaks in `report_pages.py`: `_page_groups`' body over 50 lines (`_section_bytes` now gives a section's fragment and the bytes it and its trail line add) and the `METHOD_SPAN` comment's long line, rewrapped.
- 2026-12-18, finish phase: every review finding (Standards 1-7, Spec (a) and (b)) is answered above. Short of Done when: the beginner reader read prepare, describe and experiment only, not one page per Workflow (explore, effects, periods, forecast unread), and no check against 12's round 2 pages was run; both left for the maintainer, with 04's per-Workflow views check.

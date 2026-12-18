# The overview in three views

Type: task
Status: resolved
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
- 2026-12-18, tests phase: the seam is `report_overview.render_overview`, read in each view through `report_checks.in_view` (tests/toolbox/test_report_overview.py, "The overview in three views", on four synthetic `Finding`s, one per kind of how sure, pointing to a section, a table and a packet file). Brief (`test_brief_states_each_finding_in_order_with_its_pointer_and_warnings_open`, a guard that passes today): each finding in the run's order with its number, interval, `pointer_text` and warnings unfolded, no `h3`. Decide: findings grouped under one `h3` per kind, each heading opening with its verdict (held up, did not hold up, measured, not checked) (`test_decide_groups_...`), and under each finding a line Brief doesn't show holding its number, both interval ends and its pointer's place (`test_decide_puts_a_line_...`). One route: in every view each finding's item holds exactly one link, to its evidence, and no "See evidence" (`test_each_finding_keeps_one_route_...`). The packet line: "every table" said once and in sight in every view, in an element naming the Data packet and its folder (`PACKET_FOLDER` in its words or a link's href) (`test_the_overview_says_once_...`). Criterion 6: with a ~95-word opening and a notice, `words_before_headline_in`, `hidden_by_a_view_in` and `page_without_views_in` find nothing and Evidence shows the opening, every `finding.text` and warning (`test_brief_and_decide_reach_the_first_headline_...`). `tests/toolbox/report_checks.py`: `problems_in_report` now runs criterion 6 on the overview too (04 left it to 05), so every end-to-end Report check holds it.
- 2026-12-18, implement phase: `report_overview.py` now links each `Finding`'s pointer sentence as its one route to its evidence (a `WrittenFinding`, with no pointer, keeps "See evidence"); groups the Principal findings by how sure (`GROUP_HEADINGS`: held up, measured, not checked, did not hold up, then written findings), each group its own `<div class="how-sure">` with an `h3` only Decide shows and an `<ol start>` numbering on; adds Decide's `finding-line` (estimate with interval, then `pointer_text`); says once, first in the Topic index, that the Data packet folder holds every table (`PACKET_LINE`, in words, no link); and folds the opening as "About this run", open only in Evidence. Choices left open: the page's one reorder is `data-first`, so the overview sorts findings by group in every view (the run's order kept within each group), and Decide brings "did not hold up" first (round 1's Decide and `c`'s effects page), the other views listing it last; the opening is folded whole, its notices with it (folded counts as shown, D18).
- 2026-12-18, fix phase: `test_report_gallery.py::test_gallery_growth_with_drawn_requests` (median ratio 2.54 > 2.5 with 8 workers) is a wall-clock flake, not this ticket's: `graph_gallery`/`render_topic` don't reach `report_overview`, and run alone it passes (median 1.98, peak bytes 1.03 MB -> 2.08 MB, linear). No change made.
- 2026-12-18, review-fix phase (Standards): fixed 2 (`_how_sure_rank` ranks by `HOW_SURE_HEADINGS`' order and names a written finding's rank as after them all), 4 (`GROUP_HEADINGS`/`_group_of`/`_group_rank`/`DECIDE_FIRST`/`parts` are now `HOW_SURE_HEADINGS`/`_how_sure_of`/`_how_sure_rank`/`DECIDE_FIRST_KIND`/`items_by_kind`, so "group" stays `Finding.group`'s), 5 and the Repeated Switches smell (`_decide_line` folded into `_stated_html`, which branches once on `WrittenFinding`; no empty part). Declined 1: `HOW_SURE_HEADINGS` are Decide's own headings, not `how_sure_text`'s sentences; sharing the "Held up"/"Did not hold up" words means lifting `how_sure_text`'s local map to a module name in `report_claims.py`, outside Files, left for the maintainer. Declined 3: `Finding.text` is `finding_text`, which ends with `pointer_text(pointer)` by construction; the docstring now says so. Declined Primitive Obsession (the kind as a string is `report_claims.HowSure.kind`'s, outside Files), Data Clumps (a private (kind, html) pair between two functions) and Feature Envy (the HTML belongs here, not on the record).
- 2026-12-18, review-fix phase (Spec): the beginner reader's run and its linked report, and the comparison with 12's round 2 pages in a browser, are the finish/maintainer steps (this phase spawns no agents and opens no browser), so both Done-when items stay open. The packet line names the folder `PACKET_FOLDER` beside the Topic pages, in the Topic index, which no view hides (`test_the_overview_says_once_...` checks it in sight in each). Sorting by kind in every view, Decide's "did not hold up" first and the opening folded whole in Brief and Decide stay as the implement phase recorded them, choices for the user: a group per part needs its findings together, and `data-first` reorders only parts. `report_checks.problems_in_report` running criterion 6 on the overview is 04's hand-off to 05, kept.
- 2026-12-18, wording phase: the beginner reader's report is [05-beginner-reader.md](../reports/05-beginner-reader.md) (verbatim but for its scratch paths, written from `<scratchpad>`). Fixed in `report_overview.py`: stop 1, a bug, not wording: the review-fix rename gave two `_how_sure_of`s, the second shadowing the first, so `finding_of` (and with it sharing a Report) refused every saved `Finding`; the kind's reader is now `_kind_of`, and a JSON round trip of the four test findings gives them back. Stop 2's label run into its instruction: Decide's line reads "Estimate: ... · Where to look: ...". Stop 9's "beside the Topic pages" is now "beside this page" (the overview and the `packet` folder share a folder in a run and in a shared copy). Stop 11: the module docstring drops its decision codes and says "Evidence shows everything, the run's opening among it; Brief and Decide fold the opening". Stop 12: `_grouped_html`'s docstring names `claims`' pairs. Left for the user: the Decide line repeating the sentence and calling the number that did not hold "Estimate", with no checking number (2, 3); what "held up" requires against "measured" (4, a `CONTEXT.md` entry outside Files); Decide numbering 4, 1, 2, 3 (5); sorting by how sure in every view, which the Brief test's docstring calls "the run's order" (6); "Not checked ... for checking" (7, the heading opens with its verdict and keeps the term the other headings use); a pointer's words naming a packet file while its link opens the evidence (8); the packet line's place under the Topic index and no link (9), and its "every table" claim; the opening's warnings folded in Brief and Decide under "About this run" (10); Decide's one group in today's Workflows (13).

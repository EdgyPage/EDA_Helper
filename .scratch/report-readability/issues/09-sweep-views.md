# The sweep reads a page's three views

Type: task
Status: resolved
Blocked by: 04

## What to build

Before 05's round 1, the sweep must read a page as each Report view shows it
([D29](../decisions.md#d29---how-a-page-declares-its-views)), and stop misreading two things
round 0 tripped on ([D28](../decisions.md#d28---round-0-is-the-bar-and-finding-is-what-it-measures)).
All of it is in `tools/review_output.py`. The Toolbox is unchanged.

- **Views.** `VIEWS` becomes `("brief", "decide", "evidence")`. A page has views when its
  `<html>` carries `data-views`. A page without them, like the baseline's, is shown the same in
  every view, as Evidence.
- **`render(page, view)`** reads D29's three attributes:
  - an element whose `data-show` doesn't list the view is left out, as a hidden part is;
  - a `<details>` whose `data-open` lists the view is read open, its summary and contents as
    plain lines, without the `[folded: ...]` mark; otherwise it is folded, as today;
  - an element whose `data-first` lists the view is read before its siblings, in their order.
- **A badge**, `<span class="badge ...">`, is read as `[<its text>]` and a space, so
  "Primaryorder_value" reads `[Primary] order_value`.
- **A link** other than a Citation chip is read as its words, then its target in brackets:
  `See evidence (report-sf5fdvnq/packet/test/grid-order_value-priority-welch_anova.json)`; a link
  within the page reads `(#id)`.
- **`brief`** briefs each persona on its own view when the Report has views (D21):
  ops-manager on Brief, logistics-director on Decide, analyst on Evidence. The analyst is also
  briefed on Brief and Decide with its same tasks, to check those views lost nothing.
  A Report without views is briefed in Evidence for every persona, as in round 0.
- `score`'s criteria and cross-check read each view `brief` wrote. They already work per view;
  the cross-check fails a view that leaves out a Principal finding, a warning or a Citation
  chip through `data-show`.

## Files

- `tools/review_output.py`, `tests/repo/test_review_output.py`

## Done when

- A test renders a small page with all three attributes in each view: `data-show` leaves a
  part out, `data-open` opens a fold, `data-first` moves a part first, each only in its listed
  views.
- A test renders a badge and two links, one to another file and one within the page.
- A test briefs a Report with views (one persona per own view, the analyst in all three) and
  one without (everyone in Evidence).
- A test scores a view whose `data-show` hides a Principal finding: the cross-check fails it.
- The `code-review` skill has run with this ticket as its spec.

## Answer

## Comments

- Tests phase: `tests/repo/test_review_output.py` adds `test_render_reads_each_views_shown_parts_open_folds_and_first_parts`, `test_render_shows_a_page_without_views_the_same_in_every_view` (passes today, pins the fallback), `test_render_reads_a_badge_as_a_bracketed_word_and_a_link_with_its_target`, `test_brief_briefs_each_persona_on_its_own_view_and_the_analyst_on_all_three` and `test_score_cross_check_fails_a_view_whose_data_show_hides_a_principal_finding`, through `review_output.render(page, view)`, `brief` and `score` on hand-made and `_sweep_study` pages (helpers `_viewed`, `_with_views`, `_agents`, `_order`).
- Implement phase: `tools/review_output.py`'s `render` now reads a page into an element tree (`_Tree`) and `_PageText` walks it in the view's order, so `data-first` moves an element before its siblings, `data-show` leaves one out (as `hidden` does, except for the cross-check's `everything`) and `data-open` reads a `<details>` open; a page has views when `HAS_VIEWS` finds `data-views` on its `<html>`, else every view reads it as Evidence. Badges read `[<text>] `, other links add ` (<href>)`. `brief` picks each persona's views from `PERSONA_VIEWS` when any page of the Report declares views (the choice left open: one page declaring them is enough), and writes page text files only for views some persona reads. The tree also replaced the old skip/depth counters and `bold_at`.
- Fix phase: `_PageText._read_element` split its closing into `_close` (ruff C901); `_brief_report`'s readers test the tasked personas as a set (dense comprehension); two long docstring lines wrapped. `test_every_baseline_task_grades_right_against_its_frozen_run` (not the tests phase's) now checks the frozen-at commit only on the three frozen Reports' rows: the `r0/` row, status `baseline` since f9ed6b1 (D28), is a marked copy that names no commit, which the test wrongly read as a frozen run.
- Review fixes: `_Element.classes` (missing class reads as none, not "None") replaces the repeated class split, and `_close` no longer re-unpacks tag and attributes; `_is_unseen` reads as three plain `if`s; `_brief_report` picks `views_of` before its comprehension; `_has_views(html)` names the views test `render` and `_brief_report` share; `DEFAULT_VIEW` replaces the `"evidence"` literals; `_Tree.opened` is `unclosed`, `_PageText.folded` is `details_folded` (counted with `count(True)`), `_close`'s and `_close_bold`'s `start` is `first_piece`.
- Review declined: the test helpers `_viewed` and `_with_views` (tests phase's) each edit a different page once, so a shared read-replace-write helper would add a seam for two calls. The baseline-test narrowing stays, as the fix phase's Comment says: the `r0/` row names no frozen commit by design (D28), and Spec found the narrowing sound.

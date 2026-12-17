# The sweep reads a page's three views

Type: task
Status: open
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

Beginner reader report for ticket 04 (the Report views), worktree <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/rrb04, diff against eeb9ae1

**What I could read.** The diff changes these things a user sees:
- the view bar on every Report page;
- the stub line that stands in for a hidden section;
- one ValueError;
- the docstrings and comments in `eda_helper/page.py` and `eda_helper/report_pages.py`;
- `eda_helper/guide.html`, where only the CSS and the source hash changed and no Statistics guide entry did.

I could not read a whole Report. The ticket's own Comments say no Report publishes until `report_history.verify_pages` accepts `?view=` links, so I did not run a Workflow. Instead I rendered a sample page to stdout with `page.page(..., views=True)` and two `ArticleSection`s, one of them `show=("evidence",)`, so I could see the bar, the stub and the errors. No sections in `report_pages` set `show` yet, and no page uses `data-open`, `data-first` or `.view-order` yet.

## Stops

1. **View bar hint (`eda_helper/page.py`, `VIEWS_HINT`): "Brief: the answers. Decide: how sure each is. Evidence: everything."**
   - I read "Decide" as the place where I decide things. The Toolbox already uses that word for something else: `run.decide(...)`, Decision and Proposal, and the Report's own "waiting for a Decision" and "Decisions so far" (`report.py:1065-1067`). I expected a view named Decide to list my open Proposals.
   - Only `CONTEXT.md`'s "Report view" entry ("by how deep the reader goes") told me it means depth. That counts as a stop.
   - Held me: stuck until I looked it up.

2. **Same hint, "Evidence: everything."**
   - Report pages already use "Evidence" in two other senses. One is the label before Citation chips ("Evidence: ", e.g. `report.py:538`, `report_explore_shared.py:67`). The other is the "Evidence library" Topic.
   - So I could not tell whether "Evidence" in the bar opens the Evidence library or switches this page's view.
   - Held me: a reread.

3. **Clicking Brief or Decide on any Report built from this diff changes nothing.**
   - Every section defaults to `show=VIEWS`. No page sets `data-open` or `data-first`.
   - So the bar highlights another button, the address changes, and the page stays exactly the same. As a reader I'd assume the bar is broken.
   - The ticket defers this to 05 and 06. But the bar ships on every page now, with nothing to show for it.
   - Held me: stuck. I had to read the code to learn this is expected.

4. **With scripts off.** The page.py comment says a view's link "with scripts off ... opens the page again, which shows Evidence."
   - Clicking "Brief" then reloads `?view=brief` and still shows Evidence.
   - No button is marked current, because `aria-current` is only set by the script. Nothing tells the reader which view they are in.
   - Held me: a reread.

5. **Stub text: "Potential exposure is shown in Evidence."** (`ArticleSection.stub`)
   - The whole sentence is the link. It reads as a statement, not something to click. I expected something like "Show Potential exposure (Evidence view)".
   - "is shown in Evidence" has the same "Evidence" ambiguity as stop 2.
   - The stub names the section by its label, while the section itself opens with its Headline ("Run A saw held-out rows."). The two did not look like the same thing to me.
   - Held me: a moment.

6. **Printing.** `VIEWS_CSS` has `@media print{.view-bar{display:none}}`.
   - A printed Brief or Decide does not say which view it is or that parts were left out. Stub lines are the only clue.
   - Held me: a moment.

7. **The ValueError message** (`ArticleSection.__post_init__`):
   - The two messages read: "The section 'z' is shown in ['summary'], not in Report views (brief, decide, evidence). Report this to the Toolbox maintainer." and "The section 'z' is shown in no view, not in Report views (...)".
   - A Python list repr inside a sentence, and the "shown in X, not in Report views" grammar, made me reread both.
   - A user sees this only when the Toolbox itself has a bug.
   - Held me: a moment.

8. **page.py module docstring: "each a list of views, and a part none of them lists is in every view."**
   - "none of them" means none of the three attributes, and "lists" means names a view. I had to parse it twice to get "a part with no data-show is shown in every view".
   - Held me: a reread. This one is read by maintainers.

9. **`ArticleSection` and `Section` docstrings: "every view unless it says less"**, and "each section in those its `show` lists" (report_pages module docstring).
   - Both are compressed and were clear only on a second read.
   - Held me: a reread.

10. **`page()` docstring: "the view bar opens its body".**
    - "Open" already means three things here: a page opens in a view, `data-open` opens a fold, and the bar opens the body, i.e. comes first in it. I first read the third as the bar unfolding the body.
    - Held me: a moment.

11. **`link_html` docstring: "With `view`, one of VIEWS, the link switches a Report page to that view, `href` its address with scripts off."**
    - The last clause has no verb. It means "`href` is where the link goes with scripts off".
    - Held me: a reread.

12. **Script comment: "the part under the reading line stays where it was".**
    - "Reading line" is used before it is defined. `readingLine()` defines it about 70 lines further down.
    - Held me: a moment. This one is for maintainers.

**Seen only in the ticket, not checked by me.** The ticket says the overview's view links get the folder prefix (`href="report-x/?view=brief"`, `report_publish.py:117`). It also says the shared Evidence library page has no view bar (`report_share.py:150`). If either ships, Brief on the overview goes to the wrong place, and one page breaks the "view bar on every page" promise.

## Sentences that claim more than they show

- "Brief: the answers." It calls the findings "the answers" and leaves the uncertainty to Decide ("Decide: how sure each is."). A reader could take Brief as certain answers with no caveats. D18 and `CONTEXT.md` say every view keeps the warnings beside each finding, but the hint implies otherwise.
- "Evidence: everything." Evidence may fold parts (D29). "Everything" is true only if folded parts count as shown. This is minor.
- No Statistics guide sentence changed. The guide.html diff is only CSS and the hash.

## The three costliest stops

1. Stop 1: "Decide" as a view name clashes with `run.decide`, Decision and Proposal, and the hint does not resolve it.
2. Stop 3: the bar ships on every page while no section sets `show`, `data-open` or `data-first`, so switching views visibly does nothing.
3. Stop 2, together with stop 5: "Evidence" now means a view, the Citation-chip label and the Evidence library, all on the same page, and the stub text inherits that ambiguity.

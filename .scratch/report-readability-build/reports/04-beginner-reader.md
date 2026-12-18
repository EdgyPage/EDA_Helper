Beginner reader, second pass on ticket 04 (the Report views). Worktree: .claude/worktrees/rrb04, diff against eeb9ae1.

**What I read.**
- The changed docstrings and comments in `eda_helper/page.py`, `report_pages.py`, `report_history.py`, `report_publish.py` and `report_share.py`.
- A real Report this time. Reports publish now, so I ran prepare on the example Study in my scratchpad (<scratchpad>/rr04/practice/run-prepare-orders-1/) and read `overview.html` and the five pages in `report-1chmzrxt/`, the Evidence library among them.
- The stub lines, the ValueErrors and the print rules, which I rendered from `page.ArticleSection` and `VIEWS_CSS`.
- No Statistics guide entry changed: `guide.html` changed only its source hash. In `dashboard.html` only one script comment changed. Neither the README (`docs/main-readme.md`) nor `copilot/` changed.

Every page carries the bar: `<a ... data-view="evidence" aria-current="true">Evidence</a>` followed by "Each view goes deeper. Brief: the findings, with their warnings. Decide: how sure each finding is. Evidence: the whole page." No page sets `data-show`, and no page has a stub (0 on all six pages).

The fixes from the first pass read well:
- The hint now says what each view holds.
- The ValueError is plain: "The section 'z' names views that aren't Report views: summary. The Report views are brief, decide, evidence. ..."
- `link_html`'s docstring has its verb.
- The script's "reading line" is defined where it is first used.
- With scripts off, the bar marks Evidence.

## Stops

1. **The Evidence library page, `eda_helper/report_share.py:150`: `page.page("Evidence library", content, [], scripts, views=True)`.**
   - This diff puts the bar on this page. Its text reads "View: [Brief][Decide][Evidence] ... Evidence: the whole page." with Evidence marked current, directly above the h1 "Evidence library". Below that come "Evidence: [table:types-form]" Citation labels.
   - I read the marked "Evidence" button as "you are in the Evidence library", and expected Brief to take me back to the findings.
   - "Brief: the findings, with their warnings" also describes a page that holds no findings.
   - "Evidence" now means a view, a Topic and a Citation label on one screen.
   - Held me: a reread. The first pass flagged this word clash (its stop 2). This diff makes it sharper on the one page whose title shares the word.

2. **Brief and Decide change nothing on any page of the Report I generated.**
   - On the overview and all five Topic pages, clicking Brief moves the marked button and rewrites the address to `?view=brief`, and the page stays identical.
   - The hint promises something different ("the findings, with their warnings").
   - I had to read the ticket to learn that 05 and 06 will set `show`.
   - Held me: stuck. Known and deferred (the map's order), but it is what a user sees if this ships before 05/06.

3. **Nothing in the tutorial names the bar.**
   - `docs/main-readme.md` Step 13 ("open `practice/run-prepare-orders-1/overview.html` in a browser ... links to completed Topics. Read the warnings first") says nothing about the view bar that now heads every page.
   - "Decide" still read to me as "where I make my Decisions" (`run.decide`, "Decision: type:order_id, accepted in bulk" on the library page). Only `CONTEXT.md`'s "Report view" entry ("by how deep the reader goes") settled it, so that counts as a stop.
   - Held me: a reread plus a lookup.

4. **A page doesn't always open in Evidence.**
   - The `page.py` module docstring says "a Report page ... is read in Brief, Decide or Evidence (VIEWS), and opens in Evidence."
   - But the script reads `showView(viewInAddress() || storedView() || opening)`, so after I pick Brief on the overview, the next Topic page opens in Brief.
   - The script's own comment ("the view lives in sessionStorage, which also carries it from page to page") says so, but the docstring a reader meets first does not.
   - Opening any page also rewrites its address to `...overview.html?view=evidence` at once, which I noticed and wondered about.
   - Held me: a reread.

5. **The stub of a section with a Headline (`ArticleSection.stub`, rendered):** "Run A saw held-out rows. Show it in the Decide and Evidence views."
   - "it" follows a sentence about held-out rows, so it first read as "show the held-out rows".
   - The link names two views but opens only the first (`href="?view=decide#exposure"`).
   - Held me: a moment.

6. **The stub of a section with only a label:** "Show Method notes, in the Evidence view."
   - The comma made me reread it as two clauses.
   - Held me: a moment.

7. **The printed header (`VIEWS_CSS`, print):** "Printed in the Decide view: how sure each finding is."
   - On paper it reads like a subtitle saying what the page is about, not a list of what was kept.
   - It does not say that parts of the page were left out.
   - Held me: a moment.

8. **`page.py`, `ArticleSection.stub` docstring:** "naming it as it opens, by its Headline or else its label".
   - "as it opens" is the fourth use of "open" here (a page opens in a view, `data-open` opens a fold, the section opens with its Headline).
   - I read it first as "when the section is unfolded".
   - Held me: a reread.

9. **`page.py`, `ArticleSection` docstring:** "a one-line stub names it and switches to the first view that shows it, landing on it".
   - Two "it"s point at different things (the view, the section).
   - Held me: a moment.

## Sentences that claim more than they show

- "Printed in the Evidence view: the whole page." (`VIEWS_CSS` print rule)
  - Printing keeps folded parts folded, so How we know and other folded parts don't print.
  - The paper says "the whole page" but holds less.
  - The on-screen hint "Evidence: the whole page." has the same issue, more mildly, since a click unfolds them.
- "Brief: the findings, with their warnings." (bar hint, and its print header)
  - On every page of today's Report, Brief shows exactly what Evidence shows: method text, tables and How we know.
  - The sentence describes a view that does not exist yet.
- The stub "Run A saw held-out rows." (a Headline repeated in the stub, `ArticleSection.stub`)
  - In a view that hides the section, the Headline stands alone, with no number, no Citation chip and no How we know.
  - D18's check guarantees only that a hidden section carries no warning or chip, so the stub always states the Headline as a bare assertion.
  - A reader of Brief gets the claim without anything showing how sure it is.

## The three costliest stops

1. Stop 2: Brief and Decide visibly do nothing on any page of a real Report, while the hint says what they show.
2. Stop 1, with stop 3: the bar now heads the Evidence library page, so "Evidence" is a view, a Topic and a Citation label on one screen, and "Decide" still collides with Decisions. Neither the README nor the notebook explains the bar.
3. Stop 4: "opens in Evidence" in the module docstring, while a view picked on one page carries to the next and the address is rewritten on load.

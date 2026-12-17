Beginner-reader report for ticket 02, "A section's shape", in the ticket's build worktree (diff against 8a7ef19).

How I read it: I read the changed docstrings, the refusal and the note control's wording. To see what a user sees, I rebuilt two cached example walks with this branch's Toolbox, using `run.rebuild_report()` on copies in the scratchpad:
- describe: <scratchpad>/rr/describe/tree/practice/run-describe-orders-1/rebuilt-1/overview.html
- explore: <scratchpad>/rr/explore/tree/practice/run-explore-order-value-1/rebuilt-1/overview.html

No Workflow sets a Headline or an essential graph yet. So what a user sees changing now is three things:
- one note control at the bottom of each Topic page;
- each figure's method line and Source line, which moved into a folded "How we know";
- a new refusal.

## Stops

**1. The note control's list of headings (rendered page; eda_helper/report_pages.py:27-31, `_note_item`)**
- Rendered: "The headings with no note yet:" then "## eda.target-order_5f_value-read", "## eda.target-order_5f_value-distributions", ... "## eda.target-late-collinearity". That is 10 ids at the bottom of explore's eda page.
- Expected: each note slot sits next to the section it belongs to, as the old per-section box did, or each id is shown with the section's visible label.
- Confused: the ids sit far from their sections and carry no label. I had to match "-ranked" to "order_value — Predictors ranked by effect size" and "-read" to "What explore read" by guessing. "order_5f_value" looks like a typo for order_value; I only worked out that `_5f` is an escaped underscore by comparing ids. I would have typed `## eda.target-order_value-read`, and the note would silently not show. run.go's docstring says "A note under a heading that names no section ... doesn't show, and nothing says so."
- How long: stuck.

**2. report_pages.py:29-30: "write it in notes.md, in this run's folder, under that part's heading; add a graph's heading yourself if it isn't there."**
- Expected: "that part's heading" means the heading I see on the page, the h2 label such as "order_value — Distributions".
- Confused: it means the `## id` in notes.md, which I only learned from the list below it. "A graph's heading": which graph, and in what form? Not one page in describe or explore lists a graph id. The old box named the exact `## graph:...` to add. The list is titled "The headings with no note yet", which suggests every listed heading is already in notes.md. For gallery graphs it isn't.
- How long: a reread.

**3. eda_helper/run.py:298-301 (unchanged, but now untrue): "each section with no note shows a placeholder box naming its `## <id>` heading" and "To note one graph, add a heading with its id, the "Artifact graph:..." that ends its Source line"**
- Expected: a box in each section, and a Source line visible under each graph.
- Confused: the page has neither. There is one list at the bottom of the page, and the Source line is now inside a closed "How we know". I hunted for the box before I scrolled to the end.
- Other stale text: copilot/09-graphs-and-notes.md:24 and :88 also say to read the id from "the end of a graph's Source line", which is now folded. CONTEXT.md:559-560 (Source line) still says "The line under every graph", and eda_helper/report.py:98 still says "Analyst notes with their placeholders".
- How long: a reread.

**4. eda_helper/page.py:488: "and, as its provenance, `source_line`"; the `provenance` field and the `.provenance` class**
- Expected: provenance is a defined word.
- Confused: I looked it up (counted as a stop). CONTEXT.md:563, under Source line, says "_Avoid_: provenance". Yet CONTEXT.md:418 (How we know) uses "provenance" in its own definition, and the code names the Source line `provenance` throughout. I couldn't tell whether provenance and Source line are the same thing.
- How long: a reread plus a lookup.

**5. report_pages.py:63-68, Section's docstring: "`heading`, its plain label ... `note_id`, the notes.md heading of its Analyst note"**
- Confused: "heading" means two things in one docstring: the visible label, and the `## id` in notes.md. The same value is also called `heading` (Section), `label` (ArticleSection) and "plain label" (the prose), and the finding is `body` in one class and `finding` in the other.
- How long: a reread.

**6. report_pages.py:89-92, the refusal: "The Headline of section 'x' points at a section. A Headline points at a table or a Data packet file, never at the section it opens."**
- Expected: from the reason given, a Headline may point at another section.
- Confused: the check refuses any section pointer (`self.headline.pointer.section`), not only the section's own. The message's reason is narrower than its rule. The docstring at :71-72 says the same thing, "never at the section it opens, which would point to itself".
- How long: a moment.

**7. page.py:326-327, `how_we_know_html(method, provenance)`: "`method`, the HTML of the method and its caveats"**
- Confused: in `figure` (page.py:482ff), `method` is plain text and is escaped. Here `method` is HTML and is written as given. In ArticleSection the same content is called `how_we_know`. One parameter name has two escaping contracts, and one thing has two names.
- How long: a reread.

**8. Rendered figure "How we know" lines (page.py:504 drops the old ". ")**
- Examples:
  - "Individuals and moving range chart, limits at 3 sigma from the data in hand; run rules read: western_electric_1"
  - "Edges weighted by absolute partial correlation"
  - "100 bins, the most a histogram draws (the Freedman–Diaconis rule asked for more), each 41.09 wide"
- Confused: these are fragments with no closing period, and "western_electric_1" is a code id I had to decode into "Western Electric rule 1". For a Green Belt, "3 sigma limits from the data in hand" is the one fact I'd want on a control chart, and it is now folded away.
- How long: a moment.

**9. "How we know" at two scales (rendered explore model_evaluation page: 29 "How we know" folds; ticket and CONTEXT.md:417-419)**
- Expected: from the glossary, How we know is "the part of a section that holds its method", so one per section, last.
- Confused: each figure has its own How we know, in the middle of the section. On the control-chart section, the finding "23 of order_value's 62 weeks lie outside their limits: open for each" comes after the figure's How we know. I couldn't tell which fold speaks for the section.
- How long: a moment.

**10. page.py:17-21, the module docstring: "`article` (a sticky contents rail, one column below about 900 px) of `ArticleSection`s, each in one shape: its Headline or plain label, ...; `collapsed` (...)"**
- Confused: one run-on list mixes semicolons and parentheses. I had to reread to see that `collapsed` starts a new item and is not part of the shape.
- How long: a reread.

**11. page.py:286-287, ArticleSection: "or, for a section with no single finding, its plain `label`, which the contents rail names it by either way"**
- Confused: the clause "which the contents rail names it by either way" took two reads. It means the rail always shows `label`, even when a Headline opens the section.
- How long: a reread.

**12. report_pages.py:70: "Only `detail`, additional HTML with a local evidence link, `detail_href`, can give way to save space."**
- Confused: "give way" is vague (is it dropped, or replaced by its link?), and the nested appositives make it hard to tell which name is which.
- How long: a reread.

**13. A Headline as a heading (rendered from report_claims.headline_text with the tests' claim)**
- Rendered h2: 'Orders late at site 0: 19.4% (95% interval 18.9% to 20.0%). See the table "Late orders at site 0".'
- Confused: an h2 says "See the table" but holds no link (the text is escaped).
- How long: a moment. No Workflow writes one yet.

## Sentences that claim more than their numbers show

- report_claims.headline_text, now what every section opens with (shape set by page.py ArticleSection and report_pages.Section): "How sure it is stays with the Principal finding." So a Headline states "19.4% (95% interval 18.9% to 20.0%)" with no word on whether it held up on the rows set aside. A reader who reads only the section's opening line gets the number with less doubt than the Principal finding carries. Nothing renders this way yet; it will once 07 to 10 set Headlines.
- No new Report sentence in this diff asserts a cause or a certainty. The moved method lines ("taking the rows as independent", "limits at 3 sigma from the data in hand") state their assumptions. Folding them hides those assumptions, but doesn't overstate.

## The three costliest stops

1. Stop 1: the note control's bare list of encoded ids ("## eda.target-order_5f_value-read") at the page's foot, cut off from the sections they name. Stuck, and a wrong guess fails silently.
2. Stop 3, with stop 2: run.go's docstring, Copilot file 09 and CONTEXT's Source line still describe a box in each section and a visible Source line. The page now shows one list at the bottom and folds the Source line, and the control's "that part's heading" / "a graph's heading" doesn't say which heading.
3. Stop 4, with stop 5: "provenance" names what the glossary calls the Source line and tells you to avoid calling provenance, and "heading" means both the visible label and the notes.md `## id`.

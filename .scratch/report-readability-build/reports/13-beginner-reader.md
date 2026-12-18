Beginner-reader report for ticket 13 ("02's leftovers: the note control and How we know's words"), worktree rrb13, diff against d6094aa.

What I read: the changed docstrings (notes.py, page.py, report_pages.py, charts_findings.py, run.Run.go, report.py), the CONTEXT entries for How we know and Source line, and Copilot file 09. To see what a user sees, I rebuilt two cached example walks with this worktree's Toolbox (`rebuild_report()` on scratch copies):
- explore: <scratchpad>\rr13\explore\tree\practice\run-explore-order-value-1\rebuilt-1\overview.html
- describe: <scratchpad>\rr13\describe\tree\practice\run-describe-orders-1\rebuilt-1\overview.html

I also wrote three notes into the explore copy's notes.md and rebuilt it (rebuilt-2): one under a correct section heading, one under `## graph:control-chart-order_value`, and one under a mistyped heading.

What 02's report asked for is mostly fixed. Each note-control line now reads "order_value — Distributions: ## eda.target-order_5f_value-distributions". The method line is now a sentence that names "Western Electric rule 1, a point beyond its limits". The words "provenance" and "placeholder box" are gone, and the glossary now explains a figure's own How we know. I found no double escaping and no doubled periods in the rebuilt pages. A note under the correct section heading showed, escaped, as typed.

## Stops

**1. The note control's graph sentence promises something that doesn't happen (eda_helper/notes.py:35-37; the same promise in eda_helper/run.py:301-303)**
- Quote: "To note one graph, add a heading of your own: ## and the graph's id, the bold text its caption opens with, such as ## graph:box-delivery_days-by-site. The next run.go() shows each note in its part."
- I tried it. On process_performance.html, the caption opens with **graph:control-chart-order_value**. I wrote a note under `## graph:control-chart-order_value` and rebuilt. The note shows on no page; it is only in the notes.md copies.
- The notes.py module docstring (line 8) is narrower: only a *Graph request* id gets a note. A Graph request already becomes a section of its own, and the control lists it with its `## graph:...` heading. So "add a heading of your own" only ever applies to built-in graphs, and for those the note never shows.
- Expected: either it works for any graph whose caption opens with an id, or the sentence says "a graph you asked for in the Run file's `graphs`".
- How long: stuck. I followed the instruction exactly and it failed with no message. Copilot 09 R14 ("For a graph, use or add `## graph:<id>`, the graph's id as its caption opens") leads Copilot into the same failure.

**2. "title" in the control and in go's docstring (notes.py:12, :34, :38; run.py:299)**
- Quotes: "each by its title on this page, then its heading", "not its title on this page".
- The glossary's Headline entry (CONTEXT.md:415) says "_Avoid_: title". The control lists the section's `label` (report_pages.py `empty_note`). Once a Headline opens a section, the h2 shows the Headline while the control still shows the label, so "its title on this page" will match only the contents rail.
- No Workflow sets a Headline yet, so today the two match.
- How long: a lookup, then a reread.

**3. "part" means two things (the control's text, notes.py:31, :38; the confirmation page)**
- Quote: "To add your note on a part of this page ... The parts with no note yet".
- The glossary and Copilot 09 use "part" for the Split's Training, Validation and Confirmation parts.
- On confirmation.html the control's list reads "order_value — The Confirmation part: ## confirmation.target-order_5f_value-confirmation". There, "the parts with no note yet" first read to me as the Split's parts.
- How long: a moment.

**4. The control is one paragraph of about 120 words (notes.py:30-38)**
- Quote: "write the note on the lines under the heading listed beside that part below. The heading to write is exactly the one shown: ## and the part's id, which names the part in notes.md, not its title on this page. Where notes.md doesn't have it yet, add it at the end, copied exactly."
- "listed beside that part below" took me two reads: which part, and beside what?
- "Where notes.md doesn't have it yet" puzzled me. Every listed section heading was already in notes.md. I only worked out later that it is meant for Graph-request sections, whose headings are never added to notes.md.
- The one instruction that matters, copy exactly, is in the middle of the paragraph.
- How long: a reread.

**5. Two spellings of one column side by side (rendered explore pages)**
- The control lists "## eda.target-order_5f_value-distributions". The caption on the same Report reads "graph:control-chart-order_value".
- "copied exactly" saves me, but I still wondered whether `_5f_` is a typo.
- My test note under `## process_performance.target-order_value-control` showed nowhere, and nothing said so, as go's docstring warns.
- How long: a moment.

**6. "heading" means two things within two sentences (run.py:298-300)**
- Quote: "The ids are not the headings the Report shows: each page ends with a list ... beside the exact `## <id>` heading to write."
- The first "headings" is the page's h2; the second is a line in notes.md. This is 02's stop 5 again, now in go's docstring.
- How long: a reread.

**7. The method line uses semicolons for two jobs (charts_findings.py:1034-1035, `'; '.join(RUN_RULE_METHOD_WORDS...)`)**
- Rendered: "Individuals and moving range chart, limits at 3 sigma from the data in hand; run rules read: Western Electric rule 1, a point beyond its limits."
- With rules 2 to 4 named, semicolons separate both the clauses and the rules, and commas sit inside each rule: "...; run rules read: Western Electric rule 1, a point beyond its limits; Western Electric rule 2, 2 of 3 points in a row beyond 2 sigma on the same side; ...".
- "run rules read:" first read to me as a label ("rules to read"). The guide's own verb, "Rule 1 always reads every control chart", explained it.
- How long: a moment.

**8. Tooltips name the rule in a different form, and rule 1's not at all (charts_findings.py:145-148)**
- The method line gives "Western Electric rule 2, 2 of 3 points...", while the tooltip gives "2 of 3 points ... (Western Electric rule 2)".
- Rule 1's tooltip is overridden to "beyond its limits, unusual against this process's own spread", with no rule name. The ticket's Comments say "tooltips name the rule the same way".
- How long: a moment.

**9. figure and how_we_know_html each define `method` by pointing at the other (page.py:330 and page.py:491)**
- how_we_know_html says: "as `figure` takes its method". figure says: "as a sentence of HTML, as `how_we_know_html` takes it, such as "Freedman–Diaconis bins of 0.25 km", given its closing period here where it has none".
- Each refers me to the other. The example is neither a sentence nor marked as HTML, and the chain of clauses took two reads.
- The contract has flipped from "text, escaped here" to "HTML, the caller escapes", which the charts_findings module docstring now shows. That is easy to miss for anyone who calls figure with plain text.
- How long: a reread. (Maintainer-facing.)

**10. Old names one hop away from Section (report.py:887; report_pages.py:59)**
- `report.section(key, heading, body, *, of)` still takes `heading` and `body` and maps them to `Section(label=..., finding=...)`. `report_shared_topics.Part` keeps the same old names; the ticket notes this.
- Section's `finding` ("its finding's HTML") also holds things that are not findings, such as the Targets index "Each Target has its own section: ...", while the glossary says a no-finding section keeps a plain label.
- How long: a moment. (Maintainer-facing.)

**11. Copilot 09 R14: "use or add `## graph:<id>`" (copilot/09-graphs-and-notes.md:87)**
- "use" implies a graph heading may already be in notes.md. None ever is, since Graph-request headings aren't added. The R14 failure itself is stop 1.
- How long: a moment.

**Outside the diff, seen while reading:** the control chart's figcaption lists "Data packet: control-chart-order_value.svg · control-chart-order_value.csv · control-chart-order_value.csv", the same file twice (a moment). CHANGES.md has no entry for the note control's or method line's new wording.

## Sentences that claim more than their numbers show

None in the changed text. The method line states its assumption ("limits at 3 sigma from the data in hand"). The tooltip and caption hedge ("unusual against this process's own spread, a subgroup worth a look, not a verdict on the work"). The new glossary sentences describe layout, not results.

## The three costliest stops

1. Stop 1: the graph sentence in the control on every page and in run.go's docstring, which Copilot 09 R14 repeats. A note under a built-in graph's caption id silently never shows; I followed the instruction and got nothing.
2. Stop 4, with stop 3: the control's one long paragraph. "listed beside that part below" and "Where notes.md doesn't have it yet" need decoding, the key instruction (copy exactly) is buried, and "part" collides with the Split's parts.
3. Stop 2, with stop 6: "title" (a word the glossary avoids) for what the code calls `label`, which will stop matching the h2 once Headlines arrive, and "heading" meaning both the h2 and the notes.md line in go's docstring.

Files: <user folder>\Code and Repos\EDA_Helper\.claude\worktrees\rrb13\eda_helper\notes.py, ...\rrb13\eda_helper\run.py, ...\rrb13\eda_helper\charts_findings.py, ...\rrb13\eda_helper\page.py, ...\rrb13\eda_helper\report.py, ...\rrb13\copilot\09-graphs-and-notes.md, ...\rrb13\CONTEXT.md. Graph-note test run: <scratchpad>\rr13\explore\tree\practice\run-explore-order-value-1\rebuilt-2\overview.html

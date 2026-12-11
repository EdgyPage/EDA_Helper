Beginner-reader report: ticket 42, Analyst note placeholders (worktree .claude/worktrees/b442, diff against d19f31e)

What I read: the changed text in eda_helper/report.py (the module docstring, the `_note_html` docstring and the placeholder HTML), CHANGES.md, and copilot/09-graphs-and-notes.md R13. I also read two Reports built by the shell. I made them in the scratchpad from the test helpers `_report_text` and `notes_graphs_page`: an explore page with a note on `summary`, and a page with two Graph requests and a note on the box plot. They are at <scratchpad>/r42/r.html and <scratchpad>/r42/g.html. I did not run a full Workflow, because the change is only in the shared page shell.

Every placeholder reads like this:
"Analyst note placeholder / Add your explanation of this section here: write it in notes.md, in this run's folder, on the lines under `## targets`. The next run.go() shows it here."

## Stops

1. eda_helper/report.py, `_note_html`, the placeholder for a graph: "Add your explanation of this graph here: write it in notes.md, in this run's folder, on the lines under `## graph:histogram-distance_km`."
   - What I expected: to find that heading in notes.md, since a section's heading is there already.
   - What confused me: notes.py's docstring says a graph's heading is one "which the person adds". The placeholder doesn't say I have to add it, so I'd open notes.md, find no such line and wonder if the run went wrong. Copilot R14 does say "the person adds the heading", but the Report doesn't.
   - Cost: a reread, close to stuck.

2. The end of the "Graphs you asked for" section (g.html). Two placeholders sit back to back under the last graph: "...this graph here... `## graph:histogram-distance_km`" and then "...this section here... `## graphs-you-asked-for`".
   - What I expected: one box per graph.
   - What confused me: both boxes look the same and sit under the histogram. I had to read the ids to tell which one was the graph's and which the whole section's.
   - Cost: a reread.

3. The Methods section (r.html). Its placeholder ("...this section here... `## methods`") comes after the last Statistics guide entry, "The Benjamini-Hochberg adjustment".
   - What I expected: "this section" to mean the entry just above it, Benjamini-Hochberg.
   - What confused me: the id `methods` says it is about the whole Methods section. The nested guide entries have no placeholder of their own.
   - Cost: a reread.

4. eda_helper/run.py:265-267, the `go` docstring, which this ticket didn't change: "to see each section's id, open report.html in a browser with #notes added to the end of its address."
   - What I expected: the plain page to hide the ids, which is no longer true. Every section with no note now shows its id.
   - What confused me: the docstring and the page now disagree. I'd add #notes, see the same page, and wonder whether I'd missed something. The ticket's Comments already name this as left undone. tools/copilot_tasks/09-graphs-and-notes.toml:21 is stale in the same way ("open `report.html#notes` to see each section's id beside its note").
   - Cost: a moment.

5. The placeholder sentence "Add your explanation of this section here: write it in notes.md..."
   - What I expected: from "here", to type in the Report.
   - What confused me: the next clause sends me to another file. Something like "Your note on this section goes here: write it in notes.md..." would avoid the contradiction.
   - Cost: a moment.

6. The placeholder in the "Run summary" section names `## run-times-and-versions`.
   - What I expected: the heading and its id to match, as they mostly do elsewhere (Targets / `targets`).
   - What confused me: the visible heading and the id differ. This is the very reason the ids are shown, but a first reader still checks they're in the right section.
   - Cost: a moment.

7. "The next run.go() shows it here."
   - What I expected: to know what `run` is.
   - What confused me: `run` is only the Workflow notebook's variable name. From a Report alone I had to guess that it meant my Workflow object. The notebooks use the same name (notebooks.py:368), so this is fine once you've seen one.
   - Cost: a moment.

8. CHANGES.md: "Each Report section, and each requested graph, with no note shows a placeholder where the note goes, naming its id in `notes.md`; printing leaves them out."
   - What confused me: "naming its id in `notes.md`" reads at first as if the id is in notes.md, not that the placeholder names the heading to use there.
   - Cost: a moment.

9. Not a stop, but against the user's request to make the blocks obvious. In the CSS, `.note-slot` uses `color: var(--text-muted)`, 13px text and a `var(--rule-faint)` dashed edge. A written note's edge is `var(--open-edge)`. Muted grey text with a faint edge is the opposite of eye-catching, and on a long page I'd scroll past it. The other problem is repetition: one long, identical sentence about every 2-3 screens (Lineage, What the run read, Run summary, Test ledger, Methods) turns into noise. Making the label bolder, or using the `--open-edge` colour, would make the blocks stand out without them reading as findings.

## Sentences that claim more than their numbers show

None. The changed text makes no statistical claims. The note label, unchanged ("their words, not a result of this run"), still separates notes from findings, and the placeholder has the class `note-slot`, never `analyst-note`.

## The three costliest stops

1. Stop 1: a graph's placeholder points to a `## graph:<id>` heading that notes.md doesn't hold, and doesn't say to add it.
2. Stop 2: the graph and section placeholders stack under the last requested graph and look the same.
3. Stop 3: the Methods placeholder comes after the last guide entry and reads as belonging to it. Close behind is Stop 4, the stale `#notes` instruction in `run.go`'s docstring and the Copilot task file.

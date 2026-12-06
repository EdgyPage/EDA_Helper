# Beginner reader: ticket 39, Analyst notes

Read on the newest Opus (`.claude/agents/beginner-reader.md`) before the commit. Saved as the
reader wrote it, but for its local paths, written here as `<worktree>` and `<scratchpad>`.

Beginner read of ticket 39 (Analyst notes), worktree `<worktree>` (`.claude/worktrees/b39`), diff against 7e4d202.

What I read: the changed docstrings in eda_helper/notes.py, report.py and run.py (`Run.go` is the only public one). I also ran the example Study through prepare and describe with the worktree's code (scratch copy at `<scratchpad>/b39/study`). Then I wrote a note under `## pairs` and called `go()` again, and read the seeded notes.md, the note's markup, the slots, the `id="notes"` wrapper and packet/notes.md. They work as described: "Report rebuilt; no step ran.", the note is escaped, there is one `id="notes"`, and packet/notes.md is written. In my run the note showed twice, but that was my mistake: my edit script ran twice and pasted it twice. It is not a bug. I didn't open the page in a real browser.

STOPS

1. eda_helper/run_file.py:6 "a `notes` field wherever a person would write a comment" (unchanged), set against run.py:233 "Each run's folder holds notes.md, your notes on its Report".
   - Expected: one place for my notes.
   - Confusing: the Run file already has a `notes` key in every section. The Workflow notebook shows `"notes": ""` in every Objective example (notebooks.py:134-163), and the describe Report's "Questions worth asking" JSON shows `"notes": "Suggested by the describe run ..."` in the same section whose slot now says "write it in notes.md". Nothing tells me which "notes" shows in the Report, or why there are two. CONTEXT.md's "Analyst note" says _Avoid_ "comment", while run_file.py calls its `notes` the place for "a comment".
   - Held me: stuck.

2. run.py:233-236, the `go` docstring: "under each `## <id>` heading, write what you want to say about that section ... Open report.html#notes in a browser to see each section's id."
   - Expected: if I write under the wrong heading, I'm told so.
   - Confusing: the ids (`pairs`, `what-it-read`, `run-times-and-versions`) aren't the headings I see ("The strongest pairs of columns", "Run summary"). A note under `## Strongest pairs`, `## Pairs` or `##pairs` doesn't show and nothing is printed, and `add_note_headings` just appends `## pairs` again at the end. `go()` never prints that it wrote notes.md, so after the first run I don't know the file exists unless I read this docstring.
   - Held me: stuck, as soon as one note doesn't appear.

3. notes.py:7-8 "A heading may also name a Graph request by its id, such as `## graph:box-minutes-by-site`, which the person adds".
   - Expected: the public `go` docstring, the seed or the slots would tell me I can note a graph.
   - Confusing: only this internal module docstring says it. The id is the "Artifact graph:..." at the end of the graph's Source line, and nothing connects the two. The example names a column, `minutes`, that the example data doesn't have; graph_menu.py:95 uses `graph:box-delivery_days-by-site`.
   - Held me: a reread, then a lookup. For a user reading only public text, the feature can't be found.

4. report.py:139 label "Your note, from notes.md: your words, not a result of this run".
   - Expected: a label that is still right when someone else reads the Report.
   - Confusing: the run docstring says notes.md is copied into the Data packet "so the notes travel with it" (run.py:46-47), so a manager or reviewer opening the Report reads "Your note ... your words" as if addressed to them. "The analyst's note" would be right for every reader.
   - Held me: a reread.

5. run.py:235 "in the notebook or any text editor"; the same at notes.py:4 "edits in the notebook".
   - Expected: a cell in the Workflow notebook for notes.
   - Confusing: there is none (notebooks.py is unchanged). I had to guess it means opening notes.md in Jupyter's text editor.
   - Held me: a moment to a reread.

6. run.py:235 "Open report.html#notes in a browser".
   - Expected: a file name.
   - Confusing: `#notes` has to be typed after the file's address in the address bar. Nothing in the Report itself mentions the `#notes` view.
   - Possible further trap: the contents rail links are `href="#pairs"` and similar, and the CSS (report.py, `#notes:target .note-slot`) shows slots only while the address ends in `#notes`. So after one click on the contents list every slot should disappear. I read this from the CSS and didn't test it in a browser.
   - Held me: a moment.

7. run.py:233 "Each run's folder holds notes.md".
   - Confusing: it isn't there after `new_run`, only after the first finished `go`. A run stopped at a Proposal writes no Report, so a note doesn't show until the run finishes.
   - Held me: a moment.

8. run.py:46-47 "then `notes.md` gains a heading for each section of the Report it has none for, written the first time, and is copied into the Data packet, so the notes travel with it."
   - Confusing: "written the first time" hangs loose; I had to work out it means notes.md. The bigger question is which copy is live. packet/notes.md is overwritten on each `go`, and editing it does nothing. Nothing says to edit the run folder's copy and leave the packet's alone.
   - Held me: a reread.

9. notes.py:4 "is markdown the person edits", and notes.py:18 "a note's own `###` heading is part of its text".
   - Expected: a .md file called markdown would render.
   - Confusing: the note shows raw and in italics. `**bold**`, `- item` and `### sub` appear as typed. The public `go` docstring doesn't say markdown isn't rendered.
   - Held me: a moment, and a surprise when I look at the Report.

10. Seeded notes.md: 14 bare headings, from `## summary` to `## methods`, and nothing else.
    - Expected: one line saying what the file is.
    - Confusing: I'm opening it cold with no instructions. `read_notes` ignores text before the first heading, so a seeded preamble (what the file is, that text under a heading shows in the Report, the `## graph:<id>` form) would cost nothing.
    - Held me: a reread, guessing.

11. report.py:54 "a note under an id the page doesn't show doesn't show."
    - Confusing: the doubled "doesn't show".
    - Held me: a reread.

12. notes.py:26 "or no file given no ids, is left as it is", and notes.py read_notes "and no file holds none".
    - Confusing: double negatives.
    - Held me: a reread each.

13. eda_helper/__init__.py:23 "Everything else is an edit to a run's Run file, `run.json` in its folder" (unchanged).
    - Confusing: after this ticket, notes.md is a second file the person edits by hand, so the first public docstring is no longer true. Copilot files, docs and CHANGES.md don't mention notes.md either. CHANGES.md may be a later step.
    - Held me: a moment, when I went back to the overview.

CLAIMS BEYOND THEIR NUMBERS
- None in the changed text. The label's "not a result of this run" is careful.
- One risk: the page shows the person's own sentence (for example "X causes Y") inside the Report's body, guarded only by the label. The ticket's Comments say such wording would fail `report_checks`' wording check and that the page doesn't police it. You may want a word on that in the `go` docstring.

MOST COSTLY STOPS
1. Two kinds of "notes" (stop 1): run.json's `notes` fields against notes.md, and nowhere says which shows in the Report.
2. Silent loss of a note under a wrong heading, with no printout about notes.md at all, and the Graph-request form findable only in an internal docstring (stops 2 and 3).
3. The "Your note ... your words" label in a Report that travels to other readers (stop 4). The `#notes` view probably disappearing after one contents click (stop 6) is close behind, but I haven't seen it in a browser.

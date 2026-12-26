# Beginner reader: ticket 40, the Reader notes

**Scope.** I read the text this diff changes: docstrings, the notebook step, the Dashboard field, refusals, the overlay's panel and messages, the guide entry, `CONTEXT.md`, `CHANGES.md` and Copilot files 01 and 02. I read the overlay's text in its template. I did not run a Workflow, open a Report in a browser, or reread the rest of the Toolbox.

**Can I say where my notes are kept? Yes, on first reading.** They are in this browser on this computer, and in any file I save. Clearing the browser's data deletes what I haven't saved to a file. The panel, guide, notebook and `CHANGES.md` agree. The Dashboard and notebook leave out the clearing warning, but the panel gives it.

## Stops

Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-40/`.

1. **`eda_helper/notebooks.py:558-559`: stuck.** "To publish without the Notes button, set `report.reader_notes` to `false` in the Run file."
   - I read this in the last step, after my Report is published. I expected to be told what to do next.
   - It doesn't say whether I must call `run.go()` again, whether steps rerun, or whether the button leaves the Report I already have.
   - The dotted name also made me work out that it means the key `reader_notes` inside the section `report`. The Dashboard's tick box is easier, and `CHANGES.md:259` mentions it, but this step doesn't.

2. **`eda_helper/run.py:269-277`, `copy_with_notes`: a reread, and a lookup.** "Copy the published Report to a new folder, its pages ready for Reader notes."
   - From the name I expected a copy that includes notes, either mine or the Analyst notes in `notes.md`. It means a copy with the Notes *button*, and it starts empty.
   - The docstring never says what a Reader note is, so I went to `CONTEXT.md`.
   - It doesn't say that notes I already wrote on the original won't show in the copy. Only the panel and guide say that.
   - Copilot file 01, line 34, has the clearer wording: "each page with a Notes button".

3. **`eda_helper/run.py:269`, `destination`; also `notebooks.py:561`, `CHANGES.md:258` and `docs/guide/reader-note.md:19`: a reread.** `run.copy_with_notes("report-with-notes")`
   - I couldn't tell where the folder lands: in the run's folder, the Study, or beside my own notebook. It is a relative path, so it depends on which notebook I am in.
   - The docstring has no example and doesn't say the folder must not exist yet. I would learn that from the refusal.

4. **`docs/guide/reader-note.md:29-31`: a reread.** "They show in the same browser, on the same page of the Report in the same folder. They still show after the run publishes its Report again."
   - "Same folder" and "publishes again" seemed to conflict, because I know each publication gets its own `report-...` folder. I had to guess that "folder" means the run's folder.
   - It doesn't say what happens if I move or rename the Study. From the script, the notes stop showing until I open the saved file.

5. **`eda_helper/reader_notes.html:345`: a reread.** "Kept. Save to file for a copy that clearing the browser leaves alone."
   - The sentence is hard to parse. I also had just pressed "Keep note", so I wondered whether the note was safe.
   - Something like "Kept in this browser. Save to file too, so clearing the browser doesn't delete it" would not have stopped me.

6. **`eda_helper/reader_notes.html:38-39`: a reread.** "Each page has its own notes and its own file."
   - A Report has many pages, so I expected one file for the whole Report. To send a colleague my notes on five pages I must save and send five files, and they must open each on its own page.
   - The text is correct, but that consequence is never spelled out. `CHANGES.md:254` ("save them to a file") reads fine only if you notice "a page's notes".

7. **`eda_helper/reader_notes.html:149`: a reread.** "This file holds the notes of run-explore-orders-1/eda.html. Open it on that page."
   - "It" could be the file or the page. The name shown is a run folder and file name, not the page title I see on screen.

8. **`docs/guide/reader-note.md:15, 23, 33`: a moment.** The headings "When the Toolbox runs or proposes it", "What it assumes, and how the Toolbox checks" and "Its effect size, and how to read it"
   - These are the guide's fixed headings, and they don't fit a button. The how-to steps (Write, Save, Open) sit under "Its effect size", where I would not look for them.

9. **Reader note against Analyst note, `CONTEXT.md:739-749`: a moment.** The two names sound alike, since the analyst is also a reader.
   - The definitions settle it: an Analyst note is in the Report, and a Reader note is not. The guide's lines 12-13 are the clearest version.
   - The notebook step doesn't mention Analyst notes, so it doesn't say which kind to use when I want others to see my words.

10. **`eda_helper/rules.json:9820`: a moment.** "Restore the run folder from a complete copy of the published Report, then try again."
    - I couldn't tell what counts as a complete copy, or what to do if I have none. The ticket changed the words around this sentence but not this gap.

11. **`eda_helper/rules.json:9834`, reached from `copy_with_notes`: a moment.** The docstring says to use it for a Report published "by an earlier version".
    - For a run that has only `report.html`, the refusal says to start a new run instead. So "an earlier version" doesn't cover every earlier version.

12. **`copilot/02-writing-a-run-file.md:58-59`: a moment.** "For yes/no, `0.05` is 5 percentage points of yes."
    - The old wording, "use the share of yes: `0.05` is 5 percentage points", was clearer. "Points of yes" took a second look.

No stop: the Dashboard field (`dashboard.py:713-716`), the Run file text (`run_file.py:178-180`), the "isn't keeping your notes" warning, "Press again to delete", the changed `destination_exists` and `cannot_write` refusals, and Copilot file 01's shortened lines.

## Sentences that claim more than they show

No statistical claims changed, so there is no cause, certainty or "significant" to report. Three plain statements go further than what I could confirm:

- `docs/guide/reader-note.md:30`: "They still show after the run publishes its Report again." The notes stay listed, but the part a note was on can change or go. The overlay has its own message for that: "That part is no longer on this page." A note on an old number could then sit beside a new one, and the guide gives no warning.
- `eda_helper/run.py:272-273`: "Use it for a Report published ... by an earlier version." This is not true of every earlier version (stop 11).
- `docs/guide/reader-note.md:42-43`: "Where both hold the same note, the later edit is kept." This is true, but the earlier wording is replaced without a message, and the guide doesn't say so.

## The three most costly stops

1. **Stop 1:** the notebook says how to turn the button off, but not what to run next or what happens to the Report already published.
2. **Stop 2:** `copy_with_notes` sounds as if it copies notes. It adds an empty Notes button, and the docstring doesn't say that existing notes don't come along.
3. **Stop 3:** nothing says where `"report-with-notes"` is created or that it must be a new folder.

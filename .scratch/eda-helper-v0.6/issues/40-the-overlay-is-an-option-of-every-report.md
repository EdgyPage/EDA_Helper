# 40: The review overlay is an option of every Report, and prototypes are made one way

Type: task
Status: resolved
Blocked by: 36

## What to build

Added 2026-12-24 by [D24](../decisions.md#d24---the-overlay-ships-and-prototypes-are-made-one-way).

Today only `tools/review_output.py mark` puts the comment overlay (`tools/review_overlay.html`) on a Report, on a copy
made for development. The user: "the overlay option should be a standard option for the report. For development, you'll
read the feedback and design. For business users, the overlay gives them the means to make notes."

**In the Toolbox, for a business reader**

- Every Report can carry the overlay. The Run file has one setting for it, which the Dashboard and the notebooks edit
  too. It is on unless turned off, and shows as one small button until the reader opens it.
- A reader selects text, or picks a heading, graph, table or Model card, and writes a note. Notes can be edited,
  deleted, listed for the page and saved to one file, which opens again on another computer.
- The Report's own files never change: notes live in the reader's browser and in the file they save. The page says where
  the notes are kept, and that clearing the browser loses any not saved.
- A Report already published gets the overlay as a copy, by one call. The packet to share has it as the Report does.
- It loads nothing from outside its own file, works from the keyboard, and prints as today with the overlay hidden.
- It isn't the **Analyst note**, which is part of the Report. Give the reader's note its own word in `CONTEXT.md`.

**For development, one way to make a prototype**

- One overlay, in the Toolbox. `tools/review_output.py` uses it and adds what only development needs: the kind of
  comment, the round, and where in the code the text came from. Remove its copy.
- One command makes a prototype: a dated folder in the git-ignored `Prototype/` with an index page, the Reports with
  the overlay on, a line on what to look at, and a `feedback/` folder. It takes a Study, or two or more design variants
  to compare.
- One command reads what was saved there: every note, by page, with its quote and source, into the effort's folder in
  `.scratch/`. A path or name typed in a note is caught before the file is committed.
- `docs/agents/prototypes.md` says when to make one, how, and how its feedback becomes tickets. `AGENTS.md` points to it.

## Files

A new module and template for the overlay, `tools/toolbox_registry.py`, `page.py`, `report.py`, `report_share.py`,
`run_file.py`, `dashboard.py`, `notebooks.py`, `tools/review_output.py`, `tools/review_overlay.html` (removed),
`docs/agents/prototypes.md`, `AGENTS.md`, tests, a guide entry, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: a note made, edited, saved and opened again is the same; the published files keep their hashes; with the
  setting off, a page holds nothing of the overlay; the offline policy and the code audit pass on every page.
- Saved feedback from before this ticket still reads.
- What it adds to each page's size is here.
- It is used in a browser on the example's explore Report, not only tested. The beginner reader can say where their
  notes are kept.

## Comments

- 2026-12-26, maintainer. **Built ahead of 27,** which waits for 44 and 25: the two only share `run_file.py`, so 27 takes what this
  one leaves. 44 (the run log) and 18 are being built beside it: 44 changes `report.py`, `report_publish.py` and most
  `report_*` modules, so keep the change there to the one place where a page's shell is written.
- A new offline `ALLOWED` entry is the user's to give: build it so that none is needed. If one can't be avoided, stop and
  say why in the Comments. The browser's own storage and a saved file reach nothing.
- The note's file holds no path of the computer and no name but one the reader types.
- For the check in a browser, use a small Study's Report, not a full-size run.
- 2026-12-26, tests phase. The tests, by the seam each reads:
  - `tests/toolbox/test_reader_notes.py`: published pages, through `Run.go`, `Run.export_topics` and a new
    `Run.copy_with_notes(destination)` (the one call for a published Report). `eda_helper/reader_notes.py` gives
    `add(html, *, page)` and `page_of(html)`, the page's name in its overlay or None. A page's name is
    `<run folder>/<page file>`, never the `report-…` folder, so notes outlive a new publication and open in a shared copy.
    Every id and class starts `reader-note`; the data script is `reader-notes-data`; the overlay sits in one place before
    `</body>`. The setting is `report.reader_notes`, true by default, last in its section.
  - `tests/toolbox/reader_notes_check.mjs`: the note store, `noteStore(storage, page, review)`, in the
    `<script id="reader-notes-store">` of `eda_helper/reader_notes.html`. No test may start Node without a new `ALLOWED`
    entry, so run `node tests/toolbox/reader_notes_check.mjs` by hand after a change to the store and commit the
    `reader_notes_checked.json` it writes: a test holds its hash to the script that ships. A throwaway store passed every
    check, so they can be met; it was removed.
  - `tests/repo/test_review_output.py`: `prototype(root, name, look_at, *folders)` and `read_feedback(prototype, effort)`,
    with the commands `prototype NAME LOOK_AT FOLDER...` and `feedback PROTOTYPE EFFORT`. A path or name in a note is a
    ValueError naming the note, with nothing written (import it as `tools.local_paths`, which the test patches). The tests
    of `mark` now read the Toolbox's overlay; those of `collect` are as they were, and hold that saved feedback still reads.
  - Also: the Run file's and Dashboard's setting, the public names, each notebook, and the glossary's **Reader note** with
    the guide entry `reader-note`.
  - Outside Files: `run.py` needs the new method, since a user reaches the Toolbox by its public names; the public-name
    test and `tools/copilot_eval.py`'s table follow it. The hashes `test_dashboard.py` holds of a Run file change with the
    new key: recompute them in Node on the built page, never from Python alone.
- 2026-12-26, implement phase. Built `eda_helper/reader_notes.py` and `reader_notes.html`, put on each page where its
  shell is written (`PageAssets.render`), the setting, `run.copy_with_notes`, and `prototype` and `feedback` in
  `tools/review_output.py`. Choices the ticket left open:
  - It adds about 25 KB to each page: 24.7 KB on each of 13 Topic and library pages of a small explore run, and 25.5 KB
    on its overview, 0.33 MB of 3.98 MB in all. No `ALLOWED` entry was needed.
  - The browser keeps notes by the page's name and the folder the run is in, less the `report-…` folder, since two
    Studies can hold a run of one name. So a copy in another folder starts empty, and the panel says to open the saved
    file there. The saved file holds the page's name only.
  - A note opened from a file joins those on the page. The later edit of one note wins, and two different notes that
    share an id are both kept.
  - The packet to share follows the published overview, not the Run file as it is now. A copy with notes has its own
    record, hashes and page total, so it can be shared or checked as a Report is.
  - `feedback` writes `.scratch/<effort>/feedback/<prototype>.md` and never writes over one.
  - Used in Chrome (headless, real mouse and keyboard events) on that explore run's EDA page: open and close by
    keyboard, a note on selected text, a heading, a graph and a table, edit, delete, reload, save, clear the browser,
    open the file again, refuse another page's file, and print. The published files kept their hashes. Firefox and the
    browser's own save window weren't tried. The beginner reader hasn't read it yet.
  - Edits outside Files, each needed by a test the change set off: `run.py` (the method), `rules.json` (the setting and
    two refusals that now fit any copy), `report_pages.py`, `report_overview.py`, `report_history.py` and
    `report_publish.py` (the overlay on each page, and what a copy shares with a snapshot), `paths.py` (the overlay's
    file name), `tools/test_registry.py` and `tools/copilot_eval.py` (their tables), and `copilot/01` and `copilot/02`
    (the new name and setting; both files were at the 9,000-character limit, so other lines say the same in fewer
    words, with no rule, example or term cut).
  - Test expectations: the hashes in `test_dashboard.py`, printed by the built page in Node 22, with `reader_notes` set
    in its Describe edit; the Ideas list in `test_build_guide.py`; and `test_report_share.py`'s check for leaked names,
    `column-` and a digit now, since the overlay's script names the class `column-card`. `dashboard.html` and
    `guide.html` built again, and `file_seconds.json` measured for the new test file.
- 2026-12-26, fix phase. The overlay's panel is an `<aside>`, so a page's `<section>`s are the Report's own. Outside Files:
  `report_pages.py`, `report_publish.py` (long functions split), and `test_report.py`: a page holds the overlay's three
  scripts too, and no control outside the overlay.
  - Not this ticket's: `test_replay_models.py` fails the same way on the base commit, 776bd6ab. The Search plan prices
    `bayesian_network` with no `node_operations`, so its default costs 0 and `halving.py` divides by it. The estimate for
    the Model library adds them (`network_sizes` in `run_plan.py`); `search_plan_artifact` doesn't. Its fix is in
    `run_plan.py` or `halving.py`.
- 2026-12-26, review fixes. Renamed: `reader_notes.add` is `with_overlay` and `page_of` is `page_name_of` (the calls in
  the tests follow, no expectation changed); `_saved_copy` is `_save_copy`, `_verified` is `_write_copy`, and the
  share's `notes_of` is `reader_notes_of`; in the overlay's script, `part` is `elementOf` and `kept` is `isKept`. The
  page's name is composed once, by `reader_notes.page_name_in`. The note-store check was run again in Node and held.
  - Kept: a saved file lists its notes under `comments`, the key `review_output` and feedback saved before use, so old
    files still read. No page shows the word; the script says why.
  - Kept: `PageAssets.reader_notes_of` is one string, since a flag beside the run's name could disagree with it. The
    packet to share reads the published overview because it follows the Report as published, not the Run file as it is now.
  - Kept: a notebook names the setting and where to change it (the Run file or the Dashboard) and edits none of
    `report`'s settings itself, so this one works as the others do.
  - Open: the beginner reader hasn't read this yet. The ticket stays open until its report is linked here.
- **Wording phase.** The beginner reader's report is [reports/40-beginner-reader.md](../reports/40-beginner-reader.md)
  (its absolute path written as `<user folder>`, as no tracked file holds one). This closes the open line above.
  - Fixed: stop 1 (the notebook names the Dashboard's tick box, the key and its section, and what to run next), 2 and 3
    (the docstring says the copy starts with no notes and where its folder goes, as do the notebook, guide and
    `CHANGES.md`), 4, 5, 6, 7, 8 (the guide's how-to steps moved under the button's section), 9 (the notebook says when to
    write an Analyst note) and 12.
  - Left for the user, since each changes what a sentence claims: stops 10 and 11, and the guide's two sentences on
    notes after a new publication and on the later edit.
  - Outside Files: `run.py` (the docstring), `copilot/02` (stop 12, with "such as" now "like" on three lines to stay at
    9,000 characters), `guide.html` built again. The note store's one refusal changed, so its check ran again in Node
    and held.

- 2026-12-26, finish. The maintainer's answers, built:
  - **The Run plan's division by zero.** 44's hunk of `run_plan.py` is copied letter for letter: the Search plan leaves the
    Bayesian network out of the models it counts. 44 has no test of its own for it; `test_replay_models.py` is the one that
    failed. Outside Files.
  - **Reader stops 10 and 11** are mended, in `cannot_verify` and `copy_with_notes`' docstring. New tests hold both, and
    that `run.go()` does mend a damaged Report, as the refusal now says.
  - **After a new publication** a note stays, with its quote. Three things were missing, and are built: a note says when its
    quoted text, or the part it was on, isn't on the page; the notes of a page the Report no longer has are listed on the
    run's other pages, read-only (`notesElsewhere`); and the guide says so. The page can't tell that a number beside a note
    changed, and the guide says that too.
  - **The later edit of one note.** The other wording stays in the note, under Earlier wording, whichever side was later,
    and travels in the saved file. The page says how many notes were new, changed or left. `feedback` and `collect` in
    `tools/review_output.py` accept and print the earlier wordings.
  - **How Reports are told apart:** by the page's name (run folder and page file), the folder the run is in and, new here,
    the computer a shared folder is on. In Chrome, Edge and Firefox, two Studies' runs of one name kept their notes apart,
    opened as `file://` pages and by a shared path of this computer. One Report opened both ways has two sets of notes.
  - It now adds 29.7 KB to a page, not 25: `CHANGES.md` says about 30.
  - **In a browser,** on a small explore run's Report, by script in headless Chrome, Edge and Firefox: notes on selected
    text, a graph and a table; one edited, one deleted; saved; storage emptied, and the file opened to the same list; a
    later and an earlier wording opened; then the run published again with another question and without its EDA page. The
    overview said the quoted question isn't on the page now, and listed the EDA page's notes. Printing, in Chrome and Edge,
    leaves out the button, panel and marks. The pages kept their hashes, with no script error. Not driven: the browser's own
    save window (the download path was used instead), a second computer, and printing in Firefox.
  - `copilot/`: the limit counts line breaks as two characters, so both files were nearly full. Every line shortened
    before is back as it was on the base, whether or not it had lost anything:

| Line shortened before | Lost | Now |
|---|---|---|
| 01 `study.open_run`: "and where it goes on from" | nothing | back |
| 01 `run.export_topics`: "Check the Run file's ... list of keys", "Use `null` only for all" | the instruction to check, and "only" | back |
| 01 `run.rebuild_report`: "always uses the original publication" | which original | whole, moved to 25's R6 |
| 01 `eh.to_csv`: "out as one CSV file" | nothing | back |
| 01 R1 "Start with", "cannot"; R8 "Include the path"; W1 "their Raw data files" | nothing | back |
| 01 R5 "The order: a prepare run first" | the word P8 points to | back |
| 01 R6 "the person writes there by hand" | who writes it | back |
| 01 R12 "makes the Run plan again", "keeping finished steps" | that only finished steps are kept | back |
| 02 "steps below"; "such as" on three lines; R12 "Graphs: file"; Output 2 | nothing | back |
| 02 R6 "only if they say up or down" | "only" | back |
| 02 R10 "use the share of yes", "such as a batch or a shift" | clearness (reader stop 12) | back |

  - What this ticket adds moved to `25-a-report-s-views.md`, which has room: the Notes button, the copy, where notes are
    kept and the setting (R6 to R9). 01 and 02 name the call and the key and send the person there. Outside Files: 00's
    Index and 24's R23 route to it, and 17 defines Reader note.

  - Checks: `run_tests.py near 776bd6ab` failed two tests: two long lines, mended, and a timing test this ticket
    doesn't touch (`test_screens.py`, relief), which passed alone. `test_replay_models.py` passes: 90 of 90. The note
    store's check held again in Node.

  Sentences changed for a reader:

| Where | Before | After |
|---|---|---|
| Refusal `cannot_verify` | "Restore the run folder from a complete copy of the published Report, then try again." | "If you have a complete copy of the run, its whole folder with overview.html and the report- folder it links to, packet folder included, restore the run folder from it. Without one, call run.go(), which publishes the Report again, running again only a step whose saved result it can't use. Then try again." |
| `copy_with_notes` | "Use it for a Report published with report.reader_notes set to false, or by an earlier version." | "It copies a Report whose entry page is overview.html ... It refuses a run that has only report.html, which an earlier version wrote: start a new run ... It also refuses a Report with a missing file or a changed page" |
| Guide, opening a file | "Where both hold the same note, the later edit is kept." | "Where both hold the same note in different words, the page shows the later edit. The other wording stays in the note, under Earlier wording. The page says how many notes were new and how many it changed." |
| Guide, a new publication | "They still show after the run publishes its Report again." | "Your notes still show, with the text you quoted as it was. Under a note, the page says if the quoted text isn't on the page now, or if the part it was on is gone. ..." |
| Guide, where they show | "while the Study and the run's folder keep their names and places" | "The browser tells one Report from another by the run's name, the folder the run is in and, for a shared folder, the computer it is on. ..." |
| Panel | "Another browser, or a copy of the Report in another folder, doesn't show them" | "Another browser, a copy of the Report, or this Report opened from another place doesn't show them" |
| Panel, after a file opens | "Notes in <file>: 3. They are now on this page." | "Notes in <file>: 3. New on this page: 1. Changed here to the later wording in the file: 1. The other wording is in the note, under Earlier wording." |

### Rows for the one-function table

| Task | The one function |
|---|---|
| Putting the Reader notes' overlay on a page | `reader_notes.with_overlay` (0.6's 40) |
| The name a run's page keeps its Reader notes by | `reader_notes.page_name_in`; read back from a page, `reader_notes.page_name_of` (0.6's 40) |
| Copying a published Report, checked against its record | `report_history.copy_publication` (0.6's 40) |
| The size of every page in an overview's notice | `report_publish.with_page_total` (0.6's 40) |
| Saving a copy of a Report as a new folder, whole or not at all | `report_share._save_copy` (0.6's 40) |

- 2026-12-26, maintainer. The [byte check](../../byte-check/776bd6ab-26a5d07b.md) finds 100 of 3,164 files different: the overlay
  on each page, `report.reader_notes` in each Run file, and a line in each notebook. No file of a Data packet differs.

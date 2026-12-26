# 40: The review overlay is an option of every Report, and prototypes are made one way

Type: task
Status: open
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

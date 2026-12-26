# Writing notes on a Report

Level: Green Belt
Kind: Idea
Runs as: an Idea
Source checked: yes

## What it is

A Reader note is what you write on a page of a published Report as you read it: a question, a
correction, or something to raise at a meeting. It can be on text you select, or on a heading,
graph, table or Model card. An Analyst note is different: it is written in the run's `notes.md`
and is part of the Report that everyone reads.

## When the Toolbox runs or proposes it

Every page of a Report has a small Notes button at the bottom right, unless
`report.reader_notes` is `false` in the Run file. Choose it to open the page's notes. For a
Report published without the button, `run.copy_with_notes("report-with-notes")` makes a copy
that has it. The copy goes in a new folder of that name, in the run's folder when you call it
from the run's notebook. A Report shared with `run.export_topics` has the button if the
published Report does.

To write notes and keep them:

- **Write.** Select the text, choose Add a note, write it and choose Keep note. Or choose Note
  beside a heading, graph, table or Model card.
- **Save.** Choose Save to file. Each page has its own file, so save one on each page you write
  on. It is named for the run and the page, such as `run-explore-orders-1-eda-notes.json`. Some
  browsers keep that file up to date after each change until you leave the page. Others download
  a new copy each time you save.
- **Open.** On the same page of the Report, choose Open a file. The file's notes join those
  already there. Where both hold the same note in different words, the page shows the later
  edit. The other wording stays in the note, under Earlier wording. The page says how many
  notes were new and how many it changed.

## What it assumes, and how the Toolbox checks

- **Where your notes are kept.** They are kept in your browser, on your computer, and in any
  file you save. They are sent nowhere, and the Report's own files never change.
- **What can lose them.** Clearing the browser's data deletes every note you haven't saved to a
  file. If the browser can't keep notes, the page says so and asks you to save them.
- **Where they show.** They show in the same browser, on the same page of the Report, opened
  from the same place. The browser tells one Report from another by the run's name, the folder
  the run is in and, for a shared folder, the computer it is on. So two Reports in different
  folders keep their notes apart, even when their runs have the same name. The same Report
  opened another way, such as from a shared folder instead of your own disk, starts with no
  notes. So does a copy, such as one `run.snapshot_report` saves, a rebuilt Report, and a
  Report you moved or renamed. Open your saved file there.
- **After the run publishes its Report again.** Your notes still show, with the text you quoted
  as it was. Under a note, the page says if the quoted text isn't on the page now, or if the
  part it was on is gone. It can't tell you that a number near your note changed, so read the
  page again before you use an old note. If the new Report no longer has a page you wrote on,
  its notes are listed on the run's other pages, under "On other pages of this run". You can
  read and copy them there but not change them.

## Its effect size, and how to read it

A note has no effect size and changes no result.

## What it can't tell you

A Reader note is one reader's words, not evidence, and no one else sees it until you send them
the file. The file holds what you typed and quoted from the Report, so read it before you send
it. To put words in the Report itself, write an Analyst note.

## Sources

- The Toolbox's own code, `eda_helper/reader_notes.html`: where a page keeps its notes, and what
  the saved file holds.

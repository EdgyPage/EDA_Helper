# Prototypes: showing the user a design

A prototype is a folder of Report pages the user opens, reads and writes notes on. It is made one
way, by `tools/review_output.py`, and its notes come back one way. Follow the steps in order.

## When to make one

- If a ticket changes what a page shows and its text doesn't settle the design, make one.
- If two or more designs are worth weighing, make one prototype that holds them all.
- If the user asks to see or mark up a Report, make one of that Study.
- If the change is a wording fix or has one right answer, make none: change it.

## Make it

1. **Build the pages.** Goal: Reports that show the design. Run a small Study, or render each
   variant's pages into a folder named for it, such as `a` and `b`, outside `Prototype/`. Done
   when each folder opens in a browser.
2. **Make the prototype.** Goal: one folder to hand over. Run the command with a short name, one
   line on what to look at, and the Study or the variants' folders:

   ```
   .venv/Scripts/python -m tools.review_output prototype short-overview "Is the first screen enough to decide?" <study folder>
   .venv/Scripts/python -m tools.review_output prototype card-layout "Which card reads faster?" <folder a> <folder b>
   ```

   It writes `Prototype/<date>-<name>/`, which git ignores: `index.html`, the pages with the notes
   on, and an empty `feedback/`. Done when it prints the path of `index.html`.
3. **Check it.** Goal: the user meets no broken page. Open `index.html`, open a page, choose
   **Notes** and write one. Done when the note is listed; delete it.
4. **Hand it over.** Goal: the user knows what to do. Give the path of `index.html`, what to look
   at, and that each page's notes are saved into `feedback/`. Done when the user says they are saved.

## Read the feedback

1. **Read it into the effort.** Goal: the notes are in git, beside the tickets. Run:

   ```
   .venv/Scripts/python -m tools.review_output feedback Prototype/<date>-<name> <effort>
   ```

   It writes `.scratch/<effort>/feedback/<date>-<name>.md`: every note by page, with its quote and
   where in the code the text came from. Done when it prints that path.
   - If it names a note that holds a path, an email or a name, edit that note's file in
     `feedback/` so the words name no one, then run it again.
   - If the file is already there from an earlier reading, delete it, then run it again.
   - If a page was saved more than once, the latest save is the one read.
2. **Turn each note into work.** Goal: no note is lost. For each note:
   - If an open ticket covers it, add it to that ticket's Comments with a link to the feedback file.
   - If none does and the fix is clear, write a ticket as `docs/agents/issue-tracker.md` says, with
     the note's quote and source.
   - If it asks a question or two notes disagree, ask the user before writing a ticket.
   - If it is praise, or picks a variant, write it in the effort's `decisions.md`.

   Done when each note in the file is followed by the ticket or decision that answers it.

## Check yourself

- The prototype's folder is in `Prototype/`, and `git status` doesn't list it.
- The feedback file is in `.scratch/<effort>/feedback/`, and each note names its ticket or decision.

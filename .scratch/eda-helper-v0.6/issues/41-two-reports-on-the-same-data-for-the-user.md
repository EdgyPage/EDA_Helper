# 41: Two Reports on the same data, for the user to read

Type: task
Status: open
Blocked by: 30, 40

## What to build

Added 2026-12-24 by [D24](../decisions.md#d24---the-overlay-ships-and-prototypes-are-made-one-way).

The user, 2026-12-24: "at the end of this batch of tickets, produce an explore and study report using the same data as
two different reports. I want to take a look at the current outputs of the toolbox."

- No Workflow is called "study". It is read as the Report that studies the data itself, **describe**, beside
  **explore**. If the user says otherwise first, make that one.
- Run both on the example Study's data at the default settings, from the finished 0.6 code, with 40's prototype command.
  The Study's other Reports go in the same folder, marked as extras.
- Open every page and read it before handing it over. A fault found is a ticket, listed with the hand-over.
- Tell the user where to start, what is new since 0.5, and how to leave notes.

## Files

`Prototype/` only, which git ignores.

## Done when

- The user has both Reports, with the overlay on, and they open offline.
- The commit they were made from, and what was read and found, are in this ticket.

## Comments

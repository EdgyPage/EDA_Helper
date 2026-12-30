# 41: Two Reports on the same data, for the user to read

Type: task
Status: resolved
Blocked by: 30, 40

## What to build

Added 2026-12-24 by [D24](../decisions.md#d24---the-overlay-ships-and-prototypes-are-made-one-way).

The user, 2026-12-24: "at the end of this batch of tickets, produce an explore and study report using the same data as
two different reports. I want to take a look at the current outputs of the toolbox."

- By "study" they mean **describe** (confirmed the same day). So: one explore Report and one describe Report.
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

- 2026-12-30, maintainer. **Both Reports are with the user,** in `Prototype/2026-12-30-explore-and-describe/` of the main checkout, notes on, with a zip of each. They
  were made from `5544c988` (0.6.0) by `study --every-workflow`; the Study's other Reports are beside them as extras. What was read and found is in
  [its report](../reports/41-what-the-reading-found.md), and goes to 0.7. **The ticket is done.**

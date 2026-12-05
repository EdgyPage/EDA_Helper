# Analyst notes

Type: grilling
Status: resolved
Release: 0.2
Blocked by: -

## Question

How do Analyst notes work end to end? Settle `notes.md`'s form (a heading per Report section id, and how a person learns the ids), the Report's editing view with its empty slots against the shared view without them, how a note is styled as the person's and kept out of every claim and Citation, whether notes travel in the Data packet, notes on Graph requests, and editing from the Dashboard and the notebook.

## Answer

Resolved 2026-12-05 by grilling: the user took every recommendation ("all else as you said").

- **`notes.md` (Q15):** one `## <section id>` heading per Report section.
- **The Report:** its editing view shows each section's id beside an empty slot; the shared
  view hides empty slots. Notes are styled and labelled as the person's, and never cited as
  evidence.
- **Travel:** notes travel in the Data packet, and a note can attach to a Graph request by its
  id.
- **Editing:** in the notebook or any text editor; the Dashboard doesn't edit notes in 0.2.

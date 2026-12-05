# The Run summary's record

Type: grilling
Status: resolved
Release: 0.2
Blocked by: -

## Question

What exactly does the Run summary hold, and where? Settle its fields per step and per piece (start and end in UTC, seconds, memory peak, rows by columns, the stated cost and its filled-in work), the checkpoint's copy, the `table:run-summary` Artifact's columns, the Report section's form, the Python and library versions it lists, and the list of what it may never hold (a hostname, user, path, CPU, RAM, OS, time zone). How does a resumed run's summary read, with pieces from two sittings?

## Answer

Resolved 2026-12-05 by grilling: the user took every recommendation ("all else as you said").

- **Per piece of each step (Q11):** start and end in UTC to the second, seconds taken, memory
  peak in MiB, rows by columns, and the method's stated big O (from ticket 06) with its
  numbers filled in.
- **Versions:** Python's and the five libraries' versions.
- **Never held:** the host, user, paths, CPU, RAM, OS or time zone.
- **A resumed run:** each piece keeps its own sitting's times, marked "sitting 1" or
  "sitting 2".

The checkpoint holds the same lines as the `table:run-summary` Artifact; the Report's section
shows the table.

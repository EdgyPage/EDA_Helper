# The Copilot files and their simulation

Type: grilling
Status: resolved
Blocked by: -

## Question

HITL. Graduated from the fog now that the Run file (tickets 14, 19) and the public names
(ticket 16) are settled. What Microsoft Copilot, on the work computer, needs to help a person
run the Toolbox: which Copilot files ship in `copilot/` (one per Workflow, one for editing a
Run file, one for reading a Report?), what each holds within 9,000 characters and the
instruction rules, and how the copilot-proxy evaluation, ported from SQL-Composer, measures
them (its cases, what a pass is, and when it runs).

## Comments

2026-12-03, the user (Q112): "it may be given rows to infer types, but a types form
or csv snippet might be more useful for that. assume it'll get columns." All else as
proposed (Q113-Q116).

## Answer

Settled with the user, 2026-12-03 (Q112-Q116).

- **What Copilot is given** (Q112): Copilot runs outside the workspace and text moves by
  hand. Assume it gets column names, Run file sections, Report sentences and refusal
  messages. For types it may be given a few rows, but the files steer the person to paste the
  **Types form** instead: a short table prepare writes into its Data packet, one row per column
  (proposed type, share that parses, missing markers, distinct count, a few example values),
  made to be pasted. It is an Artifact, so no new public name.
- **The files** (Q113), each at most 9,000 characters and written to the instruction rules:
  00 Start here (an index from what you'd type to the file to load, and rules for ties); 01
  Studies and runs; 02 Writing a Run file; 03 A Cleaning script; 04 Answering Proposals; 05
  Reading a Report; 06 The Causal graph; 07 Fixing a refusal.
- **Honesty guardrail** (Q114): Copilot writes only Run file edits, Cleaning scripts and
  notebook cells calling the public names, never Toolbox code. It never computes or invents a
  number: explaining a Report, it quotes the Report's numbers and Artifact ids, under the
  Report's banned-wording list.
- **The evaluation** (Q115), ported lean: tasks per file, split dev and held-out, answered by
  copilot-proxy on Haiku, with SQL-Composer's memo and ledger. Arms C (the task's file
  loaded), R (routing from file 00) and A0 (nothing, a baseline). Scoring by kind: a Run file
  edit passes the Toolbox's own Run file check; a Cleaning script runs on synthetic Raw data in
  a sandbox and returns its Lineage record; notebook code uses public names only; a Report
  explanation passes when every number it gives is in the Report, it uses no banned wording,
  and it cites an Artifact id.
- **When** (Q116): required before an export when `copilot/`, a public name or the Run file's
  shape changed since the last export; otherwise on demand. Passing: the held-out pass rate
  doesn't fall below the last export's. Each file's header names the Toolbox version, held to
  `version.txt` by a test; drift kind `copilot` added to the drift reviewer.

# Cleaning scripts

Type: task
Status: open
Blocked by: 02, 06

Gap G2 (the Cleaning script's contract) must be answered before this ticket starts.

## What to build

`eda_helper/cleaning.py`: prepare runs each Cleaning script on its Raw data, as strings, after
reading and before type inference, in the order the Run file lists them, and records each in
the Lineage with its hash (ticket 06). A script that fails is refused with its name and line,
and nothing it touched is kept. The Cleaning script template (its file as G2 names it) is a
doc a person and Copilot follow, written to `docs/agents/instruction-rules.md`, with its
contract as G2 decides. If G2 has `new_study` copy the template into `<study>/cleaning/`,
that copy is ticket 32's (in `study.py`); this ticket never changes `study.py`.

## Files

- `eda_helper/cleaning.py`, the Cleaning script template file (per G2)
- `tests/toolbox/test_cleaning.py`

## Implements

v1-15 Q35 (one-off per-Study cleaning scripts from a template, run on Raw data before type
inference, recorded in the Lineage); v1-16 Q35, Q38; v1-14 Q100 (each Cleaning script's hash in
`lineage.json`); v1-23 Q44 (prepare's second step); v1-28 Q113, Q115 (Copilot file 03 and its
scoring run a script on synthetic Raw data); the standards' instruction rules.

## Done when

- Tests hold: a script's change is applied and recorded with its hash; changing the script
  changes the hash and redoes the step (ticket 07's fingerprint); a failing script is refused
  with its name; the template, filled with an example, runs.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The template and refusals are
  what a user sees: the beginner reader reads them.

## Comments

- **From the build's lead:** the text hash (Run file 05, fingerprint 07, Cleaning script hash here) is still three SHA-256 lines with no row. By R5, if this ticket is the one that meets it a second time, add one function and its row in a follow-up note for the lead (this ticket can't edit `docs/agents/standards.md`).

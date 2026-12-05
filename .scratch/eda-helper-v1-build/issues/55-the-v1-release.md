# The v1 release

Type: task
Status: open
Blocked by: 50, 51, 52, 53, 54

## What to build

- `CHANGES.md`: v1's change notes, in the user's words where the tickets record them.
- Ask the user for v1's version number; never raise `eda_helper/version.txt` without it.
- The beginner reader over the whole of what `main` ships, its report linked here; the user
  decides what changes.
- The Copilot evaluation (ticket 49) on every Copilot file, as v1-28 Q116 requires before an
  export that changes what Copilot is taught; its results linked here.
- The drift review over the build's commits, every item closed.
- Once CI's jobs pass on the commit, `tools/export_main.py` to `main`, committed locally and never
  pushed: pushing `main` is the user's step.

## Files

- `CHANGES.md`
- `eda_helper/version.txt`, only with the user's number (or the export stamps it, as v1-05 set)

## Implements

`CLAUDE.md` (export only a commit whose CI jobs passed; the export never pushes; never raise the
version yourself; drift items closed before export); v1-28 Q116 (the evaluation before an export
that changes `copilot/` or a public name); v1-29 Q120 (no unchecked source on `main`); v1-05 (the
export).

## Done when

- `main` holds the export of a dev commit whose CI passed, the drift file has no open item, the
  guide has no "source checked: no", and the evaluation's held-out pass rate is recorded as the
  first export's baseline.
- The Definition of done in `CLAUDE.md`.

## Comments

- **From build 49 (Copilot evaluation, `08482ba`):**
  `tools/export_main.py` should call
  `copilot_eval.export_problems(<dev tree>, <old main's tree>)` before it commits, refusing on any
  problem, and `copilot_eval.record_export(<dev root>)` after; it needs old `main`'s tree
  extracted to compare. Until then `export-check <folder>` and `export-record` run it by hand.
  The user may also want `.eval-local/` in the top `.gitignore` (the folder ignores itself
  today), and the map's Decisions line for 49.

- **From build 50 (Copilot files 00-03, `2c7ba9f`):**
  don't export while `copilot/00-start-here.md` names files 04 to 07
  that don't exist; consider a test that every file 00 names is in `copilot/`.

- **From build 51 (Copilot files 04-07, `3bf579b`):**
  every file 00 names now exists in `copilot/`; the user's two
  decisions from build 50 (bold ids and tables in Copilot files; the CRLF count) apply to
  04 to 07 too: each sits at 8,973 to 8,986 characters with CRLF.

- **From end to end and memory:**
  the full suite takes about 25 minutes at -n 2, 11 of them the
  memory file. The user decides the fresh-process `ALLOWED` entry (below). The million-row
  numbers are in the Answer.

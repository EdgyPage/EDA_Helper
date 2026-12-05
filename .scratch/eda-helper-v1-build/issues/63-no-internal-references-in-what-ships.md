# No internal references in what ships

Type: task
Status: open
Blocked by: 62, 64

## What to build

The user, 2026-12-05: "Make sure there isn't internal references to work computer. Or tickets."
"The work computer" is this repo's planning word for the computer a person runs the Toolbox on,
and tickets, questions (`Q57`), `v1-29` and build tickets are its planning records. Neither
means anything to a person who receives `main`, so nothing on `main` names them.

- **A test** (`tests/repo/`) reads every file the export puts on `main` (the file list
  `tools/export_main.py` builds, through its own function, not a copy) and refuses each line
  that says "work computer", or cites a planning record: "ticket", "build ticket", "wayfinder",
  "whiteboard", "build map", a question id (`Q` and digits, as in "Q57" or "(Q3)"), or a
  `v1-<n>` id. It allows a Study or file name that only looks like an id, such as `q3-review`,
  by matching ids as the planning records write them (capital `Q`, digits, word edges, not
  inside a name). The export also refuses a tree that holds one (`check_tree`).
- **The sweep:** about 270 lines in 41 Toolbox files (mostly docstrings ending "Decided in v1
  ticket 19 (Q57-Q60)" and comments citing a ticket), `docs/guide/_template.md`,
  `requirements.txt`'s comment, `docs/main-readme.md`, `copilot/` and `CHANGES.md`:
  - a citation of a decision is deleted, or, where the reason matters to the code, replaced by
    the reason itself in plain words;
  - "the work computer" becomes the plain thing meant: "your computer", "the computer you run
    the Toolbox on", or, for the memory figures, "the 1 GB (2 GB at peak) the Toolbox plans for";
  - regenerate `eda_helper/guide.html` and `eda_helper/dashboard.html` from their sources.
- **The rules:** `docs/agents/standards.md` and `docs/agents/instruction-rules.md` gain the rule
  ("What ships names no planning record and no 'work computer'"), so the code reviewer and the
  beginner reader hold it too.
- **Unchanged:** dev-only files (`CLAUDE.md`, `.scratch/`, `docs/agents/`, `tools/`, `tests/`,
  `.claude/`) keep their planning words; git history and the tickets keep every decision's
  record.

## Files

- `tests/repo/` (the new test), `tools/export_main.py` (the refusal)
- the 41 Toolbox files that cite a ticket or the work computer; `eda_helper/guide.html` and
  `eda_helper/dashboard.html` (regenerated)
- `docs/guide/_template.md` and any guide entry that says "work computer" (`deep-learning.md`,
  `hierarchical-clustering-on-rows.md`, `uncapped-random-forest.md`, `kernel-svm.md` and others
  the test finds)
- `docs/main-readme.md`, `copilot/` (each file still under 9,000 characters), `CHANGES.md`,
  `requirements.txt`
- `docs/agents/standards.md`, `docs/agents/instruction-rules.md`

## Implements

The user's request of 2026-12-05.

## Done when

- The new test passes, and the export refuses a tree with a planning reference.
- `.venv/Scripts/python -m pytest -n 2` passes.
- The `code-review` skill has run with this ticket as its spec, its findings fixed or answered.
- The beginner reader has read the README, a Copilot file and two Reports' wording that changed,
  its report linked here.
- A Copilot evaluation round is noted as due before any export (copilot files changed).

## Comments

- 2026-12-05, from the drift review of `de14058` to `3d1580b`: `report_explore.py` (about lines
  1124 and 1171) still says "clusters" for Segments, which the glossary avoids; sweep it with the
  rest.

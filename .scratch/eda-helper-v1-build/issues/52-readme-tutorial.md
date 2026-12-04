# The README tutorial

Type: task
Status: open
Blocked by: 22, 44, 45, 48

## What to build

The README `main` ships, written into the template ticket v1-05 set up for the export: a tutorial
over `eh.example_study()` that walks the Raw data, prepare (its Proposals, `accept_all`, a
Decision changed by hand, the export), explore (the Run plan, `go()`, the Report), and where the
Dashboard and the Statistics guide (`eh.guide()`) fit. Written to
`docs/agents/instruction-rules.md`: steps with a goal, an action and a transition, explicit
if/then rules, an output contract for each step, more than one example, the glossary's words
defined where first used, and a final self-check. Its code names only public names. What `main`
ships besides is named once: the Toolbox folder, the Statistics guide, the Copilot files,
`CHANGES.md`, the license (MIT No Attribution) and `requirements.txt`.

## Files

- the README template file ticket v1-05 names
- `tests/repo/test_readme.py`

## Implements

v1-30 Q124 (a tutorial over a synthetic Study the Toolbox generates, walking Raw data, prepare,
explore and the Report; instruction rules; the beginner reader reads it); v1-05 and its Q41
comment (README from a template; MIT No Attribution); the v1 map's ported rules.

## Done when

- A test runs the README's code blocks in order, on a temporary folder, and they finish; another
  holds that they call only public names.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The README is what a user sees:
  the beginner reader reads it (v1-30 Q124).

## Comments

- **From build 48 (notebooks, `9235781`):**
  say the Study sits beside `eda_helper/` (or the notebook's
  `sys.path` line names where it is), and walk the Workflow notebook's steps, moving
  `run.edit.json` from downloads into the run's folder.

- **From build 50 (Copilot files 00-03, `2c7ba9f`):**
  01 R1 teaches that the person's notebook sits in the folder that
  holds `eda_helper/`, with each Study beside it; teach the same layout.

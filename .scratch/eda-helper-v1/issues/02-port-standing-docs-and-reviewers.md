# Port the standing docs and the reviewers

Type: task
Status: resolved
Blocked by: -

## Question

AFK, execution. Adapt from `../SQL-Composer` into this repo, rewritten for EDA Helper: the full `CLAUDE.md` (Checks, Records stay local, Drift, Offline, Definition of done, Maintainer agents, Agent skills); `docs/agents/standards.md` (keep Simple over short, One way per job with an empty table, Names, Plain expressions, Type hints, HTML pages, Glossary words, No new public name without a ticket, Nothing reaches the network; rewrite Beginner readability for a Python-literate Six Sigma Green Belt reader); `docs/agents/instruction-rules.md`; the agents `review-standards`, `review-spec`, `beginner-reader` and `copilot-proxy`; the drift reviewer, `drift_gate.py`, `drift_list.py`, `hook_io.py` and `.scratch/drift.md`, with drift kinds rewritten for this repo; `protect_main.py`; `.claude/settings.json` wiring the hooks. Done when each file names nothing of sqlglot Composer, the hooks run, and the code-review skill has run against this ticket.

## Answer

Ported and rewritten for EDA Helper; uncommitted on `dev` at resolution.

- `CLAUDE.md`: the full dev-branch file, with a "Being ported" paragraph naming every guard
  tickets 03 to 05 still have to port (the local-paths and offline hooks, the test-run network
  trap, `tools/`, ruff, `tests/repo/`, CI, `.venv`). Drop that paragraph when 05 resolves.
- `docs/agents/standards.md` and `docs/agents/instruction-rules.md`, for a Python-literate
  Green Belt reader, with three rules of this repo's own: Everything a Workflow takes in is a
  list, Lineage, and Every method has a Statistics guide entry. "One way per job" is renamed
  "One function per recurring task", since the glossary avoids "job".
- Agents `review-standards`, `review-spec` (sonnet), `beginner-reader` (opus) and
  `copilot-proxy` (haiku).
- Hooks `protect_main.py`, `drift_gate.py`, `drift_list.py`, `hook_io.py`, wired in
  `.claude/settings.json`; the drift reviewer with six drift kinds (version, change-notes,
  docstring, glossary, standing-docs, statistics-guide); `.scratch/drift.md`. SQL-Composer's
  run ledger is left out, as the map defers it. Ten hook cases (allow and deny for each hook)
  pass when run against the live hooks.
- `.gitignore`: `.claude/worktrees/` and `.claude/settings.local.json`.
- No ported file names sqlglot or SQL-Composer's code; "SQL-Composer" appears only as the
  credited source.

### Code review

Both axes ran as Sonnet subagents (general-purpose with the repo agents' briefs, since agents
made this session load only in the next).

Fixed:
- Hooks: `x or default` expressions, the `needs_review` name and a shadowed parameter, untrue
  type hints, a duplicated git-options regex, an unused helper, lines over 96 characters.
- standards.md: the intro, the garbled "Plain expressions" and NoReturn bullets, a note on the
  empty table, SQL-Composer's own function names in "Names" replaced by EDA ones, headings
  that used the avoided words "job" and "input".
- Glossary: added Workflow notebook, Dashboard, Cleaning script and Copilot files; "HTML
  dashboard" became the Dashboard everywhere, and "dashboard" is resolved as an ambiguity.
- CLAUDE.md: it described unported hooks as live; "Being ported" now names them.

Answered, not changed:
- "SQL-Composer" credit lines: intended; the map names the source repo.
- The map's Notes edit (installed libraries): carries ticket 01's resolution.
- `.gitignore`: needed now that `.claude/` is tracked.
- The Statistics guide rule and its drift kind: decided by the user in Q11; the guide's format
  is still fog.
- Ticket Comments overriding the Question (later wins): this tracker's convention.

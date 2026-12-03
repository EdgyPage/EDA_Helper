# Port the standing docs and the reviewers

Type: task
Status: open
Blocked by: -

## Question

AFK, execution. Adapt from `../SQL-Composer` into this repo, rewritten for EDA Helper: the full `CLAUDE.md` (Checks, Records stay local, Drift, Offline, Definition of done, Maintainer agents, Agent skills); `docs/agents/standards.md` (keep Simple over short, One way per job with an empty table, Names, Plain expressions, Type hints, HTML pages, Glossary words, No new public name without a ticket, Nothing reaches the network; rewrite Beginner readability for a Python-literate Six Sigma Green Belt reader); `docs/agents/instruction-rules.md`; the agents `review-standards`, `review-spec`, `beginner-reader` and `copilot-proxy`; the drift reviewer, `drift_gate.py`, `drift_list.py`, `hook_io.py` and `.scratch/drift.md`, with drift kinds rewritten for this repo; `protect_main.py`; `.claude/settings.json` wiring the hooks. Done when each file names nothing of sqlglot Composer, the hooks run, and the code-review skill has run against this ticket.

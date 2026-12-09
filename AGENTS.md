# AGENTS.md - dev branch

This is the **dev branch** of EDA Helper, where all work happens. `main` is what a user pastes
onto the work computer: the Toolbox (`eda_helper/`), the Statistics guide, the Copilot files
(`copilot/`), its README, `CHANGES.md`, its license (MIT No Attribution) and
`requirements.txt`, generated from this branch by `tools/export_main.py` and never edited or
committed to by hand. Each export commits to `main` locally and never pushes; pushing `main` is
the user's step. A hook refuses commits and file edits while `main` is checked out. "Clean" is
the Clean dataset's word, never the branch's.

Every agent works from this file: Codex reads it as `AGENTS.md`, and Claude Code through
`CLAUDE.md`, which imports it. Claude Code registers its hooks in `.claude/settings.json`.
Local Codex registers its hooks in `.codex/hooks.json` and its roles in `.codex/agents/`.
Review and trust the project hooks in Codex before relying on live refusals. Use the file
edit tool for repository changes. A passing test suite checks the tree. The pre-push drift
review checks the outgoing commits.

EDA Helper v1 is charted through the wayfinder map at `.scratch/eda-helper-v1/map.md`; read
its Notes before working any of its tickets. The rules here are ported from the sibling repo
SQL-Composer (`../SQL-Composer`), adapted to this one.

## You maintain it

You are the sole maintainer of this codebase; the user is its reviewer. Code to
`docs/agents/standards.md` and keep the codebase tight: one way to do each thing, deep modules
at clean seams, nothing dead or duplicated. When you spot a refactor (a repeated shape, a
shallow module, a seam in the wrong place, a name that no longer says what it holds), make it
as its own commit without asking, and say what changed and why in the commit message and your
report. Inside a build map, a refactor of a file another open ticket owns goes in that
ticket's Comments, for its builder. Bring the user what is theirs to decide: what the Toolbox
does for the person using it (a ticket's decision), the version, a new offline `ALLOWED` site,
and the export to `main`.

## Checks

For 0.3's remaining build tickets and the 0.4 build, follow
[Checkpoints](.scratch/eda-helper-v0.4-build/map.md#checkpoints): each ticket runs the tests near its
change, and the repo-wide `--full` runs at four checkpoints. For other work, use the default
checks below.

`pytest` holds every principle a test can hold, so run `.venv/Scripts/python -m pytest`, which
tests the Toolbox and the repo's own checks, before you commit. Use `--full` for a ticket that
changes memory, run time, Report size or a whole Workflow's run. A plain run leaves out the slow
tests (the Workflow memory test, the end-to-end runs and the scaling bounds:
`tests/conftest.py`'s `SLOW_FILES` and the `slow` mark); `pytest --full` runs everything,
except the memory test where a process's peak memory can't be read (Windows), which leaves
it to CI's Linux runs. CI runs `--full` on every push (the `scaling` tests on one job and the
`memory` tests on another, using the fixture in `tests/toolbox/test_memory_budget.py`). Once a
build stage's tickets are merged, one `--full` run on dev checks them together (a build map may pair small stages under
one run); a failure there is fixed first in the next stage. Dev runs in a virtual environment on Python 3.13, in `.venv`
(git-ignored): make it with `py -3.13 -m venv .venv`, then
`.venv/Scripts/python -m pip install -r requirements-dev.txt`, which pins what dev tests
on. Run every Python command of the repo, its tools and tests, with `.venv/Scripts/python`,
never a bare `python` (the client-launched hooks are the exception).
For performance and model-fit changes, read `tests/toolbox/performance.md` beside the scaling tests.
`requirements.txt` is what a user installs: the same pins, which a test holds to
`requirements-dev.txt` and to the libraries `tools/toolbox_registry.py` lets the Toolbox import.

The work computer is a managed Linux workspace that works in about 1 GB of RAM (2 GB at peak),
Python 3.12 to 3.13 and the standard data science libraries, at versions not known: the
Toolbox supports a stated minimum of each and the newest, and CI runs both:
`requirements.txt` holds the minimums, `requirements-newest.txt` the newest releases, and
`.github/workflows/dev.yml` runs pytest at each on Python 3.12 and 3.13. Export only a commit
whose CI jobs passed.

What no test can hold is in `docs/agents/standards.md`, which the code reviewer reads; docs a
person or Copilot follows are written to `docs/agents/instruction-rules.md`.

## Records stay local, and git holds no local path

- Git holds instructions: the Toolbox, the tools, `docs/`, the agents, maps and tickets, tests.
  No real data is ever committed: examples and tests use synthetic data the repo generates.
- No tracked file holds an absolute user path, the user's folder name, an AppData, Temp or
  scratchpad path, or an email. Write a path relative to the repo, or `<user folder>` and
  `<scratchpad>`. `tools/local_paths.py` is the one reader of this: a test reads every tracked
  file with it, a commit hook refuses a commit that would hold one, and the export refuses a
  `main` tree that does.
- Every commit is by the no-reply address GitHub gives the account
  (`<id>+<name>@users.noreply.github.com`), never a personal email, since the repo is public
  and its history shows each commit's author and committer. This repo's own git config sets
  it; the same hook refuses a commit by any other email, and a push that would send one.
- Research findings live on throwaway `research/<ticket>` branches, which are never merged.

## The Toolbox's folder

The Toolbox is one folder, `eda_helper/`, pasted onto the work computer, never installed.
`tools/toolbox_registry.py` is the one registry of which files the folder holds and what each
may import. Its version is written in one place, `eda_helper/version.txt`. `CHANGES.md`, the
change notes, is at the repo's top. The words it uses are in `CONTEXT.md`.

## Drift

When a session's planned work is done, before it pushes dev, one drift review runs over every
commit the push sends that touches `eda_helper/`, `docs/`, `copilot/`, `CHANGES.md`,
`CONTEXT.md`, `AGENTS.md`, `requirements.txt` or `requirements-dev.txt`: it looks for anything
those commits made untrue and adds one open item per finding to `.scratch/drift.md`. It edits
nothing else. No review runs after each commit or merge.

- Fix open items as your next commits. Each fix marks its item `[x]` with the fixing commit.
- A false alarm closes with a `No-drift: <item> - <why>` line in a commit message. The reviewer
  accepts it only if the reason holds.
- Never raise the Toolbox version yourself. When a version item opens, ask the user.
- A hook (`.claude/hooks/drift_gate.py`) refuses `git push` from dev while a commit it sends
  has no review line or any item is open, and says what to run. Before dev has an upstream, it
  reviews every commit since `main`. For a small push of small commits, the user may skip the
  review: run `DRIFT_REVIEW=skip git push ...` only when the user says so; those commits stay
  unreviewed. The export to `main` refuses while any item is open.

## Claude usage

`usage/` holds a dev-only, anonymized log of what Claude Code's tokens cost on this repo and
what they bought: `claude-usage.csv` (tokens, typed messages, tool calls by session, day and
model), `output.csv` (each ticket's commits by area) and `report.html`. It never ships to
`main`. Run `.venv/Scripts/python tools/claude_usage.py` at the end of each build wave and
before each push, and commit what it changes. `usage/baseline.json` is the user's to write.

## Offline

The work computer has no network, so nothing the Toolbox ships reaches one: not the Toolbox,
not a Report, not the Dashboard. Every page loads nothing from outside its own file. The
rest of the repo reaches only this computer.

- `tools/offline_policy.py` is the policy reader, the one reader of that policy, and its
  `ALLOWED` lists the reviewed sites. A new entry needs a reason and the user's OK: ask before
  adding one.
- A hook refuses an Edit, Write or NotebookEdit that would add network code; a test reads the
  whole repo, so a file written any other way is caught too.
- Every test run installs a trap that refuses any lookup or connection off this computer.
- The export reads `main`'s tree the same way before anything in it runs, and refuses on any
  finding.
- `tools/code_audit.py` reads every file for what the policy doesn't look for: hidden text,
  encoded payloads, reaches for credentials, and config that runs or fetches code.

## Definition of done

A `task` ticket that changes code is done when:

1. the ticket and integrated checks described in Checks pass, and CI's jobs pass before the
   commit is exported;
2. the `code-review` skill has run with the ticket as its spec, and its findings are fixed or
   answered in the ticket;
3. the ticket leaves no open item in `.scratch/drift.md`;
4. if anything a user sees has changed (a public name, a docstring, a refusal message, a
   Proposal's or Report's wording, a Workflow notebook's text, the README template or a
   Statistics guide entry), the beginner reader has run and its report is linked from the
   ticket.

## Maintainer agents

- **Code reviewer:** the `code-review` skill, pointed at the ticket and
  `docs/agents/standards.md`. Spawn its two sub-agents as this repo's agents, on Sonnet for
  speed: the Standards axis as `review-standards` and the Spec axis as `review-spec`
  (`.claude/agents/`, `model: sonnet`).
- **Beginner reader:** `.claude/agents/beginner-reader.md`, on the newest Opus: a
  Python-literate analyst at Six Sigma Green Belt level, new to EDA Helper. It only advises;
  the user decides what changes.
- **Drift reviewer:** `.claude/hooks/drift-reviewer.md`, run as one subagent on Sonnet (model
  `sonnet`) over all the commits a push sends, as the push gate's message says.
- **Copilot proxy:** `.claude/agents/copilot-proxy.md`, on Haiku, stands in for Microsoft
  Copilot when the Copilot files are measured. The evaluation that spawns it is
  `tools/copilot_eval.py`, described in `docs/copilot-eval.md`; the export runs its check.

The model aliases above apply in Claude Code. Codex uses the same role briefs with its
session model. For a measured Haiku Copilot evaluation, use Claude Code and the specified
model. Preserve the proxy's message-only input and record the actual model.
The skills come from `mattpocock/skills`. Tests are written with the `tdd` skill, and the
glossary is kept with `domain-modeling`.

### Building and reviewing in Codex

- For a build-map ticket, use the phase order and handoffs in
  `.claude/workflows/phased-build.js`. Dispatch fresh builders for tests, implementation,
  fixes and finish. Give each the worktree, base commit, ticket, map and venv interpreter.
  Give shell tools the worktree as their working directory. Adapt Bash examples to the
  active shell. Attribute commits to the actual contributors.
- For review, dispatch the Standards and Spec roles independently. Give both the complete
  ticket diff (include working-tree changes and new files when reviewing before commit).
  Give Spec the ticket, map, later Comments and the tests-phase diff. Answer each finding.
  Run the reader on user-facing changes, save its report and link it in the ticket. A
  missing report or failed required check leaves the ticket open.
- If the client exposes generic subagents, pass each agent the corresponding brief from
  `.claude/agents/` or, for drift, `.claude/hooks/drift-reviewer.md`. Claude tool names
  describe the permitted actions. Use Codex tools within those same role limits.
- Before pushing dev, follow the Drift and Claude usage sections above. The usage report
  reads Claude transcripts. Keep Codex activity out of Claude's token and cost totals.

## Agent skills

### Issue tracker

Local markdown under `.scratch/<effort>/`, not GitHub Issues. See
`docs/agents/issue-tracker.md`.

### Triage labels

A `Status:` line in each issue file. See `docs/agents/triage-labels.md`.

### Domain docs

Single context: `CONTEXT.md` (the glossary) and `docs/adr/` at the repo root. The skills call
the glossary GLOSSARY.md: in this repo, read and write `CONTEXT.md` wherever they say so.

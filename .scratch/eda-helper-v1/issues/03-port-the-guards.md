# Port the guards: local paths, offline, code audit, and the test harness

Type: task
Status: resolved
Blocked by: -

## Question

AFK, execution. Adapt from `../SQL-Composer`: `tools/local_paths.py` with its commit hook and `tests/repo/test_local_paths.py`; `tools/offline_policy.py` with `offline_hook.py`, `tests/repo/test_offline_policy.py` and the test-run network trap (`tests/offline_trap.py`), where the Toolbox reaches **nothing** (it has no query or execute, unlike SQL-Composer); `tools/code_audit.py` with its test; `pyproject.toml` (pytest, ruff with the standard's rules, xdist); `tests/repo/test_standard.py`; and a `.venv` on Python 3.13. Dev pins may be provisional until ticket 04. Done when `.venv/Scripts/python -m pytest` passes on a repo holding only these, and a planted personal path or `urllib` import is refused by its hook and its test.

## Answer

Ported from SQL-Composer and rewritten for EDA Helper, where the Toolbox reaches nothing.

- `tools/local_paths.py`, the one reader of local paths: user paths, work folders, emails
  (example domains and noreply addresses pass), and the user's own folder name, read at run
  time so no file holds it. `.claude/hooks/local_paths_hook.py` reads a `git commit`'s files,
  including ones added on the way (`git add x && git commit`), and refuses; the test reads
  every tracked file.
- `tools/offline_policy.py`, the one reader of the offline policy: an AST walk that sees
  through aliases, `getattr`, `__dict__`, `sys.modules` and strings added together. Scopes:
  the Toolbox (`eda_helper/`) reaches nothing; user-copied files (`copilot/`) the same, with
  pages loading nothing outside their own file; maintainer code reaches only this computer,
  apart from `ALLOWED`. Beyond SQL-Composer's list it knows the data science libraries'
  fetchers (pandas readers given a URL, `numpy.lib._datasource`, numpy's `loadtxt` and
  `genfromtxt` on a URL, `scipy.datasets`, statsmodels' `get_rdataset` and `webuse`,
  scikit-learn's `fetch_*`, pooch, pyarrow's file systems and flight) and joblib as dynamic
  code; it drops SQL-Composer's workbook checks. `.claude/hooks/offline_hook.py` refuses an
  Edit, Write or NotebookEdit that would leave a finding.
- `ALLOWED`: nine local sites, each with its reason, approved by the user on 2026-12-03:
  `drift_list.py` running git (2), the trap wrapping socket's methods (3), the trap's
  real-calls test running this same Python (2), and `test_standard.py` running ruff (2).
- `tests/offline_trap.py` and `tests/conftest.py`: every test run, and each xdist worker,
  refuses a lookup or connection off this computer, with a backstop behind it for the hosts the
  trap's own tests try; the run fails if a worker lacked the trap. At most four workers.
- `tools/code_audit.py`: hidden text, text not UTF-8, encoded payloads, reaches outside the
  repo or for credentials, exit and audit hooks, config that runs or fetches code (Claude Code
  hooks, workflows, `pyproject.toml`, requirements files), and notebooks that were run or carry
  a script. Two `AUDITED` entries; a stale entry is a finding.
- `pyproject.toml`: pytest (strict, warnings as errors, xdist) and ruff with an explicit select
  of the standard's testable rules; `tests/repo/test_standard.py` holds the tree rules ruff
  can't (body length, chained conditionals, `next()` defaults, comprehensions, walrus, lambdas)
  and runs ruff.
- `.venv` on Python 3.13; `requirements-dev.txt` pins pytest, pytest-xdist and ruff,
  provisional until ticket 04.
- `.claude/hooks/hook_io.py` gains `cwd_of`, `plain_line` and `first_findings`, shared by the
  hooks. `protect_main.py`'s `refusal` splits into `edit_refusal` and `command_refusal` (ruff's
  PLR0911), with the same verdict as before on twenty calls, ticket 02's ten included.
  `.claude/settings.json` wires both new hooks beside protect_main and drift_gate. This session
  was refused edits in `.claude/`, so it staged them in the session notes and the user copied
  them in.
- CLAUDE.md's "Being ported" paragraph now names only tickets 04's and 05's pieces.

Shown before resolving: 293 tests pass, ruff and the code audit find nothing. A planted
`C:\Users\<name>` path was refused by the commit hook and by the tracked-files test, and a
planted `import urllib.request` in `eda_helper/` by the offline hook and by the policy's repo
test; both files were then removed.

### Code review

Both axes ran as `review-standards` and `review-spec` on Sonnet, over the uncommitted work and
the staged `.claude` drafts.

Fixed:
- Names: `taken`, `written`, `read`, `text_of` (policy), `stale`, `literal` and a few locals
  renamed to say what they hold; tests named "clean" renamed, since the word is the Clean
  dataset's.
- `x or default` expressions and a conditional expression replaced with plain statements.
- One function per recurring task: the hooks' folder, printed line and first-N findings moved
  into `hook_io.py`.
- ruff over the hooks: `protect_main.py` and `code_audit.node_findings` had too many returns,
  split.

Answered, not changed:
- `visit_*` methods aliased to one another: `ast.NodeVisitor`'s convention.
- `scan` and `audit` kept as the tools' entry-point verbs.
- `refusal(shown=)`: tests vary it.
- "process" and "config" as finding kinds mean the operating system's sense, not a glossary
  word.
- The tools' `refusal` stays apart from the hooks' `first_findings`: the command line's output
  is indented and has no length limit.
- Spec: the extra fetchers, page checks, workflow and requirements checks, the protect_main
  split and `plain_line` go beyond the ticket's list; each serves "the Toolbox reaches nothing"
  or ruff over the hooks. No wrong behaviour found.

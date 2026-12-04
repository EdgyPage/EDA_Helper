# The export to main

Type: task
Status: resolved
Blocked by: 02, 03, 04

## Question

AFK, execution. Adapt `tools/export_clean.py` (called here `tools/export_main.py`, since "clean" means the Clean dataset): build main's tree from dev's commit in a temporary folder; ship `eda_helper/`, the Statistics guide, the Copilot files, `.github/README.md` from a template, `CHANGES.md`, `LICENSE` and `requirements.txt`, and nothing outside that allowlist; stamp `eda_helper/version.txt`; check that each file imports only what the registry allows, imports in a fresh Python, passes the offline policy and holds no local path; refuse while `.scratch/drift.md` has an open item; commit to main locally and never push. Add `--preview <folder>`. Ask the user which license (SQL-Composer's is MIT No Attribution). Done when an export of today's near-empty Toolbox lands on main and `--preview` builds the same tree.

## Comments

2026-12-03, the user (round of Q32–Q42): (Q41) the license is MIT No Attribution, as SQL-Composer's.

2026-12-03, the user (ticket 05's session): the first Toolbox version is 0.1.0; the three
`ALLOWED` entries for `tools/export_main.py` are approved; the real export to `main` waits for
CI's jobs, so this session shows `--preview` only.

## Answer

Done here, 2026-12-03, but for "an export of today's near-empty Toolbox lands on main": CLAUDE.md
exports only a commit whose CI jobs passed, CI's first run waits for the user's push of dev, and
the user said the real export waits for it. `--preview` built main's tree from this checkout.

- **`tools/export_main.py`**, adapted from SQL-Composer's `export_clean.py`, not copied:
  - It exports the commit `refs/heads/dev` points at, whatever this checkout has checked out or
    holds uncommitted (other sessions share the folder), read with `git archive` into a
    temporary folder; main's tree is built in another, stored with an index file of its own,
    committed with `commit-tree` on top of the old `main`, and `main` moved by `update-ref`
    only if it hasn't moved meanwhile. `main` is never checked out, and nothing is pushed.
  - It ships only the allowlist: `eda_helper/` (the Statistics guide, `guide.html`, is inside
    it), `copilot/` once dev has it, `.github/README.md` from `docs/main-readme.md`,
    `CHANGES.md`, `LICENSE` and `requirements.txt`, each UTF-8 with LF line ends.
  - It stamps `eda_helper/version.txt`: one line on dev, "EDA Helper 0.1.0"; on main, a second
    line saying when and from which dev commit it was exported. The README gets the version at
    `<!-- VERSION -->` and a generated-file comment on line 1.
  - It refuses, before anything in the tree runs: a Toolbox file the registry doesn't list (a
    folder inside it among them) or lists but the commit lacks; a missing shipped file; a
    `version.txt` that isn't that one line; a file that isn't UTF-8; a file outside the
    allowlist; a local path (`tools/local_paths.py`); anything that could reach the network
    (`tools/offline_policy.py`, every non-code file read as a page); any code audit finding
    (`tools/code_audit.py`); a Toolbox import the registry doesn't allow. Then `eda_helper` must
    import in a fresh, isolated Python (`-I -B`), in main's tree and copied on its own.
  - It refuses while the dev commit's `.scratch/drift.md` has an open item under `## Items`, or
    while `main` is checked out in a worktree.
  - `--preview <folder>` builds the checkout, uncommitted changes included, into a new or empty
    folder, commits nothing, and runs while a drift item is open. With dev committed and the
    checkout clean, it builds the export's tree but for version.txt's "(a preview of the
    checkout)".
- **Sources on dev:** `docs/main-readme.md` (the README template: what 0.1.0 holds, three setup
  steps and a self-check, to the instruction rules; build ticket 52 writes the tutorial into
  it), `CHANGES.md` (0.1.0, for setting up only), `LICENSE` (MIT No Attribution, as
  SQL-Composer's, Q41) and `eda_helper/version.txt` ("EDA Helper 0.1.0", the user's number).
  `version.txt` is written in the checkout but committed with build ticket 01, whose registry
  row lists it: committed before that row, the registry's test would fail.
- **`ALLOWED`:** three entries for `tools/export_main.py`, approved by the user in this session:
  its import of subprocess, `git` running git on the repo, and `run_in_fresh_python` running
  this same Python on main's tree after the readers have read it.
- **Tests:** `tests/repo/test_export_main.py` (54), written test-first, each on a synthetic dev
  tree or git repo in a temporary folder: the tree and its contents, every refusal above, the
  commit on top of main and the first export that starts it, the checkout left as it was, dev
  exported from another branch, the drift and worktree refusals leaving main as it was, the
  preview, and the license and README template on dev.
- **CLAUDE.md:** the "Being ported" paragraph is dropped, as its own text said.

Shown: 452 tests pass (`.venv/Scripts/python -m pytest`, build ticket 01's in-progress files
included), and `--preview` built "EDA Helper 0.1.0" from this checkout: the README, the root
files and every file of build ticket 01's skeleton, with version.txt stamped. Left for the user:
push dev so CI runs, then, once its four jobs pass, run `.venv/Scripts/python
tools/export_main.py` and push `main` yourself.

### Code review

Both axes ran as `review-standards` and `review-spec` on Sonnet, against `760e6f2`, over the
uncommitted work.

Fixed:
- Names: `committed_files` became `extract_committed_files`, `stored_tree` became
  `store_tree`, `fresh_python` became `run_in_fresh_python` (its `ALLOWED` entry follows: the
  same site and reason the user approved); `where` became `which_copy`, `done` became
  `process`, the list `built` became `built_paths`.
- One function per recurring task: the Toolbox folder is listed by the registry's own
  `files_unregistered` and `files_missing`, not a listing of the export's own; "exported
  <when>" is written by one `exported_on`.
- The `"None"` check on the imported `__init__.py` is a plain `if`, with a comment saying why.

Answered, not changed:
- `git` repeats `.claude/hooks/drift_list.py`'s: the hooks folder isn't `tools/`, and the two
  fail differently (the hook says nothing, the export refuses).
- `open_drift_items` is the export's own reader, as SQL-Composer's: `tools/` can't import the
  hooks folder, and it is stricter (it reads only under `## Items`, and refuses a file without
  the heading).
- `(when, commit)` travel together through three functions: a type for two values is machinery
  the standards' "Simple over short" doesn't ask for.
- `last_error` and `findings_text` are kept for their names; `findings_text` has two callers.
- Spec, scope: refusing while main is checked out in a worktree, checking git stored exactly
  what was built, and `update-ref` with the old value are SQL-Composer's and keep `main` as it
  was on any failure; reading Markdown as pages is CLAUDE.md's Offline section.
- Spec, "`--preview` builds the same tree": true when dev is committed and the checkout clean,
  as the docstring says; a preview exists to show uncommitted work.
- Spec, the Statistics guide: shipped inside `eda_helper/`; its own refusals (a "source
  checked: no", a stale `guide.html`) are build ticket 25's.

### Beginner reader

The README template is what a user sees, so the beginner reader read it:
[reports/05-beginner-reader.md](../reports/05-beginner-reader.md). Nine of its eleven stops are
fixed in the README; two are in `requirements.txt`, ticket 04's file, left to the user: its
"Install with: pip install -r requirements.txt" line disagrees with the README's "ask whoever
looks after the workspace" (run as written, it would pin the floors over newer libraries), and
its dev notes (ticket 01, CI, floor) and the optional libraries mean nothing to a user.

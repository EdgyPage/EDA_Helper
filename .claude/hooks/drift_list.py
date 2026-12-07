"""What the drift hooks share: which commits need a drift review, and what
`.scratch/drift.md` says.

`.scratch/drift.md` is tracked. Its item lines look like

    - [ ] D3 | 1a2b3c4 | glossary | `profile_columns` says "feature", which the glossary avoids

and a closed one has `[x]`. Its "Reviewed commits" section has one line per review:

    - 1a2b3c4: D3, D4
    - 5d6e7f8: clean

A review runs before a push, over every commit the push sends (`drift_gate.py`). Ported from
SQL-Composer's hooks of the same name.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

DRIFT_LIST = Path(".scratch") / "drift.md"
REVIEWER_BRIEF = Path(".claude") / "hooks" / "drift-reviewer.md"

# What a drift review reads for: the Toolbox, the pages and docs, the Copilot files, and the
# standing files a session works from.
WATCHED_FOLDERS = ("eda_helper/", "docs/", "copilot/")
WATCHED_FILES = frozenset({"CHANGES.md", "CONTEXT.md", "AGENTS.md", "requirements-dev.txt",
                           "requirements.txt"})

# One argument, quoted or not.
_ARGUMENT = r"""("[^"]*"|'[^']*'|\S+)"""
# git, then its own options before the subcommand: -C <folder>, -c <name>=<value>,
# --git-dir <folder>, --work-tree <folder>, --namespace <name>, or a flag such as --no-pager.
_GIT_AND_ITS_OPTIONS = (
    rf"(?<![\w.])git(\s+(-[Cc]|--git-dir|--work-tree|--namespace)\s+{_ARGUMENT}"
    rf"|\s+--?[\w-]+(={_ARGUMENT})?)*\s+"
)
# A subcommand that makes a commit. `git log --grep=revert` names none, and neither do
# merge-base or commit-tree.
MAKES_A_COMMIT = re.compile(
    _GIT_AND_ITS_OPTIONS + r"(commit|merge|pull|cherry-pick|revert|am|rebase)(?![\w-])"
)
# `push`: what the drift gate waits on.
PUSHES = re.compile(_GIT_AND_ITS_OPTIONS + r"push(?![\w-])")
OPEN_ITEM = re.compile(r"^- \[ \] (D\d+) \| ([0-9a-f]{7,40}) \|", re.MULTILINE)
REVIEWED = re.compile(r"^- ([0-9a-f]{7,40}):", re.MULTILINE)


def git(folder: str | Path, *args: str) -> str:
    """Run git in `folder` and return its output, or "" if git fails there."""
    done = subprocess.run(
        ["git", "-C", str(folder), *args], capture_output=True, text=True, encoding="utf-8"
    )
    return done.stdout.strip() if done.returncode == 0 else ""


def watched_paths_of(paths: list[str], message: str) -> list[str]:
    """The watched paths among a commit's changed paths, or ["No-drift"] for a commit that
    touches none but closes a false alarm; empty when the commit needs no review."""
    watched = [
        path for path in paths if path in WATCHED_FILES or path.startswith(WATCHED_FOLDERS)
    ]
    if not watched and "No-drift:" in message:
        return ["No-drift"]
    return watched


def new_commits(repo: str | Path) -> list[str]:
    """The commits on this branch that its upstream hasn't got, oldest first, following each
    merge's first parent; every commit since main when the branch has no upstream yet."""
    if git(repo, "rev-parse", "--abbrev-ref", "@{upstream}"):
        return git(repo, "rev-list", "--reverse", "--first-parent", "@{upstream}..HEAD").split()
    if git(repo, "rev-parse", "--verify", "--quiet", "main"):
        return git(repo, "rev-list", "--reverse", "--first-parent", "main..HEAD").split()
    head = git(repo, "rev-parse", "HEAD")
    return [head] if head else []


def changed_paths(repo: str | Path, commit: str) -> list[str]:
    """The files a commit changes against its first parent, which for a merge is what was
    merged in; for the first commit, every file it adds."""
    changed = git(repo, "diff", "--name-only", f"{commit}^1", commit)
    if not changed and not git(repo, "rev-parse", "--verify", "--quiet", f"{commit}^1"):
        changed = git(
            repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "--root", commit
        )
    return changed.splitlines()


def is_same_commit(a: str, b: str) -> bool:
    """Whether two hashes, either shortened to at least 7 characters, name one commit."""
    shorter = min(len(a), len(b))
    return shorter >= 7 and a[:shorter] == b[:shorter]


def open_items(drift_text: str) -> list[tuple[str, str]]:
    """Every open item as (item, commit)."""
    return OPEN_ITEM.findall(drift_text)


def reviewed_commits(drift_text: str) -> list[str]:
    """Every commit named under "Reviewed commits", as written there."""
    return REVIEWED.findall(drift_text)
